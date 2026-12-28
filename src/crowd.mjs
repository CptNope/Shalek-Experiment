// The team standing in one of the detailed places. Everyone there shares one mesh, one
// picture and one skeleton, so the whole group is a single draw. Each person still
// breathes, shifts weight and greets by themselves, with the movement of the portraits.
import * as T from 'three'
import {motion} from './portrait-body.mjs'
import {openSmall,pictureType} from './pack.mjs'

const V=(x,y,z)=>new T.Vector3(x,y,z),types={p:Uint16Array,n:Int8Array,u:Uint16Array,b:Uint8Array,w:Uint8Array,i:Uint16Array,t:Uint8Array}
export function openCrowd(buffer){
 const small=openSmall(buffer)
 if(small)return {head:small.head,parts:Object.fromEntries(Object.entries(small.head.parts).map(([k,i])=>[k,small.lists[i]]))}
 const size=new DataView(buffer).getUint32(0,true),head=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size)))
 return {head,parts:Object.fromEntries(Object.entries(head.parts).map(([k,[at,n]])=>[k,new types[k](buffer,4+size+at,n)]))}
}
// One person out of a team file, ready for the portrait stage. It stands in, already moving,
// until the full portrait arrives. `each` is how many joints each point follows.
function likeness({head,parts},map,id,paint,view){
 const at=head.people.findIndex(p=>p.id===id);if(at<0)return
 const a=head.people[at],n=a.count,each=parts.w.length/(parts.p.length/3);let from=0;for(let i=0;i<at;i++)from+=head.people[i].count
 const p=new Float32Array(n*3),b=new Uint8Array(n*4),w=new Uint8Array(n*4),index=[]
 for(let i=0;i<n;i++){for(let c=0;c<3;c++)p[i*3+c]=a.lo[c]+parts.p[(from+i)*3+c]/65535*a.span;for(let c=0;c<each;c++){b[i*4+c]=parts.b[(from+i)*each+c];w[i*4+c]=parts.w[(from+i)*each+c]}}
 for(const i of parts.i)if(i>=from&&i<from+n)index.push(i-from)
 const geo=new T.BufferGeometry(),list=[],own={},rest={};geo.setIndex(index)
 geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('normal',new T.BufferAttribute(parts.n.slice(from*3,(from+n)*3),3,true));geo.setAttribute('uv',new T.BufferAttribute(parts.u.slice(from*2,(from+n)*2),2,true))
 geo.setAttribute('skinIndex',new T.BufferAttribute(b,4));geo.setAttribute('skinWeight',new T.BufferAttribute(w,4,true))
 for(const [name,parent,x,y,z,tx,ty,tz] of a.bones){
  const o=new T.Bone(),up=a.bones[parent];o.position.set(x-(up?.[2]||0),y-(up?.[3]||0),z-(up?.[4]||0));if(up)list[parent].add(o)
  list.push(o);own[name]=o;rest[name]={at:V(x,y,z),to:V(tx-x,ty-y,tz-z)}
 }
 const mesh=new T.SkinnedMesh(geo,paint({map}));mesh.add(list[0]);mesh.updateMatrixWorld(true);mesh.bind(new T.Skeleton(list));mesh.frustumCulled=false;mesh.castShadow=mesh.receiveShadow=true
 return {mesh,view:view??a.view??.5,face:[rest.head.at.x+rest.head.to.x,rest.head.at.z+rest.head.to.z],move:motion(own,rest,a.hello),dispose(){geo.dispose();mesh.material.dispose();mesh.skeleton.dispose()}}
}
// `size`, `unit` and `el` describe the drawing the place was read from.
export async function makeCrowd(buffer,{size:[wide,deep],unit,el}){
 const file=openCrowd(buffer),{head,parts}=file,n=parts.p.length/3,p=new Float32Array(n*3),joints=new Uint16Array(n*4),bones=[],inverses=[],people=[]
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
 const map=new T.Texture(await createImageBitmap(new Blob([parts.t],{type:pictureType(parts.t)}),{imageOrientation:'flipY'}));map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;map.needsUpdate=true
 const cloth=new T.MeshLambertMaterial({map}),mesh=new T.SkinnedMesh(geo,cloth),skeleton=new T.Skeleton(bones,inverses);mesh.bind(skeleton,new T.Matrix4());mesh.frustumCulled=false
 // A soft shadow under each pair of feet.
 const round=new T.CircleGeometry(1,20);round.rotateX(-Math.PI/2)
 const dark=new T.MeshBasicMaterial({color:0x4a2323,transparent:true,opacity:.26,depthWrite:false}),under=new T.InstancedMesh(round,dark,people.length),to=new T.Object3D();under.frustumCulled=false;under.renderOrder=1
 const shade=(a,i)=>{to.position.set(a.root.position.x+tall*.05,a.floor+.008+i*.0001,a.root.position.z+tall*.02);to.scale.set(tall*.17,1,tall*.115);to.updateMatrix();under.setMatrixAt(i,to.matrix)}
 people.forEach(shade);all.add(under,mesh);all.updateMatrixWorld(true)
 const next=V(),point=V(),down=V(0,1,0)
 let turn=0
 return {
  group:all,people,likeness:(id,paint,view)=>likeness(file,map,id,paint,view),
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

// The same people on the islands, lighter still. `all` lists everyone standing on the map; those
// drawn in two places share one shape. The whole team is again one mesh and one skeleton.
export async function makeTownsfolk(buffer,all,paint,tall){
 const file=openCrowd(buffer),{head,parts}=file,kinds={},folk=new Map,bones=[],inverses=[]
 let from=0,start=0,points=0,corners=0
 for(const k of head.people){
  let end=start;while(end<parts.i.length&&parts.i[end]<from+k.count)end++
  kinds[k.id]={...k,from,index:parts.i.subarray(start,end)};from+=k.count;start=end
 }
 for(const a of all){points+=kinds[a.id].count;corners+=kinds[a.id].index.length}
 const p=new Float32Array(points*3),n=new Int8Array(points*3),u=new Uint16Array(points*2),b=new Uint16Array(points*4),w=new Uint8Array(points*4),index=new (points>65535?Uint32Array:Uint16Array)(corners)
 let at=0,to=0
 for(const a of all){
  const k=kinds[a.id],first=bones.length,own={},rest={},list=[],root=new T.Group()
  n.set(parts.n.subarray(k.from*3,(k.from+k.count)*3),at*3);u.set(parts.u.subarray(k.from*2,(k.from+k.count)*2),at*2)
  for(let i=0;i<k.count;i++){
   for(let c=0;c<3;c++)p[(at+i)*3+c]=k.lo[c]+parts.p[(k.from+i)*3+c]/65535*k.span
   for(let c=0;c<2;c++){b[(at+i)*4+c]=first+parts.b[(k.from+i)*2+c];w[(at+i)*4+c]=parts.w[(k.from+i)*2+c]}
  }
  for(const i of k.index)index[to++]=i-k.from+at
  at+=k.count
  for(const [name,parent,x,y,z,tx,ty,tz] of k.bones){
   const o=new T.Bone(),up=k.bones[parent];o.position.set(x-(up?.[2]||0),y-(up?.[3]||0),z-(up?.[4]||0));(up?list[parent]:root).add(o)
   list.push(o);own[name]=o;rest[name]={at:V(x,y,z),to:V(tx-x,ty-y,tz-z)};inverses.push(new T.Matrix4().makeTranslation(-x,-y,-z))
  }
  bones.push(...list)
  const l=rest.upperL.at,r=rest.upperR.at
  const up=k.bones.map(q=>q[1]>=0&&q[1]<list.length?q[1]:-1),rests=k.bones.flatMap(q=>[q[2],q[3],q[4]])
  folk.set(a,{root,list,up,rests,turn:new Float64Array(list.length*4),spot:new Float64Array(list.length*3),first,own,move:motion(own,rest,k.hello),run:k.hello==='run',ride:k.hello==='ride',lean:Math.atan2(r.z-l.z,l.x-r.x),view:k.view,high:a.height*(tall[a.id]||1.845)})
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('normal',new T.BufferAttribute(n,3,true));geo.setAttribute('uv',new T.BufferAttribute(u,2,true))
 geo.setAttribute('skinIndex',new T.BufferAttribute(b,4));geo.setAttribute('skinWeight',new T.BufferAttribute(w,4,true));geo.setIndex(new T.BufferAttribute(index,1))
 const map=new T.Texture(await createImageBitmap(new Blob([parts.t],{type:pictureType(parts.t)}),{imageOrientation:'flipY'}));map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;map.needsUpdate=true
 const cloth=paint({map});cloth.emissive.multiplyScalar(.3)
 const mesh=new T.SkinnedMesh(geo,cloth),skeleton=new T.Skeleton(bones,inverses);mesh.bind(skeleton,new T.Matrix4());mesh.frustumCulled=false;mesh.castShadow=mesh.receiveShadow=true
 skeleton.computeBoneTexture()
 skeleton.update=()=>{} // only the people who moved are worked out, in pose()
 return {
  mesh,joints:skeleton.boneMatrices,triangles:corners/3,viewOf:id=>kinds[id].view,likeness:(id,paint)=>likeness(file,map,id,paint),
  // `a.root` already stands where the person is on the map.
  pose(a,t){
   const f=folk.get(a),{root,own}=f,beat=a.id*7.3+a.slot*2.9
   root.position.copy(a.root.position);root.position.y+=f.high/2;root.scale.setScalar(f.high)
   if(f.ride)root.rotation.copy(a.root.rotation),root.rotation.y+=a.id===36?-.8:-.35
   else root.rotation.set(0,f.run?a.root.rotation.y-f.lean:a.facing,0)
   // A greeting on request, and one now and then.
   const now=t-a.helloAt,idle=((t+beat)%31+31)%31-24
   f.move(t+beat,now>=0&&now<3.6?now:idle)
   own.head.rotateX(f.run||f.ride?-.12:-.25)
   if(a.talk&&!f.run&&!f.ride){ // neighbours take turns to look at each other
    const turn=((t+a.talk.beat)%11+11)%11,ease=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)},look=ease(turn/.7)*ease((6.2-turn)/.7)
    own.head.rotateY(a.talk.yaw*.7*look);own.chest.rotateY(a.talk.yaw*.16*look)
   }
   // Joints only turn and the whole figure has one size, so carrying turns down the chain
   // replaces the full matrix product three.js would do for each of them.
   const m=skeleton.boneMatrices,{turn,spot,rests,up}=f,s=f.high,q0=root.quaternion,p0=root.position
   f.list.forEach((o,i)=>{
    const j=up[i],q=o.quaternion,p=o.position
    const ax=j<0?q0.x:turn[j*4],ay=j<0?q0.y:turn[j*4+1],az=j<0?q0.z:turn[j*4+2],aw=j<0?q0.w:turn[j*4+3]
    // where the joint stands
    const px=p.x*s,py=p.y*s,pz=p.z*s,ux=2*(ay*pz-az*py),uy=2*(az*px-ax*pz),uz=2*(ax*py-ay*px)
    const x=(j<0?p0.x:spot[j*3])+px+aw*ux+ay*uz-az*uy,y=(j<0?p0.y:spot[j*3+1])+py+aw*uy+az*ux-ax*uz,z=(j<0?p0.z:spot[j*3+2])+pz+aw*uz+ax*uy-ay*ux
    spot[i*3]=x;spot[i*3+1]=y;spot[i*3+2]=z
    // which way it faces
    const bx=ax*q.w+aw*q.x+ay*q.z-az*q.y,by=ay*q.w+aw*q.y+az*q.x-ax*q.z,bz=az*q.w+aw*q.z+ax*q.y-ay*q.x,bw=aw*q.w-ax*q.x-ay*q.y-az*q.z
    turn[i*4]=bx;turn[i*4+1]=by;turn[i*4+2]=bz;turn[i*4+3]=bw
    const k=(f.first+i)*16,rx=rests[i*3],ry=rests[i*3+1],rz=rests[i*3+2]
    const m0=(1-2*(by*by+bz*bz))*s,m1=2*(bx*by+bw*bz)*s,m2=2*(bx*bz-bw*by)*s,m4=2*(bx*by-bw*bz)*s,m5=(1-2*(bx*bx+bz*bz))*s,m6=2*(by*bz+bw*bx)*s,m8=2*(bx*bz+bw*by)*s,m9=2*(by*bz-bw*bx)*s,m10=(1-2*(bx*bx+by*by))*s
    m[k]=m0;m[k+1]=m1;m[k+2]=m2;m[k+3]=0;m[k+4]=m4;m[k+5]=m5;m[k+6]=m6;m[k+7]=0;m[k+8]=m8;m[k+9]=m9;m[k+10]=m10;m[k+11]=0
    m[k+12]=x-m0*rx-m4*ry-m8*rz;m[k+13]=y-m1*rx-m5*ry-m9*rz;m[k+14]=z-m2*rx-m6*ry-m10*rz;m[k+15]=1
   })
   skeleton.boneTexture.needsUpdate=true
  }
 }
}
