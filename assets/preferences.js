// An explicit link is a one-time preview. The most recently saved valid choice
// wins between this browser and the Windows preference captured at log start.
function savedIndex(choices, windowsChoice, getBrowserChoice){
 let preferred=windowsChoice;
 try{
   const local=JSON.parse(getBrowserChoice());
   if(local && Number.isSafeInteger(local.at) && local.at>0 &&
      choices.some(row=>row[0]===local.id) && (!preferred || local.at>=preferred.at))preferred=local;
 }catch{/* Private browsing and disabled storage still support the Windows setting. */}
 return choices.findIndex(row=>row[0]===preferred?.id);
}
