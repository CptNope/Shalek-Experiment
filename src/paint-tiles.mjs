// Paints the five surface swatches used by the map. The results are saved as
// src/paint-0..4.webp, so visitors never wait for this. Open paint-tiles.html
// through a local web server to repaint them.
const {sin,cos,PI,max}=Math,tau=PI*2
// Painted swatches. A repeatable brush engine stamps the same mark across
// opposite edges of each swatch, allowing the UVs to repeat without seams.
function paintTile(type){
 const paper=document.createElement('canvas'),n=512
 paper.width=paper.height=n
 const ctx=paper.getContext('2d',{willReadFrequently:true})
 let state=13869+1231*type
 const rng=()=>((state=Math.imul(1664525,state)+1013904223>>>0)/4294967296)
 const range=(a,b)=>a+(b-a)*rng(),tone=p=>p[Math.floor(rng()*p.length)]
 const colors=[
 ['#bfc578','#96ab60','#8a9f56','#dfd38c','#b0b76a','#e5cf95','#819559'],
 ['#e8c1a6','#bd8670','#e6b793','#ffdfb3','#cc977f','#fbe1c7','#b77d69'],
 ['#477536','#244f38','#799134','#a3ae3c','#40683a','#abbb42','#1f5140'],
 ['#475b70','#303d58','#2e425a','#699392','#657783','#9ab4a5','#24334c'],
 ['#838486','#252934','#595664','#b3ada4','#918981','#fff9dd','#433949']
 ][type]
 ctx.fillStyle=colors[0];ctx.fillRect(0,0,n,n)
 function mark(x,y,w,h,angle,color,ink,style=0){
  let line=new Path2D(),r=Math.max(w,h)*1.28
  if(style===1){
   line.moveTo(-w,0);line.bezierCurveTo(-.3*w,-1.8*h,.67*w,-.72*h,w,-h*.65)
   line.bezierCurveTo(.54*w,h,0,h*1.45,-w,0)
  }else if(style===2){
   line.moveTo(-w,0);line.quadraticCurveTo(.08*w,h*1.88,w,-.22*h)
   line.quadraticCurveTo(.25*w,h*1.22,-w,0)
  }else{
   for(let i=0;i<19;i++){
    let a=i*tau/19,j=range(.85,1.12);line.lineTo(w*cos(a)*j,h*sin(a)*j)
   }
  }
  line.closePath();ctx.globalAlpha=ink;ctx.fillStyle=color
  for(let dx of (x<r?[0,n]:x>n-r?[0,-n]:[0]))for(let dy of (y<r?[0,n]:y>n-r?[0,-n]:[0])){
   ctx.setTransform(cos(angle),sin(angle),-sin(angle),cos(angle),x+dx,y+dy)
   ctx.fill(line)
  }
 }
 // Glazed pools with split-brush edges.
 for(let i=0;i<1550;i++){
  let x=rng()*n,y=rng()*n,a=range(-.8,.6),w=(i<160?64:i<700?27:11)*range(.26,1.34),h=w*range(.28,.91)
  let color=tone(colors)
  mark(x,y,w,h,a,color,range(.048,.21))
  for(let j=0;j<4;j++){
   let off=h*range(-1.05,1.05)
   mark(x-off*sin(a),y+off*cos(a),w*range(.56,1.24),range(.43,1.62),a,color,.117,1)
  }
 }
 if(type===1||type===3){
  for(let i=0;i<152;i++){
   let x=rng()*n,y=rng()*n,w=range(3.5,type===1?16:26),h=w*range(.66,1.09)
   mark(x,y,w,h,0,colors[1],type===1?.27:.48)
   mark(x-1,y+.12*h,w*.66,h*.65,0,colors[4],.36)
   mark(x,y+h*.49,w*.91,h*.73,-.18,colors[5],.44,2)
   if(i%3===0)mark(x-w*.35,y-h*.35,w*.33,h*.123,-.44,colors[5],.48,1)
  }
 }
 if(type===2){
  for(let i=0;i<194;i++){
   let x=rng()*n,y=rng()*n,a=rng()*tau
   mark(x,y+4,26,22,a,colors[1],.68)
   for(let j=0;j<12;j++){
    let b=a+j*2.4,d=range(4,26),px=x+d*cos(b),py=y+d*sin(b),w=range(5,13)
    mark(px,py,w,.73*w,b,colors[6],.71,1)
    mark(px-1,py-2,w,.71*w,b,tone([colors[3],colors[2],colors[0],colors[5]]),range(.49,.85),1)
    mark(px-2,py-2,w*.7,.9,b,'#d9d566',.47,1)
   }
  }
 }
 if(type===0)for(let i=0;i<154;i++){
  const x=rng()*n,y=rng()*n
  mark(x,y,8,2.1,.04,colors[1],.34)
  for(let j=-1;j<=1;j++){
   let w=range(2.8,6.4),a=-1.59+j*.51
   mark(x+w*cos(a),y+w*sin(a),w,range(.68,1.87),a,colors[6],.65,1)
   mark(x-1+w*cos(a),y-2+w*sin(a),w,.82,a,'#f1e49c',.68,1)
  }
 }
 for(let i=0;i<2800;i++){
  let x=n*rng(),y=n*rng(),w=range(.45,2.51)
  mark(x,y,w*range(1,2.31),w*.7,range(-1.06,.55),tone(colors),range(.14,.7),1)
 }
 ctx.resetTransform()
 let image=ctx.getImageData(0,0,n,n),d=image.data
 for(let i=0;i<d.length;i+=4){
  let v=(rng()+rng()-1)*21
  d[i]+=v;d[i+1]+=v;d[i+2]+=v
 }
 ctx.putImageData(image,0,0)
 return paper
}
// Keep the artist swatches independent from the orbital camera.
// Paint over the underwashes in model space, at two distinct brush sizes.
// Each stamp has an asymmetric contour, an opaque body and a dry, lifted edge.
function overpaint(ctx,kind){
 let state=491047+kind*317
 const rnd=()=>((state=Math.imul(1664525,state)+1013904223>>>0)/4294967296)
 const r=(a,b)=>a+rnd()*(b-a),choose=a=>a[Math.floor(rnd()*a.length)]
 function dab(x,y,w,h,rot,col,opacity,style=0){
  const p=new Path2D()
  if(style===1){
   p.moveTo(-1,.4);p.bezierCurveTo(-.98,-.48,-.212,-1.28,.38,-.83)
   p.quadraticCurveTo(1.1,-.61,.84,.21);p.quadraticCurveTo(.6,-.24,.28,.013)
   p.bezierCurveTo(-.11,.2,-.4,.67,-.55,.88);p.quadraticCurveTo(-.88,.98,-1,.4)
  }else if(style===2){
   p.moveTo(-1,.45);p.bezierCurveTo(-.4,-.52,-.26,-1.25,.99,-.24)
   p.bezierCurveTo(.53,-.16,-.16,.84,-.94,.82)
  }else{
   const pts=Array.from({length:11},(_,j)=>{
    let a=j*tau/11,k=r(.81,1.17);return [k*cos(a),k*sin(a)]
   })
   for(let j=0;j<=11;j++){
    const [a,b]=pts[j%11],[c,d]=pts[(j+1)%11],X=(a+c)*.5,Y=(b+d)*.5
    if(!j)p.moveTo(X,Y);else p.quadraticCurveTo(a,b,X,Y)
   }
  }
  p.closePath()
  ctx.fillStyle=col;ctx.globalAlpha=opacity
  let pad=1.32*max(w,h)
  for(let a of x<pad?[0,512]:x>512-pad?[0,-512]:[0])for(let b of y<pad?[0,512]:y>512-pad?[0,-512]:[0]){
   ctx.setTransform(w*cos(rot),w*sin(rot),-h*sin(rot),h*cos(rot),x+a,y+b)
   ctx.fill(p)
  }
 }
 ctx.save();ctx.resetTransform()
 const grounds=['#c5c47d','#e1c5ac','#355939','#486b78']
 ctx.fillStyle=grounds[kind];ctx.globalAlpha=[.59,.68,.73,.64][kind];ctx.fillRect(0,0,512,512)
 const colors=[
  ['#939e59','#c3c680','#d5cd91','#b6ba6b','#e5d5b2','#a9b569','#ece2c9'],
  ['#cfaa91','#d9b69b','#c59e88','#eddac1','#e2c7b3','#f0dac0'],
  ['#214e3c','#4e783a','#375f35','#94b345','#648632','#acc54c','#7f9d36'],
  ['#385866','#33485c','#628391','#41596a','#57747a','#283c54','#557e80']
 ][kind]
 for(let j=0;j<60;j++){
  let w=r(24,107)
  dab(512*rnd(),512*rnd(),w,w*r(.4,.95),r(-1,1),choose(colors),r(.18,.41))
 }
 if(kind===0){
  for(let j=0;j<42;j++){
   let x=r(0,512),y=r(0,512),w=r(15,62),c=choose(colors)
   dab(x,y,w,w*.8,r(-.7,.8),c,.58)
   dab(x+.79*w,y+.41*w,w*.62,w*.45,.38,c,.52)
  }
  for(let i=0;i<28;i++){
   let x=r(0,512),y=r(0,512),w=r(5,11)
   for(let j=0;j<3;j++){
    let u=x+w*j,v=y+w*r(-1,1)
    dab(u,v,w*.84,w*1.37,-.35,'#688d38',.79)
    dab(u-1,v-3,w*.72,w,-.57,'#a3b752',.94,1)
   }
  }
 }else if(kind===2){
  for(let j=0;j<202;j++){
   let x=r(0,512),y=r(0,512),w=r(9,39),a=r(-1.6,1.6)
   dab(x,y,w,w*1.12,a,choose(['#193f37','#284c34','#355c33']),.81)
   for(let k=0;k<4;k++){
    let u=x+w*r(-.77,.75),v=y+w*r(-1,.48),q=w*r(.29,.7)
    let theta=a+k*1.56
    dab(u,v,q*.93,q*1.33,theta,choose(colors),r(.76,1))
    if(rnd()<.59) dab(u-q*.16,v-q*.41,q*.87,q*.86,theta*.57,choose(['#adc745','#87a536','#c2ce66']),r(.58,.93),1)
   }
  }
 }else{
  const rock=kind===3
  for(let j=0;j<(rock?121:85);j++){
   let x=512*rnd(),y=512*rnd(),w=r(11,37),h=w*r(.69,1.14),a=r(-.68,.68)
   let c=choose(colors)
   dab(x,y,w,h,a,c,r(.44,.87))
   if(rnd()<.81)dab(x-w*.024,y+h*.019,w*r(.42,.68),h*.61,a,rock?'#24354f':'#b48e76',rock?.52:.395)
   if(rnd()<.53)dab(x-.164*w,y-h*.24,w*.83,h*.69,a-.26,rock?'#628991':'#f4dfc7',.49,1)
  }
 }
 for(let j=0;j<238;j++){
  const x=512*rnd(),y=512*rnd(),w=r(2,15)
  dab(x,y,w,r(1,4),r(-1,.52),choose(colors),r(.15,.54),2)
 }
 ctx.restore()
}


export function swatches(plate){
 const papers=Array.from({length:5},(_,i)=>paintTile(i))
 for(let i=0;i<4;i++){
  const ctx=papers[i].getContext('2d'),w=plate.width/2,h=plate.height/2
  ctx.globalAlpha=[.77,.79,.88,.74][i]
  ctx.drawImage(plate,(i%2)*w+5,Math.floor(i/2)*h+5,w-10,h-10,0,0,512,512)
  overpaint(ctx,i)
 }
 return papers
}
