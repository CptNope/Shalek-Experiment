import test from 'node:test'
import assert from 'node:assert/strict'
import { Scene } from 'three'
import { makeTeam } from './src/team.mjs'

const scene = new Scene()
const team = makeTeam(scene)

test('all six locations have their own group, including alternate outfits', () => {
  assert.deepEqual(team.groups.map(group => group.length), [16, 16, 10, 11, 12, 11])
  assert.equal(new Set(team.all.map(actor => actor.name)).size, 35)
  assert.equal(new Set(team.all.map(actor => actor.id)).size, 38)
  for (const group of team.groups) {
    assert.equal(group.length, new Set(group.map(a => a.name)).size)
    for (const actor of group) assert.equal(team.groups[actor.zone][actor.slot], actor)
  }
})

test('all rigs animate and replay the same pose when time is held', () => {
  for (const actor of team.all) {
    const snapshot = t => {
      actor.animate(t, true)
      return actor.pieces.flatMap(p => p.g.matrixWorld.elements)
    }
    const start = snapshot(0)
    assert.ok(start.every(Number.isFinite))
    assert.notDeepEqual(start, snapshot(.85), actor.name)
    assert.deepEqual(start, snapshot(0), actor.name)
  }
})

test('map and portrait batches stay within their GPU buffers', () => {
  for (const subject of [null, ...team.all]) {
    team.draw(2.3, subject, {x: 0, z: 0}, 18)
    const world = subject ? team.studio : scene
    for (const mesh of world.children.filter(m => m.isInstancedMesh)) {
      assert.ok(mesh.count <= mesh.instanceMatrix.count)
      assert.ok(mesh.instanceMatrix.array.every(Number.isFinite))
    }
  }
})

test('the running loop stays clear of the other people on the beach', () => {
  const group = team.groups[1]
  for (let i = 0; i < 360; i++) {
    for (const actor of group) actor.animate(i / 60, false)
    const runner = group.find(a => a.id === 37)
    for (const actor of group) {
      if (actor === runner) continue
      assert.ok(runner.root.position.distanceTo(actor.root.position) > .28)
    }
  }
})

test('the close-up camera keeps the moving head in view across screen sizes', () => {
  for (const actor of team.all) {
    for (const [w, h] of [[375,812], [1280,720], [844,390]]) {
      for (const t of [0, 1.2, 2.3]) {
        actor.animate(t, true)
        const full = team.poseCamera(actor, w, h, t, .15)
        const close = team.poseCamera(actor, w, h, t, .15, 1)
        assert.ok(close < full)
        team.camera.updateMatrixWorld()
        const head = actor.head.position.clone().setFromMatrixPosition(actor.head.matrixWorld)
        head.project(team.camera)
        assert.ok(Math.abs(head.x) < .1 && Math.abs(head.y) < .5, actor.name)
      }
    }
  }
})

test('all character meshes have finite positions and normals at both resolutions', () => {
  for (const world of [scene, team.studio]) {
    for (const mesh of world.children.filter(m => m.isInstancedMesh)) {
      const { position, normal } = mesh.geometry.attributes
      assert.equal(position.count, normal.count)
      assert.ok(position.array.every(Number.isFinite))
      assert.ok(normal.array.every(Number.isFinite))
    }
  }
})
