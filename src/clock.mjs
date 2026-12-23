// One clock for the whole map. Everything that moves is placed from `time`, in
// real seconds, so a fast phone, a slow laptop and a 144 Hz monitor all show
// the same motion at the same speed. Only the number of drawn frames differs.
export function makeClock(now=0){
 let last=now
 return {
  time:0,step:0,
  // Screens above about 105 Hz would repeat work nobody can see, so rest between frames.
  early(now){return now-last<9.4},
  // Returns the milliseconds since the last drawn frame. A step is never cut
  // short on a slow device; only a stall of over a second is.
  tick(now,paused=false){
   const ms=Math.max(0,now-last);last=now
   this.step=Math.min(ms,1000)/1000
   if(!paused)this.time+=this.step
   return ms
  },
  // Call when a hidden tab comes back, so the map carries on where it stopped.
  resume(now){last=now}
 }
}
// How far a glide gets toward its target in `step` seconds. Two half steps land
// exactly where one whole step does.
export const ease=(rate,step)=>1-Math.exp(-rate*step)
