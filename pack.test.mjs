import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync,readdirSync} from 'node:fs'
import {createHash} from 'node:crypto'
import {inflateRawSync} from 'node:zlib'
import {openSmall} from './src/pack.mjs'
import {unpack} from './src/portrait-body.mjs'
import {openCrowd} from './src/crowd.mjs'
import {open} from './src/area.mjs'

const read=f=>{let b=readFileSync(f);if(b.toString('latin1',0,4)==='TINY')b=inflateRawSync(b.subarray(4));return b.buffer.slice(b.byteOffset,b.byteOffset+b.length)}
// The same triangles, whatever order they are listed in: compare where their corners stand and what they are painted with.
const shape=(p,u,i,fine)=>{
 const out=[]
 for(let k=0;k<i.length;k+=3){const t=[0,1,2].map(c=>{const v=i[k+c];return [p[v*3],p[v*3+1],p[v*3+2],u[v*2],u[v*2+1]].map(x=>Math.min((1<<16-fine)-1,(x+(1<<fine-1))>>fine)).join()});const s=t.indexOf([...t].sort()[0]);out.push(t[s]+'/'+t[(s+1)%3]+'/'+t[(s+2)%3])}
 return out.sort()
}
const same=(a,b,fine)=>{const x=shape(a.p,a.u,a.i,fine),y=shape(b.p.map(v=>v>>fine<<fine),b.u.map(v=>v>>fine<<fine),b.i,0).length;assert.equal(x.length,y)
 const z=[];for(let k=0;k<b.i.length;k+=3){const t=[0,1,2].map(c=>{const v=b.i[k+c];return [b.p[v*3],b.p[v*3+1],b.p[v*3+2],b.u[v*2],b.u[v*2+1]].map(n=>n>>fine).join()});const s=t.indexOf([...t].sort()[0]);z.push(t[s]+'/'+t[(s+1)%3]+'/'+t[(s+2)%3])}
 assert.deepEqual(z.sort(),x)}
test('every original has a small copy made from it',()=>{
 for(const folder of ['people','areas','crowds']){
  const all=readdirSync('src/'+folder).filter(f=>f.endsWith('.bin'));assert.deepEqual(readdirSync('src/small/'+folder).sort(),all.sort())
  for(const f of all){
   const whole=readFileSync('src/'+folder+'/'+f),small=openSmall(read('src/small/'+folder+'/'+f))
   assert.equal(small.head.of,createHash('sha256').update(whole).digest('hex').slice(0,12),folder+'/'+f+' is stale: run tools/shrink.py')
   assert.ok(readFileSync('src/small/'+folder+'/'+f).length<whole.length*.75)
  }
 }
})
test('small portraits keep every triangle, joint and pair of glasses',()=>{
 for(const n of [0,11,21,37]){const a=unpack(read('src/people/'+n+'.bin')),b=unpack(read('src/small/people/'+n+'.bin'));same(a.parts,b.parts,3);assert.deepEqual(a.head.bones,b.head.bones);if(a.parts.ep)assert.deepEqual([...a.parts.ep],[...b.parts.ep])
  const sum=q=>q.reduce((s,v)=>s+v,0);assert.equal(sum(a.parts.w),sum(b.parts.w));assert.equal(sum(a.parts.n),sum(b.parts.n))}
})
test('small teams keep everyone in their own stretch of points',()=>{
 for(const f of ['0','map']){const a=openCrowd(read('src/crowds/'+f+'.bin')),b=openCrowd(read('src/small/crowds/'+f+'.bin'));same(a.parts,b.parts,3);assert.deepEqual(a.head.people,b.head.people)}
})
test('small places keep every model',()=>{
 for(let i=0;i<6;i++){const a=open(read('src/areas/'+i+'.bin')),b=open(read('src/small/areas/'+i+'.bin'));assert.equal(a.pictures.length,b.pictures.length);a.models.forEach((m,k)=>same(m,b.models[k],2))}
})
