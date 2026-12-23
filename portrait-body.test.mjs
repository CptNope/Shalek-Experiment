import test from 'node:test'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {unpack} from './src/portrait-body.mjs'

test('each portrait carries a complete WebP atlas and a skinned mesh',()=>{
  const drawings=JSON.parse(readFileSync(new URL('./src/illustrations/sources.json',import.meta.url)))
  assert.equal(Object.keys(drawings).length,38)
  for(const id of Object.keys(drawings)){
    const data=readFileSync(new URL(`./src/people/${id}.bin`,import.meta.url))
    const {head,parts}=unpack(data.buffer.slice(data.byteOffset,data.byteOffset+data.byteLength))
    const texture=Buffer.from(parts.t)
    assert.equal(texture.toString('ascii',0,4),'RIFF',id)
    assert.equal(texture.toString('ascii',8,12),'WEBP',id)
    assert.equal(texture.readUInt32LE(4)+8,texture.length,id)
    assert.equal(4+data.readUInt32LE(0)+head.parts.t[0]+texture.length,data.length,id)
    const vertices=parts.p.length/3
    assert.equal(parts.u.length,2*vertices,id)
    assert.equal(parts.n.length,3*vertices,id)
    assert.equal(parts.b.length,4*vertices,id)
    assert.equal(parts.w.length,4*vertices,id)
    assert.ok(parts.b.every(joint=>joint<head.bones.length),id)
    assert.ok(parts.i.every(index=>index<vertices),id)
  }
})
