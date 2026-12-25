import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {open,grounded,route} from './src/area.mjs'

const files=readdirSync('src/areas').filter(f=>f.endsWith('.bin'))
const load=f=>{const b=readFileSync('src/areas/'+f);return open(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}

test('detailed places stay small enough for phones',()=>{
 assert.ok(files.length)
 for(const f of files){
  const {models}=load(f),triangles=models.reduce((n,m)=>n+m.i.length/3,0)
  assert.ok(readFileSync('src/areas/'+f).length<1.7e6,f);assert.ok(triangles<9e4,f+' '+triangles)
 }
})
test('every triangle points at a real corner, and every picture is there',()=>{
 for(const f of files){
  const {head,models,pictures}=load(f)
  for(const m of models){const n=m.p.length/3;assert.ok(m.i.every(i=>i<n));assert.equal(m.n.length,n*3);assert.equal(m.u.length,n*2)}
  for(const p of pictures)assert.equal(String.fromCharCode(...p.slice(8,12)),'WEBP')
  for(const r of [...head.riders,...head.crawlers])assert.ok(r.map<pictures.length)
 }
})
test('the drawing maps onto the ground evenly',()=>{
 const at=grounded({size:[200,100],unit:.1,el:Math.PI/6})
 assert.deepEqual(at(100,50),[0,0]);const [x,z]=at(200,100);assert.ok(Math.abs(x-10)<1e-9&&Math.abs(z-10)<1e-9)
})
test('cells keep an even pace on a loop and turn round at the ends of a dead end',()=>{
 const V=()=>({x:0,y:0,z:0,set(x,y,z){this.x=x;this.y=y;this.z=z;return this}}),pts=[[0,0],[4,0],[8,3],[12,3]]
 const loop=route(pts,false),walk=route(pts,true)
 assert.ok(Math.abs(loop.along(loop.long+1)-1)<1e-9)
 for(let d=0;d<walk.long*4;d+=.37){const a=walk.along(d);assert.ok(a>=0&&a<=walk.long+1e-9)}
 assert.ok(Math.abs(walk.along(walk.long)-walk.long)<1e-9)
})
