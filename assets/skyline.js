
(()=>{
 let seed=74;
 function rand(){seed=seed*16807%2147483647;return seed/2147483647}
 function dot(parent,x,y,w,h,col){
  const r=document.createElementNS('http://www.w3.org/2000/svg','rect');
  for(const [k,v] of Object.entries({x,y,width:w,height:h,fill:col}))r.setAttribute(k,v);
  document.getElementById(parent).append(r);
 }
 for(let i=0;i<92;i++)dot('stars',rand()*600,rand()*59,1,1.3,'#ebcffa');
 for(let sign of [-1,1]){
  for(let i=0;i<22;i++){
   const x=300+sign*(45+i*8),h=6+Math.floor(rand()*Math.min(38,5+i*2));
   dot('buildings',x,80-h,8,h,'#170e31');
   if(i%3===1)dot('buildings',x+4,73-h,1,7,'#150c2d');
   for(let j=0;j<2;j++)for(let y=82-h;y<78;y+=4)if(rand()>.62)dot('buildings',x+1+j*4,y,2,1.5,rand()>.5?'#d652cc':'#6d65f8');
  }
 }
})();
