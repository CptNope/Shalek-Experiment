const fs=require('fs'),sharp=require('sharp'),{unpack}=require('../../../src/portrait-body.mjs')
const {sin,cos,floor,max,min}=Math
const ids=Array.from({length:38},(_,i)=>i)
const path=require('node:path')
const dir=path.resolve(__dirname,'../../../src')+'/'
const input=process.env.PORTRAIT_INPUT
// Use a fresh export, since rebaking over an already compressed atlas is lossy.
if(!input||fs.realpathSync(input)===fs.realpathSync(dir+'people'))throw Error('Set PORTRAIT_INPUT to a separate directory containing the original rig exports')
async function body(id){
 const data=fs.readFileSync(path.join(input,id+'.bin'))
 const {head,parts:b}=unpack(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength))
 const pos=Float32Array.from(b.p,(x,i)=>x*head.span/65535+head.lo[i%3])
 const tex=await sharp(b.t).removeAlpha().raw().toBuffer({resolveWithObject:true})
 const {width:S}=tex.info
 const uv=Float32Array.from(b.u,(x,i)=>S*(i%2?1-x/65535:x/65535))
 return {id,head,pos,b,S,uv,tex:tex.data,data}
}
function scan(xy,idx,w,h,fn){
 for(let i=0;i<idx.length;i+=3){
  const a=idx[i],b=idx[i+1],c=idx[i+2],ax=xy[a*2],ay=xy[a*2+1],bx=xy[b*2],by=xy[b*2+1],cx=xy[c*2],cy=xy[c*2+1]
  const d=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
  if(Math.abs(d)<1e-8)continue
  const x0=max(0,floor(min(ax,bx,cx))),x1=min(w-1,floor(max(ax,bx,cx))),y0=max(0,floor(min(ay,by,cy))),y1=min(h-1,floor(max(ay,by,cy)))
  for(let y=y0;y<=y1;y++)for(let x=x0;x<=x1;x++){
   const u=((by-cy)*(x+.5-cx)+(cx-bx)*(y+.5-cy))/d,v=((cy-ay)*(x+.5-cx)+(ax-cx)*(y+.5-cy))/d,l=1-u-v
   if(u>=-1e-6&&v>=-1e-6&&l>=-1e-6)fn(y*w+x,a,b,c,u,v,l,i)
  }
 }
}
function render(m,az,w,h,size,top=.51,dx=0,el=0){
 const {head,pos,b,uv,S,tex}=m,xy=new Float32Array(uv.length),depth=new Float32Array(xy.length/2)
 const z=new Float32Array(w*h).fill(-2),out=Buffer.alloc(w*h*3,242)
 for(let i=0;i<depth.length;i++){
  const x=pos[3*i],y=pos[3*i+1],p=pos[3*i+2],t=x*sin(az)+p*cos(az)
  xy[2*i]=(x*cos(az)-p*sin(az)-dx)*size+w/2
  xy[2*i+1]=(top-y*cos(el)+t*sin(el))*size
  depth[i]=t*cos(el)+y*sin(el)
 }
 scan(xy,b.i,w,h,(k,a,c,d,u,v,l,i)=>{
  const dis=depth[a]*u+depth[c]*v+depth[d]*l
  if(dis<z[k])return
  z[k]=dis
  let at=(floor(uv[2*a]*u+uv[2*c]*v+uv[2*d]*l)+S*floor(uv[2*a+1]*u+uv[2*c+1]*v+uv[2*d+1]*l))*3
  for(let j=0;j<3;j++){
   out[3*k+j]=tex[at+j]
  }
 })
 return {out,z}
}
module.exports={body,scan,render,dir,ids}
