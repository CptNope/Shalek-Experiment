// Portrait figures made from the drawings. Each file holds a small mesh, its
// texture and joint positions; every person shares the movement below.
import * as T from 'three'

const V=(x,y,z)=>new T.Vector3(x,y,z)
const ease=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)}
const types={p:Uint16Array,n:Int8Array,u:Uint16Array,b:Uint8Array,w:Uint8Array,i:Uint16Array,ep:Uint16Array,ec:Uint8Array,ei:Uint16Array,t:Uint8Array}

export function unpack(buffer){
 const size=new DataView(buffer).getUint32(0,true),head=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size))),parts={}
 for(const [k,[at,n]] of Object.entries(head.parts))parts[k]=new types[k](buffer,4+size+at,n)
 return {head,parts}
}
export async function figure(buffer,paint){
 const {head,parts}=unpack(buffer),place=q=>{const v=new Float32Array(q.length);for(let i=0;i<v.length;i++)v[i]=head.lo[i%3]+q[i]/65535*head.span;return v}
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(place(parts.p),3))
 geo.setAttribute('normal',new T.BufferAttribute(parts.n,3,true));geo.setAttribute('uv',new T.BufferAttribute(parts.u,2,true))
 geo.setAttribute('skinIndex',new T.BufferAttribute(parts.b,4));geo.setAttribute('skinWeight',new T.BufferAttribute(parts.w,4,true))
 geo.setIndex(new T.BufferAttribute(parts.i,1))
 const map=new T.Texture(await createImageBitmap(new Blob([parts.t],{type:'image/webp'}),{imageOrientation:'flipY'}))
 map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;map.needsUpdate=true
 // Bones keep the world's axes at rest, so one set of movements suits every stance.
 const bones={},list=[],rest={}
 for(const [name,parent,x,y,z,a,b,c] of head.bones){
  const o=new T.Bone(),up=head.bones[parent];o.name=name;o.position.set(x-(up?.[2]||0),y-(up?.[3]||0),z-(up?.[4]||0))
  if(up)list[parent].add(o);list.push(o);bones[name]=o;rest[name]={at:V(x,y,z),to:V(a-x,b-y,c-z)}
 }
 const mesh=new T.SkinnedMesh(geo,paint({map}));mesh.add(list[0]);mesh.updateMatrixWorld(true);mesh.bind(new T.Skeleton(list));mesh.frustumCulled=false;mesh.castShadow=mesh.receiveShadow=true
 if(parts.ep){
  const g=new T.BufferGeometry(),c=new Float32Array(parts.ec.length),k=new T.Color()
  for(let i=0;i<c.length;i+=3)k.setRGB(parts.ec[i]/255,parts.ec[i+1]/255,parts.ec[i+2]/255,T.SRGBColorSpace).toArray(c,i)
  g.setAttribute('position',new T.BufferAttribute(place(parts.ep),3));g.setAttribute('color',new T.BufferAttribute(c,3));g.setIndex(new T.BufferAttribute(parts.ei,1));g.computeVertexNormals()
  const extra=new T.Mesh(g,paint({vertexColors:true})),bone=list[head.extraBone];g.translate(...rest[bone.name].at.toArray().map(v=>-v));extra.castShadow=true;extra.frustumCulled=false;bone.add(extra)
 }
 return {mesh,face:rest.head.to.x+rest.head.at.x,move:motion(bones,rest,head.wave),dispose(){geo.dispose();map.dispose();mesh.material.dispose()}}
}

function motion(bones,rest,free){
 const q=new T.Quaternion(),e=new T.Euler(),front=V(0,0,1),goal=V(),dir={}
 for(const k in rest)dir[k]=rest[k].to.clone().normalize()
 const turn=(k,x,y,z)=>bones[k].quaternion.setFromEuler(e.set(x,y,z))
 const legs=['L','R'].map(s=>({s,long:rest['thigh'+s].at.y-rest['foot'+s].at.y}))
 // `free` names the arm that can wave; it is empty when both hands are busy.
 const arm=free||'R',side=arm==='L'?1:-1,home=bones.hips.position.clone()
 const viaFront=new T.Quaternion().setFromUnitVectors(dir['fore'+arm],front),up=new T.Quaternion(),lift=new T.Quaternion(),bend=new T.Quaternion()
 // `hello` is the time since a greeting began, in seconds.
 return function(t,hello=99){
  const breath=Math.sin(t*1.55),sway=Math.sin(t*.52),drift=Math.sin(t*.31+1.3)
  // Weight moves slowly from foot to foot while both feet stay planted.
  const dx=.0055*sway,dy=-.0012*Math.abs(sway);bones.hips.position.set(home.x+dx,home.y+dy,home.z)
  turn('hips',0,.012*drift,-.010*sway)
  for(const {s,long} of legs){turn('thigh'+s,0,-.012*drift,.010*sway-dx/long);turn('foot'+s,0,0,dx/long)}
  turn('spine',.004*breath,.006*drift,.006*sway);turn('chest',-.011*breath,.008*drift,.008*sway)
  const wave=!free?0:ease(hello/.75)*(1-ease((hello-2.75)/.85))
  turn('head',.008*breath+.03*Math.sin(t*.43)-.02*wave,.085*Math.sin(t*.37)+.05*Math.sin(t*.83)-side*.02*wave,-.012*sway+side*.05*wave)
  for(const s of ['L','R']){turn('upper'+s,.006*breath,0,(s==='L'?-1:1)*.007*breath);turn('fore'+s,0,0,0);turn('hand'+s,0,0,0)}
  if(wave>0){
   const beat=Math.sin((hello-.5)*9.5)*ease((hello-.55)/.4)*wave
   goal.set(side*.62,-.62,.42).normalize();lift.setFromUnitVectors(dir['upper'+arm],goal)
   bones['upper'+arm].quaternion.slerp(lift,wave)
   // Swing the forearm up past the front, the way an elbow bends, so the palm ends facing out.
   goal.set(side*(.2+.2*beat),.95,.2).normalize();up.setFromUnitVectors(front,goal)
   const a=Math.min(1,wave*2),b=Math.max(0,wave*2-1);bend.identity().slerp(viaFront,a);up.slerp(q.identity(),1-b);bend.premultiply(up)
   bones['fore'+arm].quaternion.copy(q.copy(bones['upper'+arm].quaternion).invert().multiply(bend).slerp(bones['fore'+arm].quaternion,0))
   if(wave<.001)bones['fore'+arm].quaternion.identity()
   turn('hand'+arm,0,side*1.05*wave,-side*.1*wave-.2*beat)
  }
 }
}
