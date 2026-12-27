// Optional browser coverage for tests/themes.cjs --browser. Requires Playwright and Edge.
// Use the disposable bundle in memory. No real user profile or system clipboard is used.
'use strict';
const {chromium}=require('playwright');
const fs=require('node:fs');
const assert=require('node:assert/strict');

async function check(){
 const html=fs.readFileSync(process.argv[2],'utf8');
 const data={key:'test',done:true,guest:'bash',changed:Date.now(),entries:[
  ['10:01:12.041','','win','cmd','print '+('long text '.repeat(22)),'early'],
  ['10:01:12.051','','vm','','','early'],
  ['10:01:12.060','','vm','warn','check output','live']
 ]};
 const browser=await chromium.launch({channel:'msedge',headless:true});
 try{
  const p=await browser.newPage({offline:true,reducedMotion:'reduce'});
  p.setDefaultTimeout(4000);
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  await p.setContent(html.replace(/initThemes\(\);refresh\(\);const refreshTimer=[^\n]+/,
    'initThemes();window.receiveVM('+JSON.stringify(data)+');'));
  const ids=await p.locator('#choices [role=option]').evaluateAll(items=>items.map(n=>n.id.slice(7)));
  assert.equal(ids.length,29);
  const expected=data.entries.map(([time,,,,s])=>time+(s?'  '+s:'')).join('\n');
  for(const width of [1280,390]){
   await p.setViewportSize({width,height:760});
   for(const id of ids){
    await p.locator('#theme').click();
    await p.locator('#choice-'+id).click();
    const result=await p.evaluate(async()=>{
     await document.fonts.ready;
     box.focus();
     const s=getSelection(),r=document.createRange();
     function copy(){
      s.removeAllRanges();s.addRange(r);
      const e=new ClipboardEvent('copy',{bubbles:true,cancelable:true,clipboardData:new DataTransfer()});
      document.dispatchEvent(e);
      return e.clipboardData.getData('text/plain');
     }
     r.selectNodeContents(box);
     const all=copy();
     r.setStart(box.firstChild.lastChild.firstChild,1);
     r.setEnd(box.firstChild.lastChild.firstChild,5);
     const selection=copy();s.removeAllRanges();
     let button;
     Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async text=>{button=text}}});
     await $('copy').onclick();
     $('cmd').click();const commands=box.children.length;$('all').click();
     return {id:document.documentElement.dataset.theme,all,selection,button,commands,
       fits:document.documentElement.scrollWidth<=innerWidth+1&&box.clientHeight>100};
    });
    assert.deepEqual(result,{id,all:expected,selection:'rint',button:expected,commands:1,fits:true},id+' at '+width);
    if(id==='rei'){
     const light=await p.evaluate(()=>({
      scheme:getComputedStyle(document.documentElement).colorScheme,
      surfaces:[document.body,box,$('choices')].map(el=>getComputedStyle(el).backgroundColor)
     }));
     assert.deepEqual(light,{scheme:'light',surfaces:Array(3).fill('rgb(255, 255, 255)')});
    }
   }
   await p.locator('#theme').click();
   await p.keyboard.press('Home');await p.keyboard.press('ArrowDown');
   assert.equal(await p.locator('#choices').getAttribute('aria-activedescendant'),'choice-'+ids[width>820?2:1]);
   await p.keyboard.press('Escape');
   await p.locator('#theme').click();
   await p.locator('#choice-winamp').click();
   await p.mouse.move(1,750);
   const meters=()=>p.locator('.wa-bands').evaluate(el=>el.getAnimations({subtree:true})
     .filter(a=>a.animationName==='wa-meter'&&a.playState==='running').length);
   assert.equal(await meters(),0);
   await p.emulateMedia({reducedMotion:'no-preference'});
   assert.equal(await p.locator('header:hover').count(),0);
   assert.equal(await meters(),32);
   await p.locator('#theme').click();
   await p.locator('#choice-matrix').click();
   assert.equal(await meters(),0);
   await p.emulateMedia({reducedMotion:'reduce'});
  }
  assert.deepEqual(errors,[]);
  console.log('Desktop and mobile theme selection, layout, filters, timestamp copying and partial selection passed.');
 }finally{await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1});
