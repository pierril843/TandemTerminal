// Run on Windows with Node.js 20+, PowerShell 7, and the terminal's Python runtime.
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
assert.equal(ids.length,29);
assert.equal(new Set(ids).size,ids.length);
assert.equal(sources.length,30);
assert(sources.every(s=>ids.includes(s.id==='osrs'?'runescape':s.id)));
assert.ok(sources.every(s => [s.url,s.image].every(u => new URL(u).protocol==='https:')));

const scope = {};
vm.runInNewContext(read('preferences.js'),scope);
const savedIndex = scope.savedIndex;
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

const scratch = fs.mkdtempSync(path.join(os.tmpdir(),'syslog-theme-check-'));
function run(ok,...args){
  const result=spawnSync('pwsh.exe',['-NoProfile','-NonInteractive','-File',path.join(root,'scripts','terminal.ps1'),...args],{
    encoding:'utf8',env:{...process.env,LOCALAPPDATA:scratch},timeout:18000
  });
  if(result.error)throw result.error;
  assert.equal(result.status===0,ok,result.stderr||result.stdout);
  return result.stdout.trim();
}
try {
  const log=path.join(scratch,'first log');
  assert.equal(run(true,'theme','get'),'matrix');
  run(true,'start',log,'Theme check');
  const page=fs.readFileSync(path.join(log,'Ubuntu VM Live.html'),'utf8');
  assert(!page.includes('@@'));
  assert(page.includes('const windowsChoice=null;'));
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
    const check=spawnSync(process.execPath,[path.join(__dirname,'display.cjs'),path.join(log,'Ubuntu VM Live.html')],{
      encoding:'utf8',timeout:90000
    });
    if(check.error)throw check.error;
    assert.equal(check.status,0,check.stderr);
    console.log(check.stdout.trim());
  }
  run(true,'local',log,"Write-Output 'Local display check'");
  run(true,'section',log,'Timestamps');
  run(true,'finish',log);
  const snapshot=fs.readFileSync(path.join(log,'Ubuntu VM log.js'),'utf8');
  const data=JSON.parse(snapshot.slice('window.receiveVM('.length,-3));
  assert(data.done && data.entries.some(r=>r[4]==='Local display check'));
  assert(data.entries.every(r=>/^\d\d:\d\d:\d\d\.\d{3}$/.test(r[0])));
  run(false,'section',log,'Should fail');
  assert.equal(snapshot,fs.readFileSync(path.join(log,'Ubuntu VM log.js'),'utf8'));
  run(true,'theme','rei');
  run(false,'theme','invalid-id');
  assert.equal(run(true,'theme','get'),'rei');
  const other=path.join(scratch,'second log');
  run(true,'start',other,'Preference check');
  run(true,'finish',other);
  const next=fs.readFileSync(path.join(other,'Ubuntu VM Live.html'),'utf8');
  assert(next.includes('const windowsChoice={"id": "rei", "at":'));
  assert.equal(fs.readFileSync(path.join(log,'Ubuntu VM Live.html'),'utf8'),page);
  console.log('Passed 29 themes, 31 offline images including the LCARS vector, four embedded fonts, preference priority, invalid data, log creation, execution, timestamps and finalization.');
} finally {
  if(path.dirname(scratch)!==path.resolve(os.tmpdir())||!path.basename(scratch).startsWith('syslog-theme-check-'))throw Error('Unexpected test path');
  fs.rmSync(scratch,{recursive:true,force:true});
}
