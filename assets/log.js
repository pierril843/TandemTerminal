
const $=id=>document.getElementById(id), box=$('log');
let mode='all',latest=null,rows=[],shown=[],following=true,stamp='',loading=false;
function follow(f){following=f;$('follow').setAttribute('aria-pressed',String(f));if(f)box.scrollTop=box.scrollHeight}
function render(reset=false){
 const old=box.scrollTop, q=$('q').value.trim().toLowerCase(),time=$('time').value;
 const previous=shown,machine=$('machine').value;shown=rows.filter(x=>(machine==='both'||x.source===machine)&&(time==='both'||time===x.t)&&(!q||(x.ts+' '+x.s).toLowerCase().includes(q))&&(mode==='all'||(mode==='cmd'?x.k==='cmd':['err','warn'].includes(x.k))));
 let fragment=document.createDocumentFragment();
 const extend=!reset&&previous.length<=shown.length&&previous.every((x,i)=>x.s===shown[i].s&&x.ts===shown[i].ts&&x.k===shown[i].k&&x.source===shown[i].source);
 for(const x of (extend?shown.slice(previous.length):shown)){
 const d=document.createElement('div'),n=document.createElement('span'),v=document.createElement('span');
 d.className='line '+x.k+' '+x.source;n.className='num';n.textContent=x.ts;n.title=x.detail+' · '+(x.source==='win'?'Local':x.source==='vm'?latest.guest:'Other');v.textContent=x.s;
 d.append(n,v);fragment.appendChild(d)}
 if(extend)box.append(fragment);else box.replaceChildren(fragment);
 $('count').textContent=shown.length.toLocaleString()+' of '+rows.length.toLocaleString()+' lines  ·  '+$('cmd').dataset.total+' commands';
 box.scrollTop=following?box.scrollHeight:reset?0:old;
}
function status(){
 if(!latest)return;
 const fresh=Date.now()-latest.now<20000,done=latest.done;
 $('m').textContent=done?'Saved':fresh?'Live':'Idle';
 $('status').className='status '+(fresh||done?'active':'paused');
 $('when').textContent='LOG '+new Date(latest.changed).toLocaleTimeString('en-GB',{hour:'2-digit',minute:'2-digit',second:'2-digit',fractionalSecondDigits:3});
}
window.receiveVM=data=>{
 const label=data.guest||'Remote';$('guestname').textContent=label;
 if($('machine').options){$('machine').options[0].textContent='Local + '+label;$('machine').options[2].textContent=label}
 latest=data;status();document.getElementById('timing').textContent=data.done?'Local time · Recorded on receipt':'Local time · Refresh 3s';if(data.key===stamp)return;stamp=data.key;
 rows=data.entries.map(([ts,detail,source,k,s,t])=>({ts,detail,source:source==='vm'||source==='win'?source:'other',k,s,t}));
 // Session totals for the score panel, independent of the selected filter.
 $('all').dataset.total=rows.length.toLocaleString();
 $('cmd').dataset.total=rows.filter(x=>x.k==='cmd').length.toLocaleString();
 $('warn').dataset.total=rows.filter(x=>x.k==='warn'||x.k==='err').length.toLocaleString();
 const hasOther=rows.some(x=>x.source==='other');
 $('machine').options[3].hidden=!hasOther;if(hasOther)$('machine').options[0].textContent='All sources';
 const last=rows.filter(x=>x.k==='cmd').pop();
 $('last').textContent=last?last.ts+'  '+last.s:'Waiting for commands';$('last').className=last?last.source:'';render();
};
function refresh(){
 status();if(loading)return;loading=true;
 const s=document.createElement('script');s.src='TandemTerminal.js?v='+Date.now();
 s.onload=s.onerror=()=>{loading=false;s.remove();if(!latest)$('m').textContent='Keep TandemTerminal.js beside this page'};document.head.append(s)
}
for(const id of ['all','cmd','warn'])$(id).onclick=()=>{mode=id;for(const i of ['all','cmd','warn'])$(i).setAttribute('aria-pressed',String(i===id));render(true)};
$('machine').onchange=()=>{$('machine').className=$('machine').value;render(true)};$('time').onchange=()=>render(true);$('q').oninput=()=>{if($('q').value)follow(false);render(true)};
$('follow').onclick=()=>follow(!following);
box.addEventListener('wheel',e=>{if(e.deltaY<0)follow(false)},{passive:true});
box.addEventListener('scroll',()=>{if(following&&box.scrollTop+box.clientHeight<box.scrollHeight-35)follow(false)});
// The two grid cells are a single record. Native browser selection inserts a newline
// between the cells, so serialize only the selected text when copying from the log.
function entryText(time,message){
 return time&&message?time+'  '+message:time||message;
}
function selectedLogText(range){
 const parent=range.commonAncestorContainer;
 if(parent!==box&&!parent.classList?.contains('line'))return range.toString();
 const fragment=range.cloneContents();
 const text=row=>entryText(row.querySelector('.num')?.textContent||'',row.querySelector('span:not(.num)')?.textContent||'');
 return parent===box?Array.from(fragment.children,text).join('\n'):text(fragment);
}
document.addEventListener('copy',e=>{
 if(e.defaultPrevented||!e.clipboardData||document.activeElement?.matches('input,textarea,[contenteditable]'))return;
 const sel=window.getSelection();
 if(!sel||sel.isCollapsed||sel.rangeCount!==1)return;
 const range=sel.getRangeAt(0);
 if(!box.contains(range.commonAncestorContainer))return;
 e.clipboardData.setData('text/plain',selectedLogText(range));
 e.preventDefault();
});
$('copy').onclick=async()=>{const txt=shown.map(x=>entryText(x.ts,x.s)).join('\n');try{await navigator.clipboard.writeText(txt);$('copy').textContent='Copied'}catch{const a=document.createElement('textarea');a.value=txt;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();$('copy').textContent='Copied'}setTimeout(()=>$('copy').textContent='Copy',1600)};
document.addEventListener('keydown',e=>{if(e.defaultPrevented||document.querySelector('dialog[open]'))return;if(e.key==='/'&&document.activeElement!==$('q')){e.preventDefault();$('q').focus()}else if(e.key==='Escape'&&document.activeElement===$('q')){$('q').value='';$('q').blur();render(true)}});
initThemes();
if(typeof initWorkflows==='function'){
 initWorkflows();
}else{
 refresh();
 const refreshTimer=setInterval(()=>{if(latest?.done)clearInterval(refreshTimer);else refresh()},3000);
}
