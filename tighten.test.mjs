import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {createRequire} from 'node:module'
import {numbers} from './src/pack.mjs'

const {tighten}=createRequire(import.meta.url)('./tools/tighten.cjs')
const models=(x,at='')=>x&&typeof x==='object'&&!Array.isArray(x)?typeof x.p==='string'?[[at,x]]:Object.entries(x).flatMap(([k,v])=>models(v,at+'/'+k)):[]
const find=(x,at)=>at.split('/').slice(1).reduce((o,k)=>o[k],x)
test('tightened scenery has exactly the same triangles and paint',()=>{
 for(const f of ['buildings','landmarks']){
  const whole=JSON.parse(readFileSync('src/'+f+'.json')),tight=tighten(whole)
  for(const [at,a] of models(whole)){
   const b=find(tight,at),extras=Object.keys(a).filter(k=>typeof a[k]==='string'&&k!=='p'&&k!=='i')
   const list=m=>{const p=numbers(m.p,Uint16Array),i=numbers(m.i,Uint16Array),n=p.length/3,e=extras.map(k=>numbers(m[k],Uint8Array)),out=[]
    for(let k=0;k<i.length;k+=3){const t=[0,1,2].map(c=>{const v=i[k+c];return [p[v*3],p[v*3+1],p[v*3+2],...e.flatMap(q=>[...q.slice(v*q.length/n,(v+1)*q.length/n)])].join()}),s=t.indexOf([...t].sort()[0]);out.push([0,1,2].map(c=>t[(s+c)%3]).join('/'))}
    return out.sort()}
   assert.deepEqual(list(b),list(a),f+at)
   if('tint' in a)assert.deepEqual(numbers(b.p,Uint16Array),numbers(a.p,Uint16Array)) // baked shade goes by point number
  }
 }
})
