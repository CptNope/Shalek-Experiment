import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import {keepStillShadows} from './src/still-shadows.mjs'

// A stand-in renderer that records what each shadow pass was asked to draw.
function setup(){
 const world=new T.Scene(),light=new T.DirectionalLight(),log=[];light.shadow.mapSize.set(8,8)
 const add=o=>{o.castShadow=true;world.add(o);return o},house=add(new T.Mesh(new T.BoxGeometry())),dragon=add(new T.Mesh(new T.BoxGeometry()))
 const gl=new Proxy({},{get:()=>()=>{}})
 const gfx={getContext:()=>gl,properties:{get:()=>({})},initRenderTarget(){},setRenderTarget(){},getRenderTarget:()=>null,clear(){log.push('cleared')}}
 gfx.shadowMap={needsUpdate:true,render(){light.shadow.map||=new T.WebGLRenderTarget(8,8);gfx.clear();log.push(world.children.filter(o=>o.castShadow).map(o=>o===house?'house':'dragon').join('+'));this.needsUpdate=false}}
 const keep=keepStillShadows(gfx,world,light,()=>true)
 return {world,house,dragon,log,keep,draw(){world.updateMatrixWorld();gfx.shadowMap.needsUpdate=true;log.length=0;gfx.shadowMap.render([light],world,null);return log.join(' ')}}
}
test('scenery is drawn once and only moving things are drawn again',()=>{
 const s=setup();assert.equal(s.draw(),'cleared house+dragon ')
 s.dragon.position.x=1;assert.equal(s.draw(),'cleared house dragon') // found moving: the kept picture is made again without it
 s.dragon.position.x=2;assert.equal(s.draw(),'dragon');assert.equal(s.keep.moving,1);assert.equal(s.keep.resting,1)
 assert.ok(s.house.castShadow&&s.dragon.castShadow)
})
test('a new shape or a hidden building refreshes the kept shadows',()=>{
 const s=setup();s.draw();assert.equal(s.draw(),'')
 s.house.geometry=new T.SphereGeometry();assert.equal(s.draw(),'cleared house+dragon ')
 s.house.visible=false;assert.equal(s.draw(),'cleared house+dragon ')
})
