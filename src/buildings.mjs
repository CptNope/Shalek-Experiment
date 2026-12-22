// Campus buildings, field labs and sample stations. See buildings.py.
import * as T from 'three'
import data from './buildings.json'
import {decode,instances,spheres} from './landmarks.mjs'

export const pads=data.pads
function painted(part){
 const geo=decode(part),tint=geo.attributes.tint.array,col=new Float32Array(tint.length),c=new T.Color()
 for(let i=0;i<tint.length;i+=3)c.setRGB(tint[i]/255,tint[i+1]/255,tint[i+2]/255,T.SRGBColorSpace).toArray(col,i)
 geo.deleteAttribute('tint');geo.setAttribute('color',new T.BufferAttribute(col,3));return geo
}
export function campus(scene,{clay,windows,cellWash,dusk}){
 const wall=clay.clone(),glass=windows.clone()
 wall.vertexColors=glass.vertexColors=true
 glass.emissive=windows.emissive // one lamp switch for every window
 const glow=new T.MeshBasicMaterial({vertexColors:true})
 // Clear shells: nearly invisible face-on, chalky at the rim, with one long glint.
 const vault=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{dusk},
  vertexShader:`varying vec3 n,w;
  void main(){n=normalize(normalMatrix*normal);w=normalize(normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec3 n,w;uniform float dusk;
  void main(){
   vec3 v=normalize(n);if(!gl_FrontFacing)v=-v;
   float rim=smoothstep(.42,.97,1.-abs(v.z));
   float glint=smoothstep(.93,.95,dot(v,normalize(vec3(-.42,.62,.66))));
   float a=gl_FrontFacing?.1+.62*rim+.55*glint:.05+.2*rim;
   gl_FragColor=vec4(mix(vec3(.86,.95,.98),vec3(.3,.47,.72),dusk*.75),a*(1.-.35*dusk));
   #include <colorspace_fragment>
  }`})
 // Honey-coloured resin: deep at the rim, clear in the middle, with a wet highlight.
 const amber=vault.clone();amber.uniforms={dusk};amber.fragmentShader=`varying vec3 n,w;uniform float dusk;
  void main(){
   vec3 v=normalize(n);bool front=gl_FrontFacing;if(!front)v=-v;
   float rim=smoothstep(.35,.95,1.-abs(v.z));
   float shine=smoothstep(.962,.972,dot(v,normalize(vec3(-.52,.5,.69))));
   vec3 c=mix(vec3(.96,.66,.2),vec3(.72,.36,.07),rim);
   if(!front)c=vec3(.86,.5,.12);
   c=mix(c,vec3(1.,.93,.66),shine*(front?1.:0.));
   c*=mix(vec3(1.),vec3(.34,.42,.68),dusk);
   gl_FragColor=vec4(pow(c,vec3(2.2)),front?max(.34+.6*rim,shine*.85):.42);
   #include <colorspace_fragment>
  }`
 const mats={solid:wall,glass,glow,vault,amber}
 for(const kinds of Object.values(data.sites))for(const [kind,part] of Object.entries(kinds)){
  const mesh=new T.Mesh(painted(part),mats[kind])
  mesh.castShadow=mesh.receiveShadow=kind==='solid'||kind==='glass'
  if(kind==='vault'||kind==='amber')mesh.renderOrder=3
  scene.add(mesh)
 }
 const put=(o,[x,y,z,r,c],i)=>{o.position.set(x/1e3,y/1e3,z/1e3);o.rotation.y=x;o.scale.setScalar(r/1e3);return c}
 scene.add(instances(spheres.small,cellWash,data.beads,put))
 scene.add(instances(decode(data.virus),cellWash,data.viruses,put))
}
