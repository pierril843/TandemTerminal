// Optional tests/themes.cjs --browser coverage with Playwright and Chromium.
// Load the real disposable file pair in an isolated, offline browser profile.
'use strict';
const {chromium}=require('playwright');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');

async function launchBrowser(){
 try{return await chromium.launch({headless:true})}
 catch(error){
  if(process.platform!=='win32'||!error.message.includes("Executable doesn't exist"))throw error;
  return chromium.launch({channel:'msedge',headless:true});
 }
}

async function check(){
 const data={key:'test',done:true,guest:'bash@192.0.2.1',changed:Date.now(),entries:[
  ['10:01:12.041','','win','cmd','print '+('long text '.repeat(22)),'early'],
  ['10:01:12.051','','vm','','','early'],
  ['10:01:12.060','','vm','warn','check output <em>as plain text</em>','live']
 ]};
 const browser=await launchBrowser();
 try{
  const p=await browser.newPage({offline:true,reducedMotion:'reduce'});
  p.setDefaultTimeout(4000);
  const errors=[];
  p.on('pageerror',e=>errors.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push('Unexpected network request')});
  await p.addInitScript(()=>document.addEventListener('securitypolicyviolation',e=>{
    throw Error('Blocked by viewer policy: '+e.effectiveDirective);
  }));
  await p.goto(pathToFileURL(process.argv[2]).href);
  assert.equal(await p.title(),'TandemTerminal');
  await p.locator('#log').getByText('Theme check',{exact:true}).waitFor();
  assert.equal(await p.locator('html').getAttribute('data-theme'),'gnome');
  assert.equal(await p.locator('#themeName').textContent(),'GNOME');
  assert.equal(await p.locator('#saveTheme').textContent(),'Save default');
  // The second request verifies polling from a local file under the actual CSP.
  await p.waitForEvent('requestfinished',{timeout:8000,predicate:r=>
    new URL(r.url()).pathname.endsWith('/TandemTerminal.js')});
  await p.evaluate(data=>window.receiveVM(data),data);
  assert.equal(await p.locator('#guestname').textContent(),data.guest);
  assert.equal(await p.locator('#log em').count(),0);
  await p.locator('#creditsButton').click();
  await p.locator('#credits button').click();
  assert.equal(await p.locator('#credits').isVisible(),false);
  const ids=await p.locator('#choices [role=option]').evaluateAll(items=>items.map(n=>n.id.slice(7)));
  assert(ids.includes('gnome'));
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
    if(id==='gnome'){
     // A second grid row places the search field beside the filters on phones.
     const fits=await p.evaluate(async()=>{
      const rect=id=>document.getElementById(id).getBoundingClientRect();
      const searchIcon=new Image();
      searchIcon.src=JSON.parse(getComputedStyle(document.getElementById('q')).backgroundImage.slice(4,-1));
      await searchIcon.decode();
      return rect('warn').right<=rect('q').left && rect('q').right<=innerWidth
       && rect('copy').right<=rect('follow').left && rect('follow').right<=innerWidth;
     });
     assert(fits,'GNOME controls overlap at '+width);
    }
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
  await p.locator('#saveTheme').click();
  assert.equal(await p.evaluate(()=>JSON.parse(localStorage.getItem('tandemterminal.theme.v1')).id),'matrix');
  await p.reload();
  await p.locator('#log .line').first().waitFor();
  assert.equal(await p.locator('html').getAttribute('data-theme'),'matrix');
  assert.deepEqual(errors,[]);
  console.log('Offline file polling, desktop and mobile theme selection, storage, layout, filters and timestamp copying passed.');
 }finally{await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1});
