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
test('a window left behind another one keeps full detail', () => {
  const pace = makePace(); run(pace, 16.7, 300)
  for (let i = 0; i < 300; i++) assert.equal(pace.sample(i % 3 ? 1000 : 1017, false), false)
  pace.sample(430); run(pace, 16.7, 300); assert.equal(pace.level, 0)
  run(pace, 1000, 60); assert.ok(pace.level > 0) // in front, a frame a second is a slow device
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
test('detail comes back when there is time to spare', () => {
  const pace = makePace({ start: 1, best: 1 }); run(pace, 60, 5000); assert.equal(pace.level, levels.length - 1)
  run(pace, 16.7, 2400); assert.equal(pace.level, 1)
})
test('a level that is too much is retried less and less often', () => {
  // This device manages level 2 easily but not level 1.
  const pace = makePace({ start: 1, best: 1 }); let changes = 0
  for (let t = 0; t < 300000;) { const ms = pace.level < 2 ? 45 : 16.7; if (pace.sample(ms)) changes++; t += ms }
  assert.ok(changes < 14, changes + ' changes in five minutes')
  assert.equal(pace.level, 2)
})
test('the whole map and close-ups keep separate levels', () => {
  const pace = makePace({ start: 1, best: 1 }); run(pace, 60, 200); const whole = pace.level; assert.ok(whole > 1)
  pace.look('close'); run(pace, 16.7, 2400); assert.equal(pace.level, 1)
  assert.equal(pace.look('whole'), true); assert.equal(pace.level, whole)
})
