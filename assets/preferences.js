const themeStorageKey='tandemterminal.theme.v1';
function browserTheme(storage){
 const current=storage.getItem(themeStorageKey);
 if(current!==null)return current;
 // The old viewer used an account-prefixed key. Read only that value and
 // leave it untouched so that previously saved session pages keep working.
 for(let i=0;i<storage.length;i++){
   const key=storage.key(i);
   if(/^[\w-]+\.syslog\.theme\.v1$/.test(key))return storage.getItem(key);
 }
 return null;
}

// An explicit link is a one-time preview. The most recently saved valid choice
// wins between this browser and the preference captured at session start.
function savedIndex(choices, sessionChoice, getBrowserChoice){
 let preferred=sessionChoice;
 try{
   const local=JSON.parse(getBrowserChoice());
   if(local && Number.isSafeInteger(local.at) && local.at>0 &&
      choices.some(row=>row[0]===local.id) && (!preferred || local.at>=preferred.at))preferred=local;
 }catch{/* The session preference still works with browser storage disabled. */}
 return choices.findIndex(row=>row[0]===preferred?.id);
}
