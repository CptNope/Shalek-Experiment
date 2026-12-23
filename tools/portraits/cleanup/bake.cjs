const fs=require('fs'),sharp=require('sharp')
const {scan,body,render,dir,ids}=require('./modelview.cjs'),{drawing,projection,fit}=require('./align.cjs')
const {boundaries,ramp,mix,outfits,rgb}=require('./materials.cjs')
const {cos,sin,min,max,abs,round,hypot}=Math
function nearColor(img,x,y){
 const {data,w,h}=img
 if(x<0||y<0||x>=w-1||y>=h-1)return null
 const a=x|0,b=y|0,t=x-a,s=y-b,at=(a+b*w)*4
 if(data[at+3]<252)return null
 const c=[]
 for(let j=0;j<3;j++)c[j]=(data[at+j]*(1-t)+data[at+j+4]*t)*(1-s)+(data[at+j+w*4]*(1-t)+data[at+j+w*4+4]*t)*s
 return c
}
const eyeLevel=[400,380,389,390,397,392,393,394,403,398,392,400,389,388,396,392,391,385,395,399,391,400,367,401,390,400,390,399,398,386,393,389,398,394,397,0,397,393]
const frames={0:'372927',1:'1e171a',4:'251e22',7:'958074',9:'342624',15:'392822',16:'98807d',18:'cfad87',31:'68594e',33:'602f1f',37:'584640'}
const locks=[8,9,14,16,19,20,21,23,25,27,28,32,33]
function profile(id,c,skin,x,y,z,front){
 if(id===37)x=-x
 const v=y-eyeLevel[id]
 if(id===29||id===35||id===36||x>-17||x<-90||v>54||v<-84||z<-18)return c
 const long=locks.includes(id),beard=[1,2,4,7,11,12,24,34].includes(id)
 const from=long?(id===20||id===16?28:32):id===1?19:2
 const cheek=ramp(-16,-34,x)*ramp(long?-61:-74,long?-49:-57,x)*ramp(from-6,from+8,z)*ramp(beard?-37:-74,beard?-24:-56,v)*ramp(26+(z-30)*.21,8,v)
 const side=ramp(60,42,z),hidden=max(1-front,side)
 const strength=cheek*hidden*ramp(0,1,max(side,ramp(-25,-41,x),ramp(-8,-23,v)))
 c=mix(c,skin,.987*strength)
 if(!long&&x<-34&&v>3&&z<50){
  const target=rgb(outfits[id].split(' ')[3])
  c=mix(c,target,ramp(52,28,z)*ramp(3,26+.38*(z-28),v)*ramp(-34,-52,x)*(1-front))
 }
 if(frames[id]&&v>-4&&v<15){
  const line=6+.027*(z-30)
  const amount=ramp(-31,-46,x)*ramp(63,47,z)*ramp(long?36:5,long?45:19,z)*ramp(2.5,.6,abs(v-line))
  if(amount>0)c=mix(c,rgb(frames[id]),amount)
 }
 return c
}
function makeAtlas(m,img,R){
 const {S,uv,pos,b,tex,id,head}=m
 const p=fit(m,img),az=p.az,el=p.el,sa=sin(az),ca=cos(az),ce=cos(el),se=sin(el)
 const w=1344,h=1344,scale=1200
 const {z:depth}=render(m,az,w,h,scale,.56,0,el)
 const paint=boundaries(m)
 const atlas=Buffer.alloc(R*R*3),valid=new Uint8Array(R*R),uv2=Float32Array.from(uv,x=>x*(R/S))
 const bones=new Float32Array(pos.length)
 for(let j=0;j<b.b.length;j++){
  const ix=b.b[j],weight=b.w[j]/255,k=(j>>2)*3
  if(ix===0)bones[k+2]+=weight
  if(ix>=5)bones[k+((ix-5)%6>=3?1:0)]+=weight
 }
 const hx=head.bones[4][5]*1000,hz=head.bones[4][7]*1000
 const skin=rgb(outfits[id].split(' ')[2])
 // Some folds share UVs with exposed surfaces. Rank only the overlapping
 // pixels by how often each surface can be seen around the turntable.
 const coverage=new Uint8Array(R*R),priority=new Float32Array(R*R)
 scan(uv2,b.i,R,R,j=>coverage[j]++)
 const views=Array.from({length:8},(_,i)=>{
  const a=az+i*Math.PI/4
  return {c:cos(a),s:sin(a),depth:render(m,a,640,640,600,.53).z}
 })
 function sample(j,a,q,d,l,s,t){
  valid[j]=1
  const interp=(arr,k)=>arr[3*a+k]*l+arr[3*q+k]*s+arr[3*d+k]*t
  const x=interp(pos,0),y=interp(pos,1),z=interp(pos,2)
  const nx=interp(b.n,0)/127,ny=interp(b.n,1)/127,nz=interp(b.n,2)/127
  const face=ce*(nx*sa+nz*ca)+ny*se,dist=x*sa+z*ca
  const px=round((x*ca-z*sa)*scale+w/2-.5),py=round((.56-y*ce+dist*se)*scale-.5)
  const dz=depth[py*w+px]-dist*ce-y*se
  const front=ramp(.025,.47,face)*ramp(.014,.002,dz)
  if(coverage[j]>1){
   let score=.001+front
   if(id===13&&x>.032&&x<.087&&y>.012&&y<.157&&z<.078)score+=2
   if(id===0&&x<-.098&&y<.088&&y>-.096||id===19&&x<-.15&&y<.15&&y>-.075)score+=10
   for(const v of views){
    const col=round((x*v.c-z*v.s)*600+319.5),row=round((.53-y)*600-.5)
    const delta=v.depth[row*640+col]-x*v.s-z*v.c
    score+=ramp(.008,.001,delta)*max(0,nx*v.s+nz*v.c)
   }
   if(score<=priority[j])return
   priority[j]=score
  }
  const offset=3*((j%R*S/R|0)+((j/R|0)*S/R|0)*S)
  let c=[tex[offset],tex[offset+1],tex[offset+2]]
  c=paint(x*1000,y*1000,z*1000,c,nx,ny,nz,front,interp(bones,0),interp(bones,1),interp(bones,2))
  // Sample the original artwork in rest space, only on surfaces visible from
  // its fitted camera. Clothing, pets and props never take part in this pass.
  const dx=x*1000-hx,dz0=z*1000-hz,radial=hypot(dx,dz0)
  if(y>head.bones[4][3]&&front>.01&&radial<(id===35?184:137)){
   const [u,v]=projection(p,x,y,z)
   const ref=nearColor(img,u,v)
   if(ref){
    const height=(p.top-y*ce+dist*se)*p.size
    const width=abs((x*ca-z*sa-p.mid)*p.size)
    const distFromTop=height+(id===22?-32:0)
    let use=ramp(.005,.25,face)*ramp(.018,.007,dz)*ramp(22,63,distFromTop)*ramp(196,155,distFromTop)*ramp(88,52,width)
    if(id===35||id===29||id===1&&y<.304)use=0
    if(id===36)use*=ramp(55,35,width)
    if(id===17&&x*1000<hx-60)use=0
    if(id===34&&width>54)use=0
    if(c[0]<skin[0]*.65&&ref[0]>skin[0]*.8&&distFromTop<84)use*=.12
    c=mix(c,ref,use)
   }
  }
  c=profile(id,c,skin,dx,y*1000,dz0,front)
  if(id===0&&dx>32&&y>.34&&dz0<3)c=mix(c,[143,113,88],ramp(3,-13,dz0)*ramp(.34,.38,y))
  if(id===34&&x<-.065&&z<-.046&&y>.290&&y<.427)c=[30,58,40]
  atlas[3*j]=round(c[0]);atlas[3*j+1]=round(c[1]);atlas[3*j+2]=round(c[2])
 }
 scan(uv2,b.i,R,R,sample)
 // A thin triangle can pass between texel centres entirely. Sample its
 // perimeter before the gutter fill so it cannot pick up an unrelated island.
 for(let i=0;i<b.i.length;i+=3)for(let e=0;e<3;e++){
  const a=b.i[i+e],q=b.i[i+(e+1)%3],d=b.i[i+(e+2)%3]
  const ax=uv2[a*2],ay=uv2[a*2+1],vx=uv2[q*2]-ax,vy=uv2[q*2+1]-ay
  const n=max(1,Math.ceil(2*max(abs(vx),abs(vy))))
  for(let k=0;k<n;k++){
   const s=k/n,x=(ax+vx*s)|0,y=(ay+vy*s)|0,j=y*R+x
   if(x>=R||y>=R)continue
   if(!valid[j])sample(j,a,q,d,1-s,s,0)
   if(id===0||id===19){
    const px=pos[3*a]*(1-s)+pos[3*q]*s,py=pos[3*a+1]*(1-s)+pos[3*q+1]*s
    if((id===0&&px<-.11&&py>.009&&py<.079)||(id===19&&px<-.161&&py>-.052&&py<.112)){
     const pz=pos[3*a+2]*(1-s)+pos[3*q+2]*s
     if(abs(pz)<.035&&atlas[3*j]<135)sample(j,a,q,d,1-s,s,0)
    }
   }
  }
 }
 // Extrude the nearest painted texel across empty UV gutters. Anisotropic
 // sampling and smaller mip levels otherwise mix in unrelated body parts.
 let todo=new Int32Array(R*R),lo=0,hi=0
 for(let j=0;j<valid.length;j++)if(valid[j]&&(!valid[j-1]||!valid[j+1]||!valid[j+R]||!valid[j-R]))todo[hi++]=j
 const offsets=[-1,1,-R,R]
 while(lo<hi){
  const j=todo[lo++]
  for(let delta of offsets){
   const k=j+delta
   if(k<0||k>=valid.length||valid[k]||delta===1&&k%R===0||delta===-1&&j%R===0)continue
   valid[k]=1;todo[hi++]=k
   atlas[k*3]=atlas[j*3];atlas[k*3+1]=atlas[j*3+1];atlas[k*3+2]=atlas[j*3+2]
  }
 }
 return atlas
}
async function bake(id,R=1024){
 const m=await body(id),img=await drawing(id)
 const atlas=makeAtlas(m,img,R)
 const bodyBytes=id===13?require("./arm.cjs").separateArm(m,atlas,R):null
 const webp=await sharp(atlas,{raw:{width:R,height:R,channels:3}}).webp({quality:94,smartSubsample:true,effort:4}).toBuffer()
 const {head,data}=m
 if(!bodyBytes&&head.parts.t[0]+head.parts.t[1]+4+data.readUInt32LE(0)!==data.length)throw Error('Expected texture as last section')
 const offset=4+data.readUInt32LE(0)
 head.parts.t[1]=webp.length
 const header=Buffer.from(JSON.stringify(head)),size=Buffer.alloc(4)
 const space=Buffer.alloc((-header.length)&3,32)
 size.writeUInt32LE(header.length+space.length)
 const output=Buffer.concat([size,header,space,bodyBytes||data.subarray(offset,offset+head.parts.t[0]),webp])
 fs.writeFileSync(dir+'people/'+id+'.bin',output)
}
if(require.main===module)(async()=>{
 const list=process.argv.slice(2).map(Number)
 for(const id of list.length?list:ids){
  if(!ids.includes(id))throw Error('Invalid portrait number')
  await bake(id)
 }
})()
