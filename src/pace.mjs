// Keeps the map smooth on slower devices. Detail steps down when frames stay
// slow and never steps back up, so the picture does not flicker between levels.
export const levels=[
 {scale:1,samples:4,shadow:55,map:1536},
 {scale:.72,samples:2,shadow:130,map:1536},
 {scale:.5,samples:0,shadow:300,map:1024},
 {scale:.34,samples:0,shadow:1200,map:1024},
 {scale:.2,samples:0,shadow:4000,map:512}
]
// Everything here is measured in milliseconds rather than frames, so a very
// slow device reaches a comfortable level in seconds, not half a minute.
export function makePace({start=0,limit=31,window=750,settle=400,strikes=2}={}){
 let level=start,total=0,count=0,skip=settle,slow=0
 const rest=()=>{skip=settle;total=count=slow=0}
 return {
  get level(){return level},
  get now(){return levels[level]},
  // Feed the time between frames in milliseconds. Returns true when detail drops.
  sample(ms){
   if(ms>2500||ms<=0){rest();return false} // tab switch or stall
   if(skip>0){skip-=ms;return false}
   total+=ms;count++
   if(total<window||count<3)return false
   const mean=total/count;total=count=0
   slow=mean>limit?slow+1:0 // one busy moment is not enough
   if(slow<strikes||level===levels.length-1)return false
   level++;rest();return true
  }
 }
}
