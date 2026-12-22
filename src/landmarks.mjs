// Blender sculpts of the tumour, stromal tissue and lava. See landmarks.py.
import * as T from 'three'
import data from './landmarks.json'

const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0))
export function decode({lo,span,p,i,...extra}){
 const q=new Uint16Array(bytes(p).buffer),v=new Float32Array(q.length)
 for(let k=0;k<v.length;k++)v[k]=lo[k%3]+q[k]/65535*span
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(v,3))
 geo.setIndex(new T.BufferAttribute(new Uint16Array(bytes(i).buffer),1))
 for(const k in extra)geo.setAttribute(k,new T.BufferAttribute(bytes(extra[k]),1,true))
 geo.computeVertexNormals();return geo
}
const sphere=decode(data.sphere),bead=new T.IcosahedronGeometry(1,1)
bead.setAttribute('normal',bead.attributes.position.clone())

function shadowed(mesh){mesh.castShadow=mesh.receiveShadow=true;return mesh}
export function instances(geo,mat,list,place){
 const mesh=shadowed(new T.InstancedMesh(geo,mat,list.length)),o=new T.Object3D(),c=new T.Color()
 list.forEach((item,i)=>{
  o.rotation.set(0,0,0);c.set(place(o,item));o.updateMatrix()
  mesh.setMatrixAt(i,o.matrix);mesh.setColorAt(i,c)
 })
 return mesh
}

export const crown=decode(data.crown)
export const spheres={small:bead,large:sphere}
export function cells(scene,{cellWash,hotWash,stromaWash,clay}){
 const core=clay.clone();core.color.set(0x141c58)
 scene.add(shadowed(new T.Mesh(decode(data.core),core)))
 // The smallest cells use a lighter sphere; the painted shading hides the change.
 for(const hot of [false,true])for(const small of [false,true])scene.add(instances(small?bead:sphere,hot?hotWash:cellWash,data.cells.filter(c=>c[0]>0===hot&&c[3]<105===small),(o,[x,y,z,r,c])=>{
  o.position.set(x/1e3,y/1e3,z/1e3);o.scale.setScalar(r/1e3);return c
 }))
 scene.add(instances(decode(data.lens),stromaWash,data.stroma,(o,[x,y,z,a,b,c,d,s,w,k])=>{
  o.position.set(x,y,z);o.quaternion.set(a,b,c,d);o.scale.set(s,w,.15);return k
 }))
 const fibre=clay.clone();fibre.color.set(0xf5701c)
 scene.add(shadowed(new T.Mesh(decode(data.nerves),fibre)))
 return {riders:data.riders,germs:data.germs,nuclei:data.nuclei}
}

// Heat is baked per vertex: 0 at the cooling margin and 1 along the channel.
export function lava(scene,paper,time){
 const mat=new T.ShaderMaterial({
  uniforms:{paper:{value:paper},t:time},
  vertexShader:`attribute float heat,run;
  varying float vHeat,vRun;varying vec3 vPos,vWorld,vView;
  void main(){
   vHeat=heat;vRun=run;vPos=position;vWorld=normal;vView=normalMatrix*normal;
   gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }`,
  fragmentShader:`uniform sampler2D paper;uniform float t;
  varying float vHeat,vRun;varying vec3 vPos,vWorld,vView;
  vec3 lin(vec3 c){return mix(c/12.92,pow((c+.055)/1.055,vec3(2.4)),step(.04045,c));}
  void main(){
   vec2 p=vPos.xz+vec2(.39,-.87)*vPos.y;
   float swirl=texture2D(paper,p*.83+vec2(0.,t*.021)).r-.5;
   float drift=texture2D(paper,p*vec2(.52,.31)+vec2(.3,t*.034)).r-.5;
   // Brighter pulses travel down each channel. Whole cycles hide the wrap in vRun.
   float pulse=.5*sin(vRun*169.646-t*1.9)+.5*sin(vRun*75.398-t*1.15+swirl*3.);
   vec3 n=normalize(vWorld),v=normalize(vView);
   float sun=dot(n,normalize(vec3(-.42,.86,.3)));
   float h=vHeat+.2*swirl+.5*drift+.12*(sun-.5)+.17*pulse*smoothstep(.1,.7,vHeat);
   float e=max(fwidth(h)*.7,.018);
   vec3 c=vec3(.33,.075,.13);
   c=mix(c,vec3(.655,.125,.09),smoothstep(.2-e,.2+e,h));
   c=mix(c,vec3(.882,.251,.075),smoothstep(.4-e,.4+e,h));
   c=mix(c,vec3(.965,.447,.09),smoothstep(.6-e,.6+e,h));
   c=mix(c,vec3(1.,.655,.18),smoothstep(.84-e,.84+e,h));
   c=mix(c,vec3(1.,.86,.43),smoothstep(1.06-e,1.06+e,h));
   c*=mix(.8,1.05,smoothstep(-.1,.45,sun+.3*swirl));
   float rim=1.-abs(v.z);
   c=mix(c,c*vec3(.45,.3,.42),smoothstep(.66,.9,rim)*.7);
   gl_FragColor=vec4(lin(c),1.);
   #include <colorspace_fragment>
  }`
 })
 scene.add(new T.Mesh(decode(data.lava),mat))
 return data.paths.map(path=>new T.CatmullRomCurve3(path.map(p=>new T.Vector3(...p))))
}
