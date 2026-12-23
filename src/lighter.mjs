// Lighter outlines for shapes seen from far away. Neighbouring corners snap
// together on a coarse grid; colours and positions are averaged.
import * as T from 'three'
export const triangles=g=>(g.index?g.index.count:g.attributes.position.count)/3
// Many shapes start as a sphere and are then remodelled, so look at the corners.
function plainBall(geo){
 const p=geo.attributes.position
 for(let i=0;i<p.count;i++)if(Math.abs(Math.hypot(p.getX(i),p.getY(i),p.getZ(i))-1)>1e-3)return false
 return true
}
export function lighter(geo,cell=.42){
 const ball=plainBall(geo)
 if(ball&&geo.type==='SphereGeometry'){const {widthSegments:w,heightSegments:h}=geo.parameters;return new T.SphereGeometry(1,Math.max(6,Math.round(w*.6)),Math.max(4,Math.round(h*.6)))}
 if(ball&&geo.type==='IcosahedronGeometry')return new T.SphereGeometry(1,7,5)
 const p=geo.attributes.position,tint=geo.attributes.color,ix=geo.index,seen=new Map(),map=[],sum=[],I=[]
 for(let i=0;i<p.count;i++){
  const key=Math.round(p.getX(i)/cell)+','+Math.round(p.getY(i)/cell)+','+Math.round(p.getZ(i)/cell)
  if(!seen.has(key)){seen.set(key,sum.length);sum.push([0,0,0,0,0,0,0])}
  const j=map[i]=seen.get(key),q=sum[j]
  q[0]+=p.getX(i);q[1]+=p.getY(i);q[2]+=p.getZ(i);q[3]++
  if(tint){q[4]+=tint.getX(i);q[5]+=tint.getY(i);q[6]+=tint.getZ(i)}
 }
 const count=ix?ix.count:p.count
 for(let i=0;i<count;i+=3){
  const a=map[ix?ix.getX(i):i],b=map[ix?ix.getX(i+1):i+1],c=map[ix?ix.getX(i+2):i+2]
  if(a!==b&&b!==c&&a!==c)I.push(a,b,c)
 }
 const out=new T.BufferGeometry()
 out.setAttribute('position',new T.Float32BufferAttribute(sum.flatMap(q=>[q[0]/q[3],q[1]/q[3],q[2]/q[3]]),3))
 if(tint)out.setAttribute('color',new T.Float32BufferAttribute(sum.flatMap(q=>[q[4]/q[3],q[5]/q[3],q[6]/q[3]]),3))
 out.setIndex(I);out.computeVertexNormals();return out
}
