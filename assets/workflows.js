// Only included in the private workflow viewer. Offline pages use their own log.
function initWorkflows(){
 const toggle=$('wfSwitch'), picker=$('wfPicker'), find=$('wfFind'), list=$('wfList');
 const star=$('wfStar'), days=$('wfDays'), message=$('wfMessage');
 const date=new Intl.DateTimeFormat(undefined,{dateStyle:'medium',timeStyle:'short'});
 let catalog={sessions:[],days:30}, selected='', initial=true, saving=false;
 let pending, revision=0, catalogBusy=false, notice;
 const current=()=>catalog.sessions.find(item=>item.id===selected);
 function announce(text){
  clearTimeout(notice);
  message.hidden=false;message.textContent=text;
  notice=setTimeout(()=>{message.hidden=true},4000);
 }
 function showList(){
  const query=find.value.trim().toLowerCase();
  const focus=document.activeElement?.dataset.workflow;
  const nodes=document.createDocumentFragment();
  for(const group of ['Starred','Open','Saved']){
   const matches=catalog.sessions.filter(item=>
    (item.starred?'Starred':item.done?'Saved':'Open')===group && item.title.toLowerCase().includes(query));
   if(!matches.length)continue;
   const heading=document.createElement('h3');
   heading.textContent=group;nodes.append(heading);
   for(const item of matches){
    const button=document.createElement('button'),title=document.createElement('strong'),info=document.createElement('small');
    button.dataset.workflow=item.id;
    button.setAttribute('aria-current',String(item.id===selected));
    title.textContent=item.title;
    info.textContent=(item.done?'Saved':'Open')+' · '+date.format(item.changed);
    button.append(title,info);
    button.onclick=()=>{picker.close();if(selected!==item.id)select(item.id)};
    nodes.append(button);
   }
  }
  if(!nodes.childElementCount)nodes.append(query?'No matches':'No sessions yet. Start a session or add a saved one.');
  list.replaceChildren(nodes);
  if(focus)Array.from(list.querySelectorAll('button')).find(b=>b.dataset.workflow===focus)?.focus({preventScroll:true});
 }
 function controls(){
  const item=current();
  $('wfCurrent').textContent=item?.title||'Choose a session';
  toggle.title=item?'Switch workflows · '+item.title:'Switch workflows';
  star.disabled=!item||saving;
  star.title=item?.starred?'Unstar this workflow':'Star to keep in history';
  star.setAttribute('aria-pressed',String(!!item?.starred));
  star.textContent=item?.starred?'★':'☆';
  days.disabled=saving;days.value=String(catalog.days);
  if(picker.open)showList();
 }
 function clearLog(label){
  latest=null;stamp='';rows=[];shown=[];box.replaceChildren();
  $('q').value='';$('time').value=$('machine').value='both';$('machine').className='both';
  $('machine').options[0].textContent='Local + Remote';$('machine').options[2].textContent='Remote';
  $('machine').options[3].hidden=true;$('guestname').textContent='Remote';
  for(const id of ['all','cmd','warn'])$(id).dataset.total='0';
  $('last').textContent=label;$('last').className='';$('when').textContent='';
  $('m').textContent='Idle';$('status').className='status paused';$('timing').textContent='Local time';
  $('all').click();follow(true);
 }
 async function read(){
  if(!selected||pending||latest?.done)return;
  const request=new AbortController(),id=selected;
  pending=request;
  try{
   const result=await fetch('session/'+encodeURIComponent(id)+'?key='+encodeURIComponent(stamp),{signal:request.signal});
   if(result.status===204)return;
   if(!result.ok)throw new Error();
   const snapshot=await result.json();
   if(request===pending&&id===selected)window.receiveVM(snapshot);
  }catch{
   if(request===pending)clearLog('Session unavailable. Check the folder or select another workflow.');
  }finally{
   if(request===pending)pending=null;
  }
 }
 function select(id){
  pending?.abort();pending=null;
  selected=id;
  clearLog(id?'Loading workflow…':'Choose a workflow to view its log.');
  controls();read();
 }
 function accept(next){
  const changed=JSON.stringify(next)!==JSON.stringify(catalog);
  catalog=next;
  if(initial&&next.sessions.length){
   initial=false;
   select((next.sessions.find(s=>!s.done)||next.sessions[0]).id);
  }else if(selected&&!current()){
   select('');
   announce('Removed from history. The original log is still on disk.');
  }else if(changed||days.disabled){
   controls();
  }
 }
 async function poll(){
  status();
  if(saving||catalogBusy)return;
  const before=revision;catalogBusy=true;
  try{
   const response=await fetch('catalog');
   if(!response.ok)throw new Error();
   const data=await response.json();
   if(before!==revision)return;
   accept(data);
   read();
  }catch{
   if(before===revision){
    $('m').textContent='Offline';$('status').className='status paused';
    days.disabled=star.disabled=true;
    if(initial)$('last').textContent='Workflow viewer unavailable. Restart it and open the new address.';
   }
  }finally{catalogBusy=false}
 }
 async function save(route,value,description){
  if(saving)return;
  revision++;saving=true;star.disabled=days.disabled=true;
  try{
   const response=await fetch(route,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(value)});
   if(!response.ok)throw new Error();
   accept(await response.json());
   if(selected)announce(description);
  }catch{announce('Could not save. Check that the workflow viewer is running.')}
  finally{saving=false;controls()}
 }
 toggle.onclick=()=>{
  const at=toggle.getBoundingClientRect();
  picker.style.setProperty('--top',Math.max(8,at.bottom+8)+'px');
  picker.style.setProperty('--left',Math.max(10,Math.min(at.left,innerWidth-430))+'px');
  find.value='';showList();picker.showModal();find.focus();
  toggle.setAttribute('aria-expanded','true');
 };
 picker.onclose=()=>{toggle.setAttribute('aria-expanded','false');toggle.focus()};
 $('wfClose').onclick=()=>picker.close();
 picker.onclick=e=>{
  const r=picker.getBoundingClientRect();
  if(e.target===picker&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom))picker.close();
 };
 find.oninput=showList;
 find.onkeydown=e=>{
  if(e.key==='Enter'||e.key==='ArrowDown'){
   e.preventDefault();
   const first=list.querySelector('button');
   if(e.key==='Enter')first?.click();else first?.focus();
  }
 };
 list.onkeydown=e=>{
  if(!['ArrowUp','ArrowDown'].includes(e.key))return;
  e.preventDefault();
  const buttons=Array.from(list.querySelectorAll('button'));
  const target=buttons.indexOf(document.activeElement)+(e.key==='ArrowUp'?-1:1);
  (target<0?find:buttons[target])?.focus();
 };
 star.onclick=()=>{
  const starred=!current().starred;
  save('star',{id:selected,starred},starred?'Starred. This workflow stays in history.':'Unstarred. The history limit now applies.');
 };
 days.title='Open and starred workflows stay. Original files are never deleted.';
 days.onchange=()=>save('retention',{days:Number(days.value)},'History updated for all workflows. Original files stay on disk.');
 clearLog('Start a new session or add a saved one to see it here.');
 poll();setInterval(poll,3000);
}
