// The two braziers share a single rising heat field and one animation loop.
(()=>{
 const root=document.documentElement,torches=document.querySelectorAll?.('canvas.brazier');
 if(!torches?.length||typeof matchMedia!=='function'||typeof MutationObserver!=='function')return;
 const screens=Array.from(torches,c=>c.getContext?.('2d')).filter(Boolean);
 if(!screens.length)return;
 const motion=matchMedia('(prefers-reduced-motion: reduce)');
 const w=torches[0].width,h=torches[0].height,heat=new Float32Array(w*h);
 const frame=screens[0].createImageData(w,h),pixels=frame.data;
 let tick=0,seed=43,task=0,last=0;
 function random(){seed=seed*16807%2147483647;return seed/2147483647}
 function rise(){
  tick++;
  const pulse=20*Math.sin(tick*.56)+18*Math.sin(tick*.314);
  for(let x=0;x<w;x++){
   const fuel=285+pulse+60*Math.sin(x*.47+tick*.61);
   heat[(h-1)*w+x]=Math.abs(x-w/2)<w*.41?fuel*(.32+1.18*random()):0;
  }
  // Read lower rows first so heat rises and drifts through the same buffer.
  for(let y=0;y<h-1;y++){
   const offset=0.74*Math.sin(y*.116+tick*.24)+.72*Math.sin(y*.26+tick*.52);
   const row=Math.min(y+3,h-1)*w;
   const cooling=5.85+2.54*Math.sin(tick*.25+y*.106);
   for(let x=0;x<w;x++){
    const i=row+Math.round(x+offset+random()*3-1.5+(x-w/2)*.022);
    const next=i<=row||i>=row+w-1?0:(heat[i-1]+heat[i]+heat[i+1]+heat[i-w])*.25;
    const swirl=6*Math.sin(x*.235+y*.064+tick*.16)+5*Math.sin(x*.49+y*.19+tick*.61);
    heat[y*w+x]=Math.max(0,next+46*(random()-.5)-cooling+swirl);
   }
  }
 }
 function paint(){
  for(let i=0;i<heat.length;i++){
   const v=heat[i],p=i*4;
   pixels[p]=v*1.75;pixels[p+1]=(v-86)*1.45;pixels[p+2]=Math.max(8,(v-215)*.25);
   pixels[p+3]=Math.min(178,(v-42)*1.03,i/w*14);
  }
  for(const screen of screens)screen.putImageData(frame,0,0);
 }
 function animate(now){
  if(now-last>=45){rise();paint();last=now}
  task=requestAnimationFrame(animate);
 }
 function sync(){
  if(task)cancelAnimationFrame(task);
  task=0;
  if(root.dataset.theme!=='runescape'||document.hidden)return;
  // Start with a full flame even when reduced motion disables the loop.
  while(tick<52)rise();
  paint();
  if(!motion.matches&&typeof requestAnimationFrame==='function')task=requestAnimationFrame(animate);
 }
 new MutationObserver(sync).observe(root,{attributes:true,attributeFilter:['data-theme']});
 document.addEventListener('visibilitychange',sync);
 motion.addEventListener?.('change',sync);
 sync();
})();
