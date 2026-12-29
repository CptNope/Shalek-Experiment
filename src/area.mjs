// A place drawn in detail on the lab's website, rebuilt as a small 3D scene.
// Each one is a separate file, fetched the first time a visitor opens that place.
// The ground is the drawing itself laid flat; buildings, trees and cells stand on it.
import * as T from 'three'
import {makeCrowd} from './crowd.mjs'
import {openSmall,pictureType} from './pack.mjs'

const V=(x,y,z)=>new T.Vector3(x,y,z),{sin,cos,PI,max,min,abs}=Math
const kinds={p:Uint16Array,n:Int8Array,u:Uint16Array,i:Uint16Array,c:Uint8Array}
export function open(buffer){
 const small=openSmall(buffer)
 if(small)return {head:small.head,models:small.head.models.map(m=>Object.fromEntries(Object.keys(kinds).filter(k=>k in m).map(k=>[k,small.lists[m[k]]]))),pictures:small.head.pictures.map(i=>small.lists[i])}
 const size=new DataView(buffer).getUint32(0,true),head=JSON.parse(new TextDecoder().decode(new Uint8Array(buffer,4,size)))
 const piece=([at,n],kind)=>new kind(buffer,4+size+at,n)
 return {head,models:head.models.map(m=>Object.fromEntries(Object.entries(kinds).filter(([k])=>m[k]).map(([k,kind])=>[k,piece(m[k],kind)]))),pictures:head.pictures.map(p=>piece(p,Uint8Array))}
}
// Positions on the drawing become positions on the ground.
export const grounded=({size:[w,h],unit,el})=>(u,v)=>[(u-w/2)*unit,(v-h/2)*unit/sin(el)]
// A path with even speed, whatever the spacing of its points.
export function route(points,back){
 const curve=new T.CatmullRomCurve3(points.map(([x,z])=>V(x,0,z)),false,'centripetal'),long=curve.getLength()
 curve.arcLengthDivisions=400
 const at=d=>back?long*(1-cos(d*PI/long))/2:((d%long)+long)%long
 return {long,place:(d,to)=>curve.getPointAt(min(1,max(0,at(d)/long)),to),along:at}
}
async function picture(bytes){
 const map=new T.Texture(await createImageBitmap(new Blob([bytes],{type:pictureType(bytes)}),{imageOrientation:'flipY'}))
 map.flipY=false;map.colorSpace=T.SRGBColorSpace;map.anisotropy=4;map.needsUpdate=true
 return map
}
export async function makeArea(buffer,cover=.45){
 const lit=[],{head,models,pictures}=open(buffer),maps=await Promise.all(pictures.map(picture)),at=grounded(head)
 const plain=[],dusk=new T.Color,deepSea=new T.Color('#08285a'),world=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.1,80),moving=[],own=[...maps],clock={value:0}
 const keep=x=>{own.push(x);return x}
 world.background=new T.Color(head.sea||'#8fc4dd');const sea=world.background.clone()
 const wide=head.size[0]*head.unit,deep=head.size[1]*head.unit/sin(head.el)
 const sky=new T.HemisphereLight(0xffffff,0xe9e2ee,2.86),lamp=new T.DirectionalLight(0xfff3dd,.75)
 lamp.position.set(-6,9,5);world.add(sky,lamp)
 const flat=o=>{const m=keep(new T.MeshBasicMaterial(o));m.userData.own=m.color.clone();plain.push(m);return m},ground=flat({map:maps[0]})
 if(head.water)ground.onBeforeCompile=s=>{ // the drawn water sways a little; everything on it is separate
  s.uniforms.clock=clock;s.fragmentShader='uniform float clock;\n'+s.fragmentShader.replace('#include <map_fragment>','vec2 sway=vMapUv+.0011*vec2(sin(vMapUv.y*95.+clock*1.1)+.6*sin(vMapUv.x*60.-clock*.8),sin(vMapUv.x*80.+clock*.9));'+(head.water>1?'vec4 still=texture2D(map,vMapUv);diffuseColor*=mix(still,texture2D(map,sway),smoothstep(.06,.16,still.b-still.r));':'diffuseColor*=texture2D(map,sway);'))
 }
 const land=new T.Mesh(keep(new T.PlaneGeometry(wide,deep)),ground);land.rotation.x=-PI/2;world.add(land)
 // Past the edges of the drawing the scene carries on, mirrored and soon out of focus, so nothing looks sliced off.
 // It starts as the bare ground; `surround` swaps in a snapshot of the finished scene.
 const around=flat({map:maps[0]}),far=9,near={value:0},turned={value:0},above={value:maps[0]};around.customProgramCacheKey=()=>'around'
 // Alpha 0 tells the outline pass to draw no ink here.
 around.onBeforeCompile=s=>{Object.assign(s.uniforms,{near,turned,above});s.fragmentShader='uniform float near,turned;uniform sampler2D above;\n'+s.fragmentShader.replace('#include <map_fragment>',`
  const vec2 low=vec2(.006),high=vec2(.994,.966); // it begins just inside the edge, where models were cut to the drawing
  vec2 part=(vMapUv-low)/(high-low),off=max(abs(part-.5)-.5,0.);float gone=length(off*vec2(1.,.75));
  if(gone==0.)discard;
  gl_FragDepth=gl_FragCoord.z-near*smoothstep(0.,.004,gone);
  vec2 back=mix(low,high,1.-abs(mod(part,2.)-1.)),wide=vec2(.6,1.);float blur=min(4.2,gone*66.),r=exp2(blur)*.0006;
  vec4 soft=vec4(0.);
  for(int i=0;i<7;i++){
   float a=float(i)*1.0472+.4,part=i==6?.28:.12;vec2 at=i==6?back:back+r*wide*vec2(cos(a),sin(a));
   if(turned<1.)soft+=textureLod(map,at,blur)*part*(1.-turned);
   if(turned>0.)soft+=textureLod(above,at,max(0.,blur-1.))*part*turned;
  }
  diffuseColor*=mix(soft,textureLod(map,vec2(.5),8.),min(.55,gone*1.1));`).replace('#include <dithering_fragment>','gl_FragColor.a=0.;')}
 const beyond=new T.Mesh(keep(new T.PlaneGeometry(wide*far,deep*far)),around);beyond.rotation.x=-PI/2;beyond.position.y=.004;beyond.renderOrder=1
 for(let i=0,uv=beyond.geometry.attributes.uv;i<uv.count;i++)uv.setXY(i,(uv.getX(i)-.5)*far+.5,(uv.getY(i)-.5)*far+.5)
 world.add(beyond)
 let shelf=0 // how high the pier's raised shore stands
 const loose=[] // moving things stay out of the snapshot
 const paint=keep(new T.MeshLambertMaterial({map:maps[1]})),spot=V(0,0,0)
 // Glass: clear face on, whiter where it curves away. Drawn after everything it covers.
 const glass=([face,rim])=>{
  const g=keep(new T.MeshLambertMaterial({map:maps[1],transparent:true,depthWrite:false,side:T.DoubleSide}))
  g.onBeforeCompile=s=>{s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`diffuseColor.a*=mix(${face.toFixed(3)},${rim.toFixed(3)},pow(1.-abs(normal.z),2.2));\n#include <opaque_fragment>`)}
  g.customProgramCacheKey=()=>'glass'+face+rim;return g
 }
 // Holograms shine by themselves, so night barely dims them.
 const holo=opacity=>{const m=keep(new T.MeshBasicMaterial({map:maps[1],transparent:true,opacity,side:T.DoubleSide}));lit.push(m);return m}
 // Every cell in a pile bobs to its own beat, all in one draw.
 const alive=()=>{
  const m=keep(new T.MeshLambertMaterial({map:maps[1]}))
  m.onBeforeCompile=s=>{s.uniforms.clock=clock;s.vertexShader='attribute float beat;uniform float clock;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfloat own=beat*44.;transformed+=step(.002,beat)*.022*vec3(.7*sin(clock*.62+own*1.7),.5+.5*sin(clock*1.05+own),.7*cos(clock*.54+own));')}
  m.customProgramCacheKey=()=>'alive';return m
 }
 head.models.forEach((m,j)=>{
  const part=models[j],geo=keep(new T.BufferGeometry()),p=new Float32Array(part.p.length)
  for(let i=0;i<p.length;i++)p[i]=m.lo[i%3]+part.p[i]/65535*m.span
  geo.setAttribute('position',new T.BufferAttribute(p,3));geo.setAttribute('normal',new T.BufferAttribute(part.n,3,true));geo.setAttribute('uv',new T.BufferAttribute(part.u,2,true));geo.setIndex(new T.BufferAttribute(part.i,1))
  if(head.water===1&&m.map&&!m.float)for(let i=1;i<p.length;i+=3)shelf=max(shelf,p[i])
  const mesh=new T.Mesh(geo,m.map?flat({map:maps[m.map]}):m.glass?glass(m.glass):m.glow?holo(m.glow):m.alive?alive():paint);world.add(mesh)
  if(m.alive)geo.setAttribute('beat',new T.BufferAttribute(part.c,1,true))
  if(m.glass||m.glow)mesh.renderOrder=m.glass?3:2
  if(m.float){ // planes and ducks ride the water
   const {at:[x,,z],beat,sway,rise}=m.float;mesh.position.set(x,0,z);loose.push(mesh)
   moving.push((dt,t)=>{mesh.position.y=sin(t*1.15+beat)*rise;mesh.rotation.set(sin(t*.83+beat*1.7)*sway,sin(t*.31+beat)*sway*1.4,cos(t*.97+beat)*sway)})
  }
 })
 // Round the raised shore, a second copy at water level closes the gap under the first.
 if(shelf){const low=new T.Mesh(beyond.geometry,around);low.rotation.x=-PI/2;low.renderOrder=2;low.visible=false;world.add(low);beyond.userData.low=low}
 // Soft round shadows for whatever moves; everything still has its shadow painted on the ground.
 const dab=keep(new T.CircleGeometry(1,24));dab.rotateX(-PI/2)
 const shade=keep(new T.MeshBasicMaterial({color:0x4a2323,transparent:true,opacity:.3,depthWrite:false}))
 const ball=keep(new T.SphereGeometry(1,28,20)),up=V(0,1,0),axis=V(0,0,0),step=V(0,0,0),turn=new T.Quaternion
 for(const r of head.riders||[]){
  const g=new T.Group(),body=new T.Mesh(ball,keep(new T.MeshLambertMaterial({map:maps[r.map]}))),shine=new T.Mesh(ball,flat({map:maps[r.map+1],transparent:true,depthWrite:false})),under=new T.Mesh(dab,shade)
  const path=route(r.path.map(q=>at(...q)),r.back);let d=r.from*path.long;const was=V(0,0,0)
  body.scale.setScalar(r.r);shine.scale.setScalar(r.r*1.012);under.scale.setScalar(r.r*.86);under.position.set(r.r*.16,.012-r.r,r.r*.1)
  g.add(under,body,shine);world.add(g);loose.push(g);path.place(d,was);was.y=r.r;g.position.copy(was)
  body.quaternion.setFromAxisAngle(V(1,0,0),-head.el)
  if(r.spikes){ // some cells carry little knobs all round
   const knob=keep(new T.ConeGeometry(.085,.34,7)),mesh=keep(new T.InstancedMesh(knob,keep(new T.MeshLambertMaterial({color:r.spikes})),22)),to=new T.Object3D
   for(let i=0;i<22;i++){const y=1-(i+.5)/11,a=i*2.399963,s=Math.sqrt(1-y*y);to.position.set(cos(a)*s,y,sin(a)*s).multiplyScalar(1.12);to.quaternion.setFromUnitVectors(up,to.position.clone().normalize());to.updateMatrix();mesh.setMatrixAt(i,to.matrix)}
   body.add(mesh)
  }
  moving.push((dt,t,view)=>{
   d+=r.speed*dt;path.place(d,spot);spot.y=r.r;step.subVectors(spot,was)
   const far=step.length()
   if(far>0&&far<r.r){axis.crossVectors(up,step).normalize();body.quaternion.premultiply(turn.setFromAxisAngle(axis,far/r.r))}
   was.copy(spot);g.position.copy(spot)
   // Cells shrink away before the edge of the ground, and grow back where the road comes in.
   const inside=min(1,max(0,(min(wide/2-abs(spot.x),deep/2-abs(spot.z))-r.r*.2)/(r.r*1.6))),grown=inside*(2-inside);g.visible=grown>.02;g.scale.setScalar(max(.001,grown));g.position.y=r.r*grown
   // Light stays where the drawing puts it, while the cell turns underneath.
   shine.quaternion.setFromAxisAngle(up,view.yaw).multiply(turn.setFromAxisAngle(V(1,0,0),-view.pitch))
  })
 }
 if(head.sign){ // the lab's sign turns to stay readable
  const {at:foot,w,h,foot:lift,uv:[a,b,c,d]}=head.sign,[x,z]=at(...foot),g=new T.Group(),board=keep(new T.PlaneGeometry(w,h)),blue=flat({map:maps[1]})
  board.attributes.uv.set([a,d,c,d,a,b,c,b]);board.translate(0,lift+h/2,.02)
  const pole=new T.Mesh(keep(new T.CylinderGeometry(.012,.012,lift,8)),keep(new T.MeshLambertMaterial({color:0xe9eef4}))),base=new T.Mesh(ball,keep(new T.MeshLambertMaterial({color:0x24319b})))
  pole.position.y=lift/2;base.scale.setScalar(.035);base.position.y=.02
  const slab=new T.Mesh(keep(new T.BoxGeometry(w,h,.036)),keep(new T.MeshLambertMaterial({color:0xf2f5f8})));slab.position.y=lift+h/2
  g.add(new T.Mesh(board,blue),slab,pole,base);g.position.set(x,0,z);world.add(g)
  moving.push((dt,t,view)=>{g.rotation.y=view.yaw})
 }
 // Flat cells creep: they stretch one way while they narrow the other.
 for(const c of head.crawlers||[]){
  const part=c.outline.map(([u,v])=>new T.Vector2(...at(u,v))),mid=new T.Vector2(...at(...c.at)),shape=new T.Shape(part.map(p=>new T.Vector2(p.x-mid.x,mid.y-p.y)))
  const geo=keep(new T.ExtrudeGeometry(shape,{depth:c.high,bevelEnabled:false,curveSegments:1})),uv=geo.attributes.uv,p=geo.attributes.position
  for(let i=0;i<uv.count;i++)uv.setXY(i,(p.getX(i)+mid.x)/wide+.5,.5-(mid.y-p.getY(i))/deep)
  geo.rotateX(-PI/2)
  const [bx,by,bw,bh]=c.box,wash=flat({map:maps[c.map]}),side=flat({color:c.side})
  for(let i=0;i<uv.count;i++)uv.setXY(i,(uv.getX(i)*head.size[0]-bx)/bw,1-((1-uv.getY(i))*head.size[1]-by)/bh)
  const g=new T.Mesh(geo,[wash,side]);world.add(g)
  moving.push((dt,t)=>{const s=sin(t*.7+c.beat)*.045;g.position.set(mid.x+sin(t*.13+c.beat)*c.roam,(c.lift||0)+.004,mid.y+cos(t*.11+c.beat*2)*c.roam*.6);g.scale.set(1+s,1+.18*sin(t*.7+c.beat+1),1-s)})
 }
 // The team that stands here comes in a file of its own, and joins whenever that arrives.
 let crowd=null,gone=false
 async function join(people){const c=await makeCrowd(people,head);if(gone){c.dispose();return}crowd=c;world.add(c.group);own.push(c)}
 const view={yaw:0,pitch:head.el,zoom:1,x:0,z:0},goal={...view},card=[-1,-1]
 let settled=false
 // Draws the finished scene twice for the ground beyond its edges: as the drawing saw it, and from straight above.
 // The first joins up exactly in the opening view, the second from every other side.
 function surround(gfx,across=1024){
  const was=gfx.getRenderTarget(),shown=[]
  const shoot=(across,tall,pitch)=>{
   const shot=keep(new T.WebGLRenderTarget(across,Math.round(across*tall/wide),{colorSpace:T.SRGBColorSpace,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,stencilBuffer:false})),eye=new T.OrthographicCamera(-wide/2,wide/2,tall/2,-tall/2,.1,80)
   eye.up.set(0,0,-1);eye.position.set(0,sin(pitch)*30,cos(pitch)*30);eye.lookAt(0,0,0)
   gfx.setRenderTarget(shot);gfx.render(world,eye);return shot.texture
  }
  for(const f of moving)f(0,0,view)
  if(crowd)loose.push(crowd.group)
  beyond.visible=false;for(const o of loose){shown.push(o.visible);o.visible=false}
  around.map=shoot(across,head.size[1]*head.unit,head.el);above.value=shoot(across/2,deep,PI/2)
  gfx.setRenderTarget(was)
  beyond.visible=true;loose.forEach((o,i)=>o.visible=shown[i])
 }
 return {
  surround,
  world,camera,view,goal,join,get crowd(){return crowd},size:[wide,deep],el:head.el,
  home(now){Object.assign(goal,{yaw:0,pitch:head.el,zoom:1,x:0,z:0});if(now)Object.assign(view,goal)},
  still:()=>settled&&Object.keys(view).every(k=>abs(view[k]-goal[k])<2e-4),
  // Moves everything on by dt seconds and frames the scene. `room` is the part of the screen kept clear for the info card.
  step(dt,t,k,W,H,room,night,share){
   for(const key in view)view[key]+=(goal[key]-view[key])*k
   clock.value=t;for(const f of moving)f(dt,t,view)
   crowd?.step(dt,t,share)
   // The card slides over a corner of the scene rather than squeezing it. Tucked away, the whole scene is clear.
   for(const i of [0,1])card[i]=card[i]<0?room[i]:card[i]+(room[i]-card[i])*k
   settled=abs(card[0]-room[0])+abs(card[1]-room[1])<.5
   const tall=head.size[1]*head.unit,narrow=W/H<.79,free=[W-card[0]*.55,H-card[1]]
   const fit=max(wide*W/free[0]*(narrow?.63:.97),tall*W/free[1]*.97),w=fit/2/view.zoom,h=w*H/W
   Object.assign(camera,{left:-w,right:w,top:h,bottom:-h})
   const spare=W-wide*W/fit,left=spare<card[0]?max(spare/2,min(card[0],spare+card[0]*.02)):card[0]+(spare-card[0])/2
   const sx=(spare-2*left)/W*w,sy=-card[1]/H*h
   const cy=cos(view.yaw),sy_=sin(view.yaw),cp=cos(view.pitch),sp=sin(view.pitch)
   const aim=V(view.x+sx*cy-sy*sy_*0,0,view.z-sx*sy_)
   aim.add(V(-sy_*sp,cp,-cy*sp).multiplyScalar(sy))
   turned.value=min(1,(abs(Math.atan2(sin(view.yaw),cos(view.yaw)))+abs(view.pitch-head.el))*2.5)
   beyond.position.y=.004+shelf*turned.value
   if(shelf)beyond.userData.low.visible=turned.value>0
   // Brought nearer the eye without moving on screen, it hides the cut tops of whatever stands lower than `cover`.
   // Seen from another side nothing is cut there, so it settles back onto the ground.
   near.value=cover/sin(head.el)/79.9*(1-turned.value)
   camera.position.set(aim.x+sy_*cp*30,aim.y+sp*30,aim.z+cy*cp*30);camera.lookAt(aim);camera.updateProjectionMatrix();camera.updateMatrixWorld()
   dusk.setRGB(1-night*.68,1-night*.58,1-night*.26);for(const m of plain)m.color.copy(m.userData.own).multiply(dusk);for(const m of lit)m.color.setScalar(1-night*.12)
   world.background.copy(sea).lerp(deepSea,night);sky.color.copy(dusk);lamp.intensity=.75*(1-night*.75)
   return 2*w
  },
  dispose(){gone=true;for(const o of own)o.dispose?.()}
 }
}
