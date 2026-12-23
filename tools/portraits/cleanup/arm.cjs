const {scan}=require('./modelview.cjs')
// The outside of portrait 13's forearm folds back across the shirt in UV
// space. Give the affected triangles a swatch in unused atlas space. Split
// vertices at the UV seam as needed, retaining every original skin weight.
function separateArm(m,atlas,R){
 const {b,head,pos,uv}=m
 const used=new Uint8Array(R*R)
 scan(uv,b.i,R,R,j=>used[j]=1)
 let spot
 for(let y=16;y<R-16&&!spot;y+=2)for(let x=16;x<R-16;x+=2){
  let clear=true
  for(let v=-8;v<8&&clear;v++)for(let u=-8;u<8;u++){
   if(used[(y+v)*R+x+u]){clear=false;break}
  }
  if(clear){spot=[x,y];break}
 }
 if(!spot)throw Error('Missing space for forearm colour')
 const [x,y]=spot
 for(let v=-5;v<5;v++)for(let u=-5;u<5;u++)atlas.set([226,166,133],3*((y+v)*R+x+u))
 const count=pos.length/3,split=new Map()
 for(let j=0;j<b.i.length;j+=3){
  const center=axis=>1000*(pos[b.i[j]*3+axis]+pos[b.i[j+1]*3+axis]+pos[b.i[j+2]*3+axis])/3
  if(center(0)<91||center(1)<21||center(1)>165||center(2)<-18)continue
  for(let k=j;k<j+3;k++){
   const i=b.i[k]
   if(!split.has(i))split.set(i,count+split.size)
   b.i[k]=split.get(i)
  }
 }
 if(count+split.size>=65536)throw Error('Too many vertices')
 for(const [key,n] of Object.entries({p:3,n:3,u:2,b:4,w:4})){
  const src=b[key],dest=new src.constructor(n*(count+split.size))
  dest.set(src)
  for(const [i,to] of split){
   dest.set(src.subarray(i*n,(i+1)*n),to*n)
   if(key==='u'){
    dest[to*2]=Math.round(65535*(x+pos[3*i+2]*9)/R)
    dest[to*2+1]=Math.round(65535*(1-(y-pos[3*i+1]*6)/R))
   }
  }
  b[key]=dest
 }
 const chunks=[]
 let offset=0
 for(const key of Object.keys(head.parts)){
  if(key==='t')break
  const part=b[key],bytes=Buffer.from(part.buffer,part.byteOffset,part.byteLength)
  const pad=Buffer.alloc((-bytes.length)&3)
  head.parts[key]=[offset,part.length]
  chunks.push(bytes,pad)
  offset+=bytes.length+pad.length
 }
 head.parts.t[0]=offset
 return Buffer.concat(chunks)
}
module.exports={separateArm}
