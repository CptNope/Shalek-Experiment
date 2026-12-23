import test from 'node:test'
import assert from 'node:assert/strict'
import { makePace, levels } from './src/pace.mjs'

const run = (pace, ms, n) => { for (let i = 0; i < n; i++) pace.sample(ms) }

test('a smooth device keeps full detail', () => {
  const pace = makePace(); run(pace, 16.7, 5000); assert.equal(pace.level, 0)
  const half = makePace(); run(half, 30, 5000); assert.equal(half.level, 0)
})
test('a slow device steps down and stops at the lightest level', () => {
  const pace = makePace(); run(pace, 60, 36); assert.equal(pace.level, 1)
  run(pace, 60, 5000); assert.equal(pace.level, levels.length - 1)
})
test('one long pause, such as a tab switch, does not lower detail', () => {
  const pace = makePace()
  for (let i = 0; i < 100; i++) { pace.sample(9000); run(pace, 16, 60) }
  assert.equal(pace.level, 0)
})
test('very slow and fairly slow devices settle after a similar wait', () => {
  const wait = ms => { const pace = makePace(); let t = 0; while (pace.level < levels.length - 1) { pace.sample(ms); t += ms } return t / 1000 }
  for (const ms of [40, 100, 250, 400]) assert.ok(wait(ms) > 5 && wait(ms) < 14, ms + ' ms took ' + wait(ms) + ' s')
})
test('a brief hitch does not lower detail', () => {
  const pace = makePace()
  for (let i = 0; i < 40; i++) { run(pace, 90, 8); run(pace, 16.7, 120) }
  assert.equal(pace.level, 0)
})
