function initThemes(){
 const choices=@@FILE:themes.json@@;
 const sources=@@FILE:sources.json@@;
 const sessionChoice=@@PREFERENCE@@;
 const trigger=$('theme'),list=$('choices'),save=$('saveTheme');
 const indexOf=id=>choices.findIndex(row=>row[0]===id);
 let selected=0,active=0,stored=-1,noticeTimer,typeTimer,typed='';
 function loadDefault(){
   return savedIndex(choices,sessionChoice,()=>browserTheme(localStorage));
 }
 function updateDefault(){
   stored=loadDefault();
   save.textContent=stored===selected?'★ Default':'Save default';
   save.title=stored===selected?'Current default for this terminal':'Save as default for future sessions in this browser profile';
   for(let i=0;i<choices.length;i++)list.children[i].querySelector('.star').textContent=i===stored?'★':'';
 }
 function notify(message){
   clearTimeout(noticeTimer);
   $('notice').textContent=message;
   noticeTimer=setTimeout(()=>$('notice').textContent='',3600);
 }
 function apply(i){
   const [id,icon,name]=choices[i];
   // Preserve the first readable line when switching between differently sized layouts.
   const top=box.getBoundingClientRect().top;
   const anchor=following?null:Array.prototype.find.call(box.children,el=>el.getBoundingClientRect().bottom>top);
   const offset=anchor?anchor.getBoundingClientRect().top-top:0;
   document.documentElement.dataset.theme=id;
   selected=i;
   $('themeName').textContent=name;
   $('themeIcon').textContent=icon;
   trigger.title=name;
   $('notice').textContent='';
   for(const option of list.children)option.setAttribute('aria-selected',String(option===list.children[i]));
   updateDefault();
   if(following)box.scrollTop=box.scrollHeight;
   else if(anchor)box.scrollTop+=anchor.getBoundingClientRect().top-box.getBoundingClientRect().top-offset;
 }
 function highlight(i){
   active=(i+choices.length)%choices.length;
   const option=list.children[active];
   for(const item of list.children)item.classList.toggle('active',item===option);
   list.setAttribute('aria-activedescendant',option.id);
   option.scrollIntoView({block:'nearest'});
 }
 function close(returnFocus=true){
   list.hidden=true;
   trigger.setAttribute('aria-expanded','false');
   typed='';
   if(returnFocus)trigger.focus({preventScroll:true});
 }
 function open(){
   updateDefault();list.hidden=false;
   trigger.setAttribute('aria-expanded','true');
   list.focus({preventScroll:true});highlight(selected);
 }
 choices.forEach(([id,icon,name,a,b],i)=>{
   const item=document.createElement('div');
   item.id='choice-'+id;item.setAttribute('role','option');item.setAttribute('aria-label',name);
   item.innerHTML='<span aria-hidden="true"></span><span></span><span class="star"></span><i></i>';
   item.children[0].textContent=icon;
   item.children[1].textContent=name;
   item.lastChild.style.background=b?'linear-gradient(135deg,'+a+' 50%,'+b+' 50%)':a;
   item.addEventListener('click',()=>{close();apply(i)});
   list.append(item);
 });
 trigger.onclick=()=>{if(list.hidden)open();else close()};
 trigger.onkeydown=e=>{if(['ArrowUp','ArrowDown'].includes(e.key)){e.preventDefault();open()}};
 list.onkeydown=e=>{
   if(e.altKey||e.ctrlKey||e.metaKey)return;
   const k=e.key;
   const columns=getComputedStyle(list).display==='grid'?2:1;
   if(k==='Tab'){close();return}
   if(k==='Escape')close();
   else if(k==='Enter'||k===' '){close();apply(active)}
   else if(k==='ArrowLeft'||k==='ArrowRight')highlight(active+(k==='ArrowLeft'?-1:1));
   else if(k==='ArrowUp'||k==='ArrowDown'){
     const column=active%columns;
     const last=column+Math.floor((choices.length-1-column)/columns)*columns;
     highlight(k==='ArrowUp'?(active===column?last:active-columns):(active===last?column:active+columns));
   }
   else if(k==='Home'||k==='End')highlight(k==='Home'?0:choices.length-1);
   else if(k==='PageUp'||k==='PageDown')highlight(Math.max(0,Math.min(choices.length-1,active+(k==='PageUp'?-6:6)*columns)));
   else if(k.length===1){
     typed+=k.toLowerCase();clearTimeout(typeTimer);typeTimer=setTimeout(()=>typed='',650);
     let match=choices.findIndex(c=>c[2].toLowerCase().startsWith(typed));
     if(match<0)match=choices.findIndex(c=>c[2].toLowerCase().includes(typed)||c[0].startsWith(typed));
     if(match!==-1)highlight(match);
   }else return;
   e.preventDefault();e.stopPropagation();
 };
 for(const type of ['pointerdown','focusin'])document.addEventListener(type,e=>{
   if(!list.hidden&&!list.contains(e.target)&&!trigger.contains(e.target))close(false);
 });
 document.addEventListener('keydown',e=>{
   if(!list.hidden||$('credits').open||e.altKey||e.ctrlKey||e.metaKey||e.isComposing||e.target.matches('input,select,textarea,[contenteditable]'))return;
   if(/^[1-4]$/.test(e.key))apply(Number(e.key)-1);
 });
 save.onclick=()=>{
   try{
     localStorage.setItem(themeStorageKey,JSON.stringify({id:choices[selected][0],at:Date.now()}));updateDefault();
     if(stored!==selected)throw Error();
     notify(choices[selected][2]+' saved in this browser profile.');
   }catch{notify('Browser storage unavailable. Use the terminal’s theme command to save '+choices[selected][2]+'.')}
 };
 window.addEventListener('storage',e=>{if(e.key===themeStorageKey||e.key===null)updateDefault()});
 for(const credit of sources){
   const row=document.createElement('div'),source=document.createElement('a'),file=document.createElement('a');
   const theme=choices[indexOf(credit.id==='osrs'?'runescape':credit.id)];
   source.textContent=theme[1]+' '+theme[2]; source.href=credit.url;
   file.textContent=credit.creator+' ↗';file.href=credit.image;
   for(const link of [source,file]){link.target='_blank';link.rel='noopener noreferrer'}
   row.append(source,file);$('creditList').append(row);
 }
 $('creditsButton').onclick=()=>$('credits').showModal();
 // The initial page theme is independent of the picker's numbered shortcuts.
 const fallback=indexOf(document.documentElement.dataset.theme);
 const requested=indexOf(new URLSearchParams(location.search).get('theme'));
 const preferred=requested>=0?requested:loadDefault();
 apply(preferred>=0?preferred:Math.max(0,fallback));
}
