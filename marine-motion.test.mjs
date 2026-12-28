import { test } from 'node:test'
import assert from 'node:assert/strict'
import { cetacean, fishRoute, rayRoute, sealRoute, swimPose, turtleRoute } from './src/marine-motion.mjs'

for (const [name, count, route, spacing] of [
  ['orcas', 2, i => cetacean(true, i).at, 2],
  ['dolphins', 2, i => cetacean(false, i).at, 1.5],
  ['seals', 2, sealRoute, 1.2],
  ['fish', 13, fishRoute, .3],
  ['rays', 4, rayRoute, .95],
  ['turtles', 5, turtleRoute, 1.2]
]) {
  test(name + ' face forward and maintain spacing through turns', () => {
    const paths = Array.from({length: count}, (_, i) => route(i))
    for (let frame = 0; frame < 60 * 30; frame++) {
      const t = frame / 30
      const poses = paths.map(at => swimPose(at, t))
      poses.forEach(({x, y, z, yaw, pitch, bank}, i) => {
        assert.ok([x, y, z, yaw, pitch, bank].every(Number.isFinite))
        const next = paths[i](t + 1/30)
        const dx = next.x - x, dz = next.z - z
        const forward = Math.sin(yaw)*dx + Math.cos(yaw)*dz
        assert.ok(forward > .98 * Math.hypot(dx, dz), 'sliding at ' + t)
        for (const other of poses.slice(0, i)) {
          assert.ok(Math.hypot(x - other.x, z - other.z) > spacing, 'overlap at ' + t)
        }
      })
    }
  })
}
test('the turtles by the pier and the dolphins keep out of each other\'s way', () => {
  for (let t = 0; t < 900; t += .1) for (const i of [3, 4]) for (const j of [0, 1]) {
    const a = turtleRoute(i)(t), b = cetacean(false, j).at(t)
    assert.ok(Math.hypot(a.x - b.x, a.z - b.z) > 1, 'too close at ' + t)
  }
})
