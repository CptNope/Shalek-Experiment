// The team standing in one of the detailed places. Everyone there shares one mesh, one
// picture and one skeleton, so the whole group is a single draw. Each person still
// breathes, shifts weight and greets by themselves, with the movement of the portraits.
import * as T from 'three'
import {motion} from './portrait-body.mjs'

const V=(x,y,z)=>new T.Vector3(x,y,z),types={p:Uint16Array,n:Int8Array,u:Uint16Array,b:Uint8Array,w:Uint8Array,i:Uint16Array,t:Uint8Array}
export function openCrowd(buffer){
 const size=new DataView(buffer).getUint32(0,true),head=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size)))
 return {head,parts:Object.fromEntries(Object.entries(head.parts).map(([k,[at,n]])=>[k,new types[k](buffer,4+size+at,n)]))}
}
// `size`, `unit` and `el` describe the drawing the place was read from.
export async function makeCrowd(buffer,{size:[wide,deep],unit,el}){
 const {head,parts}=openCrowd(buffer),n=parts.p.length/3,p=new Float32Array(n*3),joints=new Uint16Array(n*4),bones=[],inverses=[],people=[]
 const tall=head.high/Math.cos(el)*unit,spot=(u,v,e=0)=>V((u-wide/2)*unit,e/Math.cos(el)*unit,(v+e-deep/2)*unit/Math.sin(el))
 const all=new T.Group()
 let from=0
 for(const a of head.people){
  for(let i=from;i<from+a.count;i++){
   for(let k=0;k<3;k++)p[i*3+k]=a.lo[k]+parts.p[i*3+k]/65535*a.span
   for(let k=0;k<4;k++)joints[i*4+k]=bones.length+parts.b[i*4+k]
  }
  from+=a.count
  const root=new T.Group(),own={},rest={},list=[]
  for(const [name,parent,x,y,z,tx,ty,tz] of a.bones){
   const o=new T.Bone(),up=a.bones[parent];o.position.set(x-(up?.[2]||0),y-(up?.[3]||0),z-(up?.[4]||0));(up?list[parent]:root).add(o)
   list.push(o);own[name]=o;rest[name]={at:V(x,y,z),to:V(tx-x,ty-y,tz-z)};inverses.push(new T.Matrix4().makeTranslation(-x,-y,-z))
  }
  bones.push(...list)
  root.scale.setScalar(tall);root.rotation.y=a.turn;root.position.copy(spot(...a.at,a.floor)).setY(a.floor/Math.cos(el)*unit+tall*.5);all.add(root)
  const person={id:a.id,root,move:motion(own,rest,a.hello),head:own.head,chest:own.chest,helloAt:-99,beat:people.length*2.7,floor:root.position.y-tall*.5}
  if(a.run){ // the runner keeps running, once round and round again
   const lap=new T.CatmullRomCurve3(a.run.map(q=>spot(...q)),true,'centripetal');lap.arcLengthDivisions=300
   const [l,r]=['upperL','upperR'].map(k=>rest[k].at);person.lap={curve:lap,long:lap.getLength(),lean:Math.atan2(r.z-l.z,l.x-r.x),d:0}
  }
  people.push(person)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('normal',new T.BufferAttribute(parts.n,3,true));geo.setAttribute('uv',new T.BufferAttribute(parts.u,2,true))
 geo.setAttribute('skinIndex',new T.BufferAttribute(joints,4));geo.setAttribute('skinWeight',new T.BufferAttribute(parts.w,4,true));geo.setIndex(new T.BufferAttribute(parts.i,1))
 const map=new T.Texture(await createImageBitmap(new Blob([parts.t],{type:'image/webp'}),{imageOrientation:'flipY'}));map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;map.needsUpdate=true
 const cloth=new T.MeshLambertMaterial({map}),mesh=new T.SkinnedMesh(geo,cloth),skeleton=new T.Skeleton(bones,inverses);mesh.bind(skeleton,new T.Matrix4());mesh.frustumCulled=false
 // A soft shadow under each pair of feet.
 const round=new T.CircleGeometry(1,20);round.rotateX(-Math.PI/2)
 const dark=new T.MeshBasicMaterial({color:0x4a2323,transparent:true,opacity:.26,depthWrite:false}),under=new T.InstancedMesh(round,dark,people.length),to=new T.Object3D();under.frustumCulled=false;under.renderOrder=1
 const shade=(a,i)=>{to.position.set(a.root.position.x+tall*.05,a.floor+.008+i*.0001,a.root.position.z+tall*.02);to.scale.set(tall*.17,1,tall*.115);to.updateMatrix();under.setMatrixAt(i,to.matrix)}
 people.forEach(shade);all.add(under,mesh);all.updateMatrixWorld(true)
 const next=V(),point=V(),down=V(0,1,0)
 let turn=0
 return {
  group:all,people,
  greet(t){people.forEach((a,i)=>a.helloAt=t+.9+i*.16)},
  hello(a,t){if(t-a.helloAt>3.6)a.helloAt=t},
  // `share` 2 moves every other person each frame, for slower machines.
  step(dt,t,share=1){
   turn++
   people.forEach((a,i)=>{
    if(a.lap){
     const l=a.lap;l.d=(l.d+dt*tall*1.55)%l.long;l.curve.getPointAt(l.d/l.long,point);l.curve.getTangentAt(l.d/l.long,next)
     a.root.position.x=point.x;a.root.position.z=point.z;a.root.rotation.y=Math.atan2(next.x,next.z)-l.lean;shade(a,i);under.instanceMatrix.needsUpdate=true
    }else if(share>1&&(i+turn)%share)return
    a.move(t+a.beat,t-a.helloAt)
    // The place is seen from above, so everyone looks up a little to meet the viewer's eye.
    a.head.rotateX(a.lap?-.12:-.27);if(!a.lap)a.chest.rotateX(-.05)
   })
  },
  // Who is under the pointer? x and y run from -1 to 1 across the screen.
  at(x,y,camera,ratio){
   let best=null,near=1
   const w=tall/(camera.right-camera.left)*2
   for(const a of people){
    point.copy(a.root.position).project(camera)
    const dx=Math.abs(x-point.x)/(w*.27),dy=Math.abs(y-point.y)*ratio/(w*.52),d=Math.max(dx,dy)
    if(d<near){near=d;best=a}
   }
   return best
  },
  dispose(){geo.dispose();map.dispose();cloth.dispose();round.dispose();dark.dispose();under.dispose();skeleton.dispose()}
 }
}
