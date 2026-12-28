// The caller supplies a private temporary folder, Python and an offline log.
'use strict';
const assert = require('node:assert/strict');
const path = require('node:path');
const {spawn, spawnSync} = require('node:child_process');
const {once} = require('node:events');
const {chromium} = require('playwright');
const [scratch, python, ...prefix] = process.argv.slice(2);
const launch = [...prefix, '-B', path.resolve(__dirname, '../scripts/terminal.py')];
const env = {...process.env, TANDEM_CONFIG_DIR:path.join(scratch,'workflows'), TANDEM_HISTORY:'on'};
const first=path.join(scratch,'live workflow'), second=path.join(scratch,'saved workflow');
function run(...args){
 const child=spawnSync(python,[...launch,...args],{env,encoding:'utf8',timeout:15000});
 assert.equal(child.status,0,child.stderr);
}
async function check(){
 const service=spawn(python,[...launch,'workflows'],{env,stdio:['ignore','pipe','inherit']});
 let browser;
 try{
  const url=await new Promise((resolve,reject)=>{
   const timer=setTimeout(()=>reject(Error('Workflow startup timed out')),8000);
   service.stdout.once('data',data=>{clearTimeout(timer);resolve(data.toString().trim())});
   service.once('error',reject);
  });
  try{browser=await chromium.launch({headless:true})}
  catch(e){if(process.platform!=='win32')throw e;browser=await chromium.launch({channel:'msedge',headless:true})}
  const p=await browser.newPage({viewport:{width:1160,height:790},reducedMotion:'reduce'});
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.setDefaultTimeout(8000);
  const el=id=>p.locator('#'+id);
  await p.goto(url);
  await p.waitForFunction(()=>!document.getElementById('wfDays').disabled);
  assert.equal(await el('wfCurrent').textContent(),'Choose a session');
  run('start',first,'Build website');
  run('start',second,'Review assets');
  run('section',second,'Static files');
  run('finish',second);
  await el('log').getByText('Build website').waitFor();
  assert.equal(await el('wfCurrent').textContent(),'Build website');
  await el('wfStar').click();
  await p.locator('#wfStar[aria-pressed=true]').waitFor();
  await el('wfDays').selectOption('7');
  await p.waitForFunction(()=>!document.getElementById('wfDays').disabled);
  await el('q').fill('not present');
  await el('warn').click();
  await el('wfSwitch').click();
  await el('wfFind').fill('assets');
  await el('wfFind').press('Enter');
  await el('log').getByText('Static files').waitFor();
  assert.equal(await el('q').inputValue(),'');
  assert.equal(await el('all').getAttribute('aria-pressed'),'true');
  assert.equal(await el('m').textContent(),'Saved');
  assert(!(await el('log').textContent()).includes('Build website'));
  const other=await browser.newPage();
  await other.goto(url);
  await other.locator('#wfStar[aria-pressed=true]').waitFor();
  assert.equal(await other.locator('#wfDays').inputValue(),'7');
  run('section',first,'New build output');
  await other.locator('#log').getByText('New build output').waitFor({timeout:8000});
  assert(!(await el('log').textContent()).includes('New build output'));
  await el('wfSwitch').click();
  await el('wfList').getByRole('button',{name:/Build website/}).click();
  await el('log').getByText('New build output').waitFor();
  run('finish',first);
  await el('m').getByText('Saved').waitFor();
  const themes=await p.locator('#choices [role=option]').evaluateAll(nodes=>nodes.map(n=>n.id));
  for(const width of [1160,390]){
   await p.setViewportSize({width,height:790});
   for(const theme of themes){
    await el('theme').click();await el(theme).click();
    const layout=await p.evaluate(()=>{
     const rect=id=>document.getElementById(id).getBoundingClientRect();
     return document.documentElement.scrollWidth<=innerWidth+1 && rect('log').height>90 &&
       rect('wfStar').right<=rect('wfDays').left && rect('wfDays').right<=innerWidth+1 &&
       rect('theme').bottom<=innerHeight+2;
    });
    assert(layout,theme+' workflow layout at '+width);
   }
  }
  assert.deepEqual(errors,[]);
  console.log('Workflow switching, separate browser profiles, saved and live data, retention, stars and all theme layouts passed.');
 }finally{
  if(browser)await browser.close();
  if(service.exitCode===null){
   const exit=once(service,'exit');service.kill();await exit;
  }
 }
}
check().catch(e=>{console.error(e);process.exitCode=1});
