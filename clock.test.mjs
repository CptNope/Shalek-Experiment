import test from 'node:test'
import assert from 'node:assert/strict'
import { makeClock, ease } from './src/clock.mjs'

// Twelve seconds on screens and devices of very different speeds.
function run(fps) {
  const clock = makeClock(0); let glide = 0, drawn = 0
  for (let i = 1; i <= 12 * fps; i++) {
    const now = i * 1000 / fps
    if (clock.early(now)) continue
    clock.tick(now); drawn++; glide += (1 - glide) * ease(.3, clock.step)
  }
  return { time: clock.time, glide, drawn }
}
test('time and glides match at every frame rate', () => {
  const expected = 1 - Math.exp(-.3 * 12)
  for (const fps of [2, 5, 15, 30, 60, 90, 120, 144, 240]) {
    const { time, glide } = run(fps)
    assert.ok(Math.abs(time - 12) < .02, fps + ' fps ran for ' + time)
    assert.ok(Math.abs(glide - expected) < .001, fps + ' fps glided to ' + glide)
  }
})
test('very fast screens do not draw needless frames', () => {
  assert.ok(run(240).drawn <= 12 * 90); assert.equal(run(60).drawn, 720); assert.equal(run(90).drawn, 1080)
})
test('pausing and hidden tabs do not make the map jump', () => {
  const clock = makeClock(0)
  clock.tick(16); clock.tick(5000, true); assert.ok(Math.abs(clock.time - .016) < 1e-9)
  clock.resume(900000); clock.tick(900016); assert.ok(Math.abs(clock.time - .032) < 1e-9)
})
