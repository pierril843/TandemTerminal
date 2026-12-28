// Run the full theme pack with Node.js 20+ and Python 3.10+ on the PATH.
// Only the disposable test log receives commands. No SSH or real preference writes.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const {spawnSync} = require('node:child_process');
const root = path.resolve(__dirname,'..');
const read = name => fs.readFileSync(path.join(root,'assets',name),'utf8');
const themes = JSON.parse(read('themes.json'));
const sources = JSON.parse(read('sources.json'));
const ids = themes.map(row => row[0]);
assert.equal(ids[0],'matrix');
assert.equal(themes[ids.indexOf('runescape')][2],'RuneScape');
assert.equal(ids.length,30);
assert.equal(themes[ids.indexOf('gnome')][2],'GNOME');
assert.equal(new Set(ids).size,ids.length);
assert.equal(sources.length,30);
assert(sources.every(s=>ids.includes(s.id==='osrs'?'runescape':s.id)));
assert.ok(sources.every(s => [s.url,s.image].every(u => new URL(u).protocol==='https:')));

const scope = {};
vm.runInNewContext(read('preferences.js'),scope);
const savedIndex = scope.savedIndex;
const oldKey='example.syslog.theme.v1',newKey='tandemterminal.theme.v1';
const legacy={length:2,key:i=>['another-app',oldKey][i],getItem:key=>{
  assert([oldKey,newKey].includes(key));
  return key===oldKey?'old':null;
}};
assert.equal(scope.browserTheme(legacy),'old');
assert.equal(scope.browserTheme({getItem:key=>key===newKey?'new':null}),'new');
const pref = {id:'asuka',at:500};
assert.equal(savedIndex(themes,null,()=>null),-1);
assert.equal(savedIndex(themes,pref,()=>{throw Error('disabled')}),ids.indexOf('asuka'));
for(const value of ['broken','{"id":"bad","at":999}','{"id":"desk","at":499}']){
  assert.equal(savedIndex(themes,pref,()=>value),ids.indexOf('asuka'));
}
for(const id of ids){
  assert.equal(savedIndex(themes,pref,()=>JSON.stringify({id,at:501})),ids.indexOf(id));
}

// Check the animation lifecycle without starting a browser or relying on wall time.
function checkBraziers(){
  let sync, pending = null;
  const frames = [], motion = {matches:false}, root = {dataset:{theme:'matrix'}};
  const canvas = i => ({width:96,height:112,getContext:()=>({
    createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
    putImageData:frame=>{frames[i]=Buffer.from(frame.data)}
  })});
  const document = {documentElement:root,hidden:false,querySelectorAll:()=>[canvas(0),canvas(1)],addEventListener(){}};
  vm.runInNewContext(read('flames.js'),{
    document, matchMedia:()=>motion,
    MutationObserver:class {constructor(cb){sync=cb} observe(){}},
    requestAnimationFrame:cb=>{assert.equal(pending,null);pending=cb;return 1},
    cancelAnimationFrame:()=>{pending=null}
  });
  assert.equal(pending,null);
  root.dataset.theme='runescape';sync();
  const start=frames[0];
  assert(start.some((v,i)=>i%4===3 && v>0));
  const tick=pending;pending=null;tick(50);
  assert.notDeepEqual(frames[0],start);
  assert.deepEqual(frames[0],frames[1]);
  document.hidden=true;sync();assert.equal(pending,null);
  document.hidden=false;motion.matches=true;sync();assert.equal(pending,null);
  motion.matches=false;sync();assert.equal(typeof pending,'function');
  root.dataset.theme='matrix';sync();assert.equal(pending,null);
}
checkBraziers();

function pythonCommand(){
  const override=process.env.TANDEM_PYTHON;
  const candidates=override?[[override]]:[['python3'],['python']];
  if(process.platform==='win32'&&!override)candidates.unshift(['py','-3']);
  for(const command of candidates){
    const [exe,...prefix]=command;
    const probe=spawnSync(exe,[...prefix,'-I','-S','-c','import sys;sys.exit(sys.version_info < (3,10))'],{timeout:5000});
    if(probe.status===0)return command;
  }
  throw Error('Install Python 3.10+ or set TANDEM_PYTHON to a Python executable.');
}
const [python,...prefix]=pythonCommand();
const scratch = fs.mkdtempSync(path.join(os.tmpdir(),'tandem-theme-check-'));
const pageName='TandemTerminal.html',logName='TandemTerminal.js';
function run(ok,...args){
  const result=spawnSync(python,[...prefix,'-B',path.join(root,'scripts','terminal.py'),...args],{
    encoding:'utf8',env:{...process.env,TANDEM_CONFIG_DIR:path.join(scratch,'config')},timeout:18000
  });
  if(result.error)throw result.error;
  assert.equal(result.status===0,ok,result.stderr||result.stdout);
  return result.stdout.trim();
}
try {
  const log=path.join(scratch,'first log');
  assert.equal(run(true,'theme','get'),'gnome');
  run(true,'start',log,'Theme check');
  const page=fs.readFileSync(path.join(log,pageName),'utf8');
  assert(!page.includes('@@'));
  assert(page.includes('<title>TandemTerminal</title>'));
  assert(page.includes('<h1>TandemTerminal</h1>'));
  assert(page.includes('const sessionChoice=null;'));
  assert(page.includes('data-theme="gnome"'));
  assert.equal((page.match(/data:image\/webp;base64,/g)||[]).length,sources.length-1);
  assert(page.includes('class="lineart-outline"')&&page.includes("Jason Weyermars"));
  assert.equal((page.match(/data:image\/png;base64,/g)||[]).length,1);
  assert.equal((page.match(/data:font\/woff2;base64,/g)||[]).length,4);
  assert(page.includes('SIL Open Font License, Version 1.1'));
  assert.equal((page.match(/<canvas class="brazier"/g)||[]).length,2);
  assert(!/(?:src=["']|url\(["']?)https?:/i.test(page));
  for(const id of ids)assert(page.includes('data-theme='+id),id);
  const script=page.split('<script>')[1].split('</script>')[0];
  new vm.Script(script);
  if(process.argv.includes('--browser')){
    const check=spawnSync(process.execPath,[path.join(__dirname,'display.cjs'),path.join(log,pageName)],{
      encoding:'utf8',timeout:90000
    });
    if(check.error)throw check.error;
    assert.equal(check.status,0,check.stderr);
    console.log(check.stdout.trim());
    const workflows=spawnSync(process.execPath,[path.join(__dirname,'workflows.cjs'),scratch,python,...prefix],{
      encoding:'utf8',timeout:90000
    });
    if(workflows.error)throw workflows.error;
    assert.equal(workflows.status,0,workflows.stderr);
    console.log(workflows.stdout.trim());
  }
  run(true,'local',log,'echo TandemDisplayCheck');
  run(true,'section',log,'Timestamps');
  run(true,'finish',log);
  const snapshot=fs.readFileSync(path.join(log,logName),'utf8');
  const data=JSON.parse(snapshot.slice('window.receiveVM('.length,-3));
  assert(data.done && data.entries.some(r=>r[4]==='TandemDisplayCheck'));
  assert(data.entries.every(r=>/^\d\d:\d\d:\d\d\.\d{3}$/.test(r[0])));
  run(false,'section',log,'Should fail');
  assert.equal(snapshot,fs.readFileSync(path.join(log,logName),'utf8'));
  run(true,'theme','rei');
  run(false,'theme','invalid-id');
  assert.equal(run(true,'theme','get'),'rei');
  const other=path.join(scratch,'second log');
  run(true,'start',other,'Preference check');
  run(true,'finish',other);
  const next=fs.readFileSync(path.join(other,pageName),'utf8');
  assert.equal(JSON.parse(next.match(/const sessionChoice=(.+?);/)[1]).id,'rei');
  assert.equal(fs.readFileSync(path.join(log,pageName),'utf8'),page);
  console.log(`Passed ${ids.length} themes, 31 offline images including the LCARS vector, four embedded fonts, preference priority, invalid data, log creation, execution, timestamps and finalization.`);
} finally {
  if(path.dirname(scratch)!==path.resolve(os.tmpdir())||!path.basename(scratch).startsWith('tandem-theme-check-'))throw Error('Unexpected test path');
  fs.rmSync(scratch,{recursive:true,force:true});
}
