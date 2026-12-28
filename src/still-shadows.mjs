// Most of what casts a shadow never moves. Its shadows are drawn once and kept; after that
// each refresh copies them back and adds only the people, animals and vehicles on top.
import * as T from 'three'

export function keepStillShadows(gfx,world,light,wanted){
 const gl=gfx.getContext(),pass=gfx.shadowMap,draw=pass.render,handle=target=>gfx.properties.get(target).__webglFramebuffer
 let kept=null,still=null,live=null,fresh=false
 // What would change a shadow: where it stands, how its copies are placed, its shape.
 const stamp=m=>{const e=m.matrixWorld.elements;let s=(m.isInstancedMesh?m.instanceMatrix.version:0)+m.geometry.attributes.position.version*7;for(let i=0;i<16;i++)s=s*1.0137+e[i]*(i+1);return s}
 function sort(){
  still=[];live=[]
  world.traverse(m=>{
   if(!m.isMesh)return
   if(m.isSkinnedMesh||m.isBatchedMesh)live.push(m)
   else if(m.castShadow)still.push({mesh:m,at:stamp(m),shape:m.geometry,seen:m.visible})
  })
 }
 function copy(from,to){
  gl.bindFramebuffer(gl.READ_FRAMEBUFFER,handle(from));gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,handle(to))
  gl.blitFramebuffer(0,0,from.width,from.height,0,0,to.width,to.height,gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT,gl.NEAREST)
 }
 const without=(list,fn)=>{const on=list.filter(m=>m.castShadow);for(const m of on)m.castShadow=false;try{fn()}finally{for(const m of on)m.castShadow=true}}
 pass.render=function(lights,scene,camera){
  if(scene!==world||!pass.needsUpdate||!wanted()){if(scene===world&&pass.needsUpdate)fresh=false;return draw.call(pass,lights,scene,camera)}
  if(!still)sort()
  // Anything that turns out to move joins the moving set, and the rest is drawn afresh.
  still=still.filter(s=>{
   if(s.at!==stamp(s.mesh)){live.push(s.mesh);fresh=false;return false}
   if(s.shape!==s.mesh.geometry||s.seen!==s.mesh.visible){s.shape=s.mesh.geometry;s.seen=s.mesh.visible;fresh=false}
   return true
  })
  if(kept&&(kept.width!==light.shadow.mapSize.x||kept.height!==light.shadow.mapSize.y)){kept.dispose();kept=null}
  if(!kept||!fresh){
   without(live,()=>draw.call(pass,lights,scene,camera))
   const map=light.shadow.map
   if(!kept){kept=new T.WebGLRenderTarget(map.width,map.height,{minFilter:T.NearestFilter,magFilter:T.NearestFilter});gfx.initRenderTarget(kept)}
   const was=gfx.getRenderTarget();gfx.setRenderTarget(null);copy(map,kept);gl.bindFramebuffer(gl.FRAMEBUFFER,null);gfx.setRenderTarget(was)
   fresh=true;pass.needsUpdate=true
  }
  // three.js clears the shadow picture before drawing into it. Put the kept one there instead.
  const clear=gfx.clear
  gfx.clear=()=>{copy(kept,light.shadow.map);gl.bindFramebuffer(gl.FRAMEBUFFER,handle(light.shadow.map))}
  try{without(still.map(s=>s.mesh),()=>draw.call(pass,lights,scene,camera))}finally{gfx.clear=clear}
 }
 return {forget(){kept?.dispose();kept=null;still=null;fresh=false},get moving(){return live?.length},get resting(){return still?.length}}
}
