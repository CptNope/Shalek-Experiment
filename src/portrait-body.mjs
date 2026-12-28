// Portrait figures made from the drawings. Each file holds a small mesh, its
// texture and joint positions; every person shares the movement below.
import * as T from 'three'
import {openSmall,pictureType} from './pack.mjs'

const V=(x,y,z)=>new T.Vector3(x,y,z)
const ease=x=>{x=Math.min(1,Math.max(0,x));return x*x*(3-2*x)}
const types={p:Uint16Array,n:Int8Array,u:Uint16Array,b:Uint8Array,w:Uint8Array,i:Uint16Array,ep:Uint16Array,ec:Uint8Array,ei:Uint16Array,t:Uint8Array}

export function unpack(buffer){
 const small=openSmall(buffer)
 if(small)return {head:small.head,parts:Object.fromEntries(Object.entries(small.head.parts).map(([k,i])=>[k,small.lists[i]]))}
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
 const map=new T.Texture(await createImageBitmap(new Blob([parts.t],{type:pictureType(parts.t)}),{imageOrientation:'flipY'}))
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
 return {mesh,map,view:head.view,face:[rest.head.at.x+rest.head.to.x,rest.head.at.z+rest.head.to.z],move:motion(bones,rest,head.hello),dispose(){mesh.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.dispose()}});mesh.skeleton.dispose();map.dispose()}}
}

// three.js works out a joint's angles again after every turn. Nothing here reads them, so skip that.
export const plain=bone=>{bone.quaternion._onChange(()=>{});return bone}
export function motion(bones,rest,hello_){
 for(const k in bones)plain(bones[k])
 const q=new T.Quaternion(),e=new T.Euler(),front=V(0,0,1),goal=V(),dir={}
 for(const k in rest)dir[k]=rest[k].to.clone().normalize()
 const turn=(k,x,y,z)=>bones[k].quaternion.setFromEuler(e.set(x,y,z))
 const legs=['L','R'].map(s=>({s,long:rest['thigh'+s].at.y-rest['foot'+s].at.y}))
 // Greetings: 'L' or 'R' raises that hand, 'upL' or 'upR' moves one already raised, 'nod' is for busy hands.
 // 'ride' and 'run' also nod: they are for people drawn on a snowboard or mid-stride.
 const raised=hello_.startsWith('up'),nods=!/[LR]$/.test(hello_),arm=nods?'R':hello_.at(-1),side=arm==='L'?1:-1,home=bones.hips.position.clone()
 const viaFront=new T.Quaternion().setFromUnitVectors(dir['fore'+arm],front),up=new T.Quaternion(),lift=new T.Quaternion(),bend=new T.Quaternion()
 // A run starts from the drawn stride: each arm and leg swings to where its partner was drawn, and back.
 const angle=k=>Math.atan2(dir[k].z,-dir[k].y),pairs=['thigh','shin','upper','fore'].map(k=>['L','R'].map(s=>({k:k+s,from:angle(k+s),to:angle(k+(s==='L'?'R':'L'))}))).flat()
 function run(t,still){
  const at=still?0:t*7.2,mix=(1-Math.cos(at))/2,push=Math.sin(at),lean={}
  for(const {k,from,to} of pairs){
   let a=from+(to-from)*mix
   if(k.startsWith('shin')){const s=k.at(-1),forward=lean['thigh'+s].speed;a-=Math.max(0,forward)*1.05}
   lean[k]={a,speed:(to-from)*push/Math.max(.2,Math.abs(to-from))}
   const up=k.startsWith('shin')?'thigh'+k.at(-1):k.startsWith('fore')?'upper'+k.at(-1):0
   turn(k,-(a-from)+(up?lean[up].a-pairs.find(p=>p.k===up).from:0),0,0)
  }
  for(const s of ['L','R'])turn('foot'+s,.25*Math.max(0,lean['shin'+s].speed),0,0)
  bones.still.position.y=ground+.022*(1-Math.cos(at*2))/2
  turn('hips',0,-.10*(1-Math.cos(at))/2,0);turn('chest',0,.16*(1-Math.cos(at))/2,0)
 }
 const ground=bones.still.position.y
 // `hello` is the time since a greeting began, in seconds. `still` holds the drawn stride.
 return function(t,hello=99,still=false){
  const breath=Math.sin(t*1.55),sway=Math.sin(t*.52),drift=Math.sin(t*.31+1.3)
  // Weight moves slowly from foot to foot while both feet stay planted.
  const dx=.0055*sway,dy=-.0012*Math.abs(sway);bones.hips.position.set(home.x+dx,home.y+dy,home.z)
  turn('hips',0,.012*drift,-.010*sway)
  for(const {s,long} of legs){turn('thigh'+s,0,-.012*drift,.010*sway-dx/long);turn('foot'+s,0,0,dx/long)}
  turn('spine',.004*breath,.006*drift,.006*sway);turn('chest',-.011*breath,.008*drift,.008*sway)
  const greet=ease(hello/.75)*(1-ease((hello-2.75)/.85)),wave=nods?0:greet,nod=nods?greet*Math.sin(Math.max(0,hello-.2)*5.2):0
  turn('head',.008*breath+.03*Math.sin(t*.43)-.02*wave+.09*nod,.085*Math.sin(t*.37)+.05*Math.sin(t*.83)-side*.02*wave,-.012*sway+side*.05*wave+(nods?.045*greet:0))
  for(const s of ['L','R']){turn('upper'+s,.006*breath,0,(s==='L'?-1:1)*.007*breath);turn('fore'+s,0,0,0);turn('hand'+s,0,0,0)}
  if(hello_==='run')run(t,still)
  else if(hello_==='ride'&&!still){turn('still',.014*Math.sin(t*.9),.05*Math.sin(t*.45),.045*Math.sin(t*.9+.6));bones.still.position.y=ground+.006+.006*Math.sin(t*1.8)}
  if(wave>0&&raised){
   const beat=Math.sin(hello*8.5)*wave
   turn('fore'+arm,0,0,.13*beat);turn('hand'+arm,0,0,.16*Math.sin(hello*8.5-.5)*wave)
  }else if(wave>0){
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
