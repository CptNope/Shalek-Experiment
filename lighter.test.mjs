import test from 'node:test'
import assert from 'node:assert/strict'
import * as T from 'three'
import { lighter, triangles } from './src/lighter.mjs'

const size = g => { g.computeBoundingBox(); return g.boundingBox.getSize(new T.Vector3()) }
test('distant shapes keep their outline with fewer triangles', () => {
  const ball = new T.SphereGeometry(1, 20, 14)
  // A remodelled sphere, such as a head of hair, must not turn back into a ball.
  const hair = ball.clone(); hair.type = 'SphereGeometry'; hair.parameters = ball.parameters; hair.scale(.15, .2, .1)
  for (const [g, cell] of [[ball, .42], [hair, .07]]) {
    const low = lighter(g, cell), a = size(g), b = size(low)
    assert.ok(triangles(low) < triangles(g) * .8)
    for (const k of 'xyz') assert.ok(Math.abs(a[k] - b[k]) < a[k] * .3, k)
  }
})
