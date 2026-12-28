import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {openCrowd} from './src/crowd.mjs'

const placements=JSON.parse(readFileSync('src/placements.json')),areas=[0,1,2,3,4,5]
const load=i=>{const b=readFileSync('src/crowds/'+i+'.bin');return openCrowd(b.buffer.slice(b.byteOffset,b.byteOffset+b.length))}

test('each place holds the same people as the map',()=>{
 for(const i of areas)assert.deepEqual(load(i).head.people.map(p=>p.id).sort((a,b)=>a-b),placements[i].map(p=>p[0]).sort((a,b)=>a-b))
})
test('a whole team stays light enough for phones',()=>{
 for(const i of areas){assert.ok(readFileSync('src/crowds/'+i+'.bin').length<1.15e6);assert.ok(load(i).parts.i.length/3<27e3)}
})
test('every triangle and joint is there',()=>{
 for(const i of areas){
  const {head,parts}=load(i),n=parts.p.length/3
  assert.equal(head.people.reduce((s,p)=>s+p.count,0),n);assert.equal(parts.w.length,n*4);assert.ok(parts.i.every(k=>k<n))
  let from=0
  for(const p of head.people){for(let k=from*4;k<(from+p.count)*4;k++)assert.ok(parts.b[k]<p.bones.length);from+=p.count}
 }
})
test('nobody stands on top of anybody else',()=>{
 for(const i of areas){
  const {head}=load(i)
  for(const a of head.people)for(const b of head.people)if(a.id<b.id&&!a.run&&!b.run)assert.ok(Math.hypot(a.at[0]-b.at[0],(a.at[1]-b.at[1])*1.7)>70,a.id+' and '+b.id+' in place '+i)
 }
})
test('the map has a light copy of everyone who stands on it',()=>{
 const {head,parts}=load('map'),ids=[...new Set(placements.flat().map(p=>p[0]))].sort((a,b)=>a-b),n=parts.p.length/3
 assert.deepEqual(head.people.map(p=>p.id),ids);assert.equal(head.people.reduce((s,p)=>s+p.count,0),n)
 assert.equal(parts.w.length,n*2);assert.ok(parts.i.every(k=>k<n));assert.ok(parts.i.length/3<22e3)
 let from=0,at=0 // each person's triangles use only their own points
 for(const p of head.people){while(at<parts.i.length&&parts.i[at]<from+p.count)assert.ok(parts.i[at++]>=from);from+=p.count}
 assert.equal(at,parts.i.length)
 assert.ok(readFileSync('src/crowds/map.bin').length<.85e6)
})
