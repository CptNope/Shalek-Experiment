// The local nose points along +Z. All motions use the viewer clock, including
// samples taken in the past to keep wake foam at the point of water contact.
const { sin, cos, PI, atan2, hypot } = Math
const turn = 2 * PI

function circuit(x, z, length, width, heading, period, phase) {
  const u = sin(heading), v = cos(heading)
  return (t, lane = 0, y = 0) => {
    const a = turn * t / period + phase
    const along = (length + lane) * sin(a)
    const across = (width + lane) * cos(a)
    return { x:x + u*along + v*across, y, z:z + v*along - u*across }
  }
}

export function swimPose(at, t) {
  const before = at(t - .035), p = at(t), after = at(t + .035)
  const dx = after.x - before.x, dz = after.z - before.z
  const yaw = atan2(dx, dz)
  const pitch = -atan2(after.y - before.y, hypot(dx, dz))
  const bend = atan2(after.x-p.x, after.z-p.z) - atan2(p.x-before.x, p.z-before.z)
  return {...p, yaw, pitch, bank: -.174 * Math.tanh(23 * sin(bend))}
}

// One smooth rise, airborne arc and re-entry per cycle. Staggering the calf
// keeps the pair visible even when one of them dives.
export function cetacean(orca, i) {
  const scale = orca ? (i ? .57 : .84) : (i ? .83 : 1)
  const period = orca ? 14.8 : 9.8
  const path = orca
    ? circuit(18.98, 1.39, 2.58, 1.62, 2.52, period, -.25 - 1.685*i)
    : circuit(10.95, 6.29, 2.03, 1.15, -2.46, period, -.18 - 1.885*i)
  const cycle = period / (orca ? 2 : 3)
  const at = t => {
    const a = turn * (t / cycle - .079 - .273*i)
    const rise = (.5 + .5*cos(a)) ** (orca ? 10 : 4)
    const y = scale * ((orca ? -.094 : -.071) + (orca ? .895 : .724)*rise
             - (orca ? .646 : .358)*(.5 - .5*cos(a))**4 + .044*sin(t*3.3 + i))
    return path(t, i ? .101 : 0, y)
  }
  return {at, scale}
}

export function sealRoute(i) {
  const path = circuit(15.98, 7.22, 1.64, 1.13, -.73, 15.7, 2.02*i - .46)
  return t => {
    const a = t*.99 + i*1.74
    const y = -.049 + .059*cos(a*2.05) - .488*(.5-.5*cos(a))**6
    return path(t + .48*sin(a), i ? -.177 : 0, y)
  }
}

const shoal = circuit(11.62, 11.25, 2.42, 1.74, -1.09, 13.65, -.67)
export function fishRoute(i) {
  const row = Math.floor(i/3), col = i%3 - 1
  return t => {
    const lag = .956*row + .216*Math.abs(col) + .036*sin(1.73*t+i)
    const lane = .402*col + .109*sin(t*1.44 - row*.49) + .041*cos(2.4*t+i)
    return shoal(t - lag, lane, .012 + .033*sin(t*2.79+i*1.69))
  }
}

const reef = circuit(-4.47, -11.41, 2.36, 1.359, -.78, 21.6, .28)
export function rayRoute(i) {
  return t => reef(t - 2.64*i, (i%2 ? -.327 : .29), .012 + .017*sin(t*1.63+i))
}
