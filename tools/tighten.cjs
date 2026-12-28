// Packs the scenery models in src/buildings.json and src/landmarks.json for the page. Nothing is
// rounded: each number is stored as its step from an earlier one, one character per byte, which
// the web server then compresses far better than base64. src/pack.mjs reads it back.
const zlib = require('zlib')
const size = s => zlib.deflateRawSync(Buffer.from(JSON.stringify(s)), {level: 6}).length
const fold = v => { v = (v + 32768 & 65535) - 32768; return v < 0 ? -2 * v - 1 : 2 * v }
const letters = list => String.fromCharCode(...list.map(b => b + 35))
const text = bytes => { let s = ''; for (let k = 0; k < bytes.length; k += 4096) s += letters([...bytes.slice(k, k + 4096)]); return s }
// `back` is how many places earlier the reference stands; `split` keeps x, y and z apart.
function steps(list, back, split) {
  const n = list.length, z = Array.from(list, (v, k) => fold(v - (k < back ? 0 : list[k - back]))), order = []
  for (let c = 0; c < split; c++) for (let k = c; k < n; k += split) order.push(z[k])
  return [back, split, n, text(order.map(v => v & 255)), text(order.map(v => v >> 8))]
}
const best = (list, options) => options.map(o => steps(list, ...o)).sort((a, b) => size(a) - size(b))[0]
const wide = s => { const b = Buffer.from(s, 'base64'); return new Uint16Array(b.buffer.slice(b.byteOffset, b.byteOffset + b.length)) }
// Walk from triangle to neighbouring triangle, and number the points as they are met.
function walk(index, points) {
  const n = index.length / 3, edges = new Map(), done = new Uint8Array(n), order = [], stack = []
  const key = (a, b) => a < b ? a * points + b : b * points + a
  for (let t = 0; t < n; t++) for (let c = 0; c < 3; c++) { const k = key(index[t * 3 + c], index[t * 3 + (c + 1) % 3]); if (!edges.has(k)) edges.set(k, []); edges.get(k).push(t) }
  for (let s = 0; s < n; s++) {
    if (done[s]) continue
    stack.push(s)
    while (stack.length) {
      const t = stack.pop(); if (done[t]) continue
      done[t] = 1; order.push(t)
      for (let c = 0; c < 3; c++) for (const u of edges.get(key(index[t * 3 + c], index[t * 3 + (c + 1) % 3]))) if (!done[u]) stack.push(u)
    }
  }
  const name = new Map(), out = new Uint16Array(index.length); let k = 0
  for (const t of order) for (let c = 0; c < 3; c++) { const v = index[t * 3 + c]; if (!name.has(v)) name.set(v, name.size); out[k++] = name.get(v) }
  return {index: out, from: [...name.keys()]}
}
// Corners as the distance back from the newest point.
function corners(list) {
  let next = 0; const back = Array.from(list, v => { const d = next - v; if (!d) next++; return d })
  return [0, 1, list.length, text(back.map(v => v & 255)), text(back.map(v => v >> 8))]
}
function tighten(x) {
  if (Array.isArray(x) || !x || typeof x !== 'object') return x
  if (typeof x.p !== 'string' || typeof x.i !== 'string') return Object.fromEntries(Object.entries(x).map(([k, v]) => [k, tighten(v)]))
  // Buildings carry paint and baked shade point by point, so only plain sculpts are renumbered.
  if (!('tint' in x)) {
    let p = wide(x.p), {index, from} = walk(wide(x.i), p.length / 3), extra = {}
    for (const [k, v] of Object.entries(x)) if (typeof v === 'string' && k !== 'p' && k !== 'i') { const b = Buffer.from(v, 'base64'); extra[k] = best(from.map(i => b[i]), [[1, 1], [2, 1]]) }
    if (from.length === p.length / 3) return {...x, p: best(from.flatMap(i => [p[i * 3], p[i * 3 + 1], p[i * 3 + 2]]), [[3, 3], [3, 1], [6, 3]]), i: corners(index), ...extra}
  }
  const out = {...x, p: best(wide(x.p), [[3, 3], [3, 1], [6, 3]]), i: best(wide(x.i), [[1, 1], [3, 3], [1, 3], [3, 1], [2, 1]])}
  for (const [k, v] of Object.entries(x)) if (typeof v === 'string' && k !== 'p' && k !== 'i') {
    const list = new Uint8Array(Buffer.from(v, 'base64')), tight = best(list, [[1, 1], [3, 3], [3, 1]])
    if (size(tight) < size(v)) out[k] = tight
  }
  return out
}
module.exports = {tighten, size}
