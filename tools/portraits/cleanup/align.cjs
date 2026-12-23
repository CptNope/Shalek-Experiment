const sharp=require('sharp'),{dir,render}=require('./modelview.cjs')
const {min,max,round,cos,sin,abs}=Math
const paths=require(dir+'illustrations/sources.json')
async function drawing(i){
 const {data,info:{width:w,height:h}}=await sharp(dir+'illustrations/'+paths[i].split('/').pop()).ensureAlpha().raw().toBuffer({resolveWithObject:true})
 return {data,w,h}
}
const W=384,H=300
function fit(m,img){
 const {head,id}=m,{data,w,h}=img
 const az=head.view,el=id===35?.42:0
 const [X,Y,Z]=head.bones[4].slice(5)
 const mid=X*cos(az)-Z*sin(az),size=id===35?660:1000
 const top=.514*cos(el)-(X*sin(az)+Z*cos(az))*sin(el)
 const model=render(m,az,W,H,size,top,mid,el)
 let x0=w,x1=0,y0=h,y1=0,cols=[]
 for(let y=0;y<h;y++)for(let x=0;x<w;x++)if(data[(y*w+x)*4+3]>180){
  x0=min(x0,x);x1=max(x1,x);y0=min(y0,y);y1=max(y1,y)
 }
 for(let y=y0;y<y0+(y1-y0)*.094;y++)for(let x=0;x<w;x++)if(data[(y*w+x)*4+3]>180)cols.push(x)
 cols.sort((a,b)=>a-b)
 let scale=(y1-y0)/size
 const {out,z}=model,pts=[]
 for(let y=12;y<(id===35?210:194);y++)for(let x=82;x<W-82;x++){
  let k=y*W+x
  if(z[k]<-1)continue
  let edge=0
  for(let j of [-3,3,W*3,-W*3])if(z[k+j]>-1)edge=max(edge,abs(out[(k+j)*3+1]-out[k*3+1]))
  if(y%4===1&&x%4===0||edge>29&&y%2===0&&x%2===1){
   pts.push(x-W/2,y-113,out[k*3],out[k*3+1],out[k*3+2],(1+min(edge/64,1))*(abs(y-120)<52?1.5:1))
  }
 }
 const center=cols[cols.length>>1],start=[center,y0+scale*99,scale,scale,0,0]
 function score(p,step=6,cutoff=95){
  const [dx,dy,sx,sy,tx,ty]=p
  let d=0
  for(let j=0;j<pts.length;j+=step){
   const x=pts[j],y=pts[j+1],xx=round(dx+sx*x+tx*y),yy=round(dy+sy*y+ty*x),o=(yy*w+xx)*4
   const diff=xx<0||yy<0||xx>=w||yy>=h||data[o+3]<175?cutoff:min(cutoff,(abs(data[o]-pts[j+2])+abs(data[o+1]-pts[j+3])+abs(data[o+2]-pts[j+4]))*.333)
   d+=pts[j+5]*diff
  }
  return d*step/pts.length
 }
 let ranked=[]
 for(let dx=-80;dx<=80;dx+=4)for(let dy=-30;dy<=30;dy+=5)for(let s of [.89,1,1.11]){
  let p=[center+dx*scale,start[1]+dy*scale,s*scale,s*scale,0,0]
  ranked.push([score(p,36),p])
 }
 ranked.sort((a,b)=>a[0]-b[0])
 for(let it=0;it<7;it++){
  let cand=[]
  for(let [,p] of ranked.slice(0,8)){
   let step=it<3?12:6,best=score(p,step)
   for(let ii=0;ii<2;ii++)for(let j of [0,1,2,3,4,5]){
    const jump=scale*[2.4,2.4,.049,.049,.019,.019][j]*.658**it
    let opt=p
    for(let dir of [-2,-1,1,2]){
     let q=p.slice();q[j]+=dir*jump
     if(abs(q[2]/scale-1)>.24||abs(q[3]/scale-1)>.22||abs(q[4]/scale)>.09||abs(q[5]/scale)>.09)continue
     let r=score(q,step)
     if(r<best){best=r;opt=q}
    }
    p=opt
   }
   cand.push([best,p])
  }
  ranked=cand.sort((a,b)=>a[0]-b[0])
 }
 let [loss,p]=ranked[0]
 return {mid,top,size,az,el,loss,p}
}
function projection(par,x,y,z){
 const {mid,top,size,az,el,p}=par
 const px=(x*cos(az)-z*sin(az)-mid)*size,py=(top-y*cos(el)+(x*sin(az)+z*cos(az))*sin(el))*size-113
 return [p[0]+px*p[2]+py*p[4],p[1]+py*p[3]+px*p[5]]
}
module.exports={drawing,fit,projection}
