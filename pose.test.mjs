import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import {readFileSync} from 'node:fs'
import {inflateRawSync} from 'node:zlib'
import {makeTownsfolk} from './src/crowd.mjs'

test('people on the map stand and move exactly as three.js would place them',async()=>{
 globalThis.createImageBitmap=async()=>({width:1,height:1})
 const b=inflateRawSync(readFileSync('src/small/crowds/map.bin').subarray(4))
 const root=()=>{const o=new T.Group();o.position.set(1.2,.49,-3);o.rotation.set(.1,.7,.15,'YXZ');return o}
 const all=[0,11,12,21,35,36,37].map((id,slot)=>({id,slot,height:.3,facing:.4,helloAt:.8,root:root(),talk:slot%2?{yaw:.5,beat:1}:null}))
 const folk=await makeTownsfolk(b.buffer.slice(b.byteOffset,b.byteOffset+b.length),all,o=>new T.MeshLambertMaterial(o),{})
 const {bones,boneInverses}=folk.mesh.skeleton,m=new T.Matrix4()
 for(const t of [0,1.7,2.6,41]){
  for(const a of all)folk.pose(a,t)
  for(const o of bones)if(!o.parent.isBone)o.parent.updateMatrixWorld(true)
  bones.forEach((o,i)=>{m.multiplyMatrices(o.matrixWorld,boneInverses[i]).elements.forEach((v,k)=>assert.ok(Math.abs(v-folk.joints[i*16+k])<2e-6,'joint '+i+' at '+t))})
 }
})
