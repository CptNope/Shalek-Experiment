import test from 'node:test'
import assert from 'node:assert/strict'
import { makePace, levels } from './src/pace.mjs'

const run = (pace, ms, n) => { for (let i = 0; i < n; i++) pace.sample(ms) }

test('a smooth device keeps full detail', () => {
  const pace = makePace(); run(pace, 16.7, 5000); assert.equal(pace.level, 0)
  const half = makePace(); run(half, 30, 5000); assert.equal(half.level, 0)
})
test('a slow device steps down and stops at the lightest level', () => {
  const pace = makePace(); run(pace, 60, 70); assert.equal(pace.level, 1)
  run(pace, 60, 5000); assert.equal(pace.level, levels.length - 1)
})
test('one long pause, such as a tab switch, does not lower detail', () => {
  const pace = makePace()
  for (let i = 0; i < 100; i++) { pace.sample(9000); run(pace, 16, 60) }
  assert.equal(pace.level, 0)
})
