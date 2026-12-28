// Matches detail to the device. It steps down when frames stay slow, and steps
// back up once there is clearly time to spare. The whole map and the close-ups
// cost very different amounts, so each keeps its own level.
// A `shadow` of Infinity draws still shadows once; people and moving things
// then rely on their painted footprints.
export const levels=[
 {scale:1,samples:4,shadow:55},
 {scale:.72,samples:2,shadow:Infinity},
 {scale:.55,samples:2,shadow:Infinity},
 {scale:.38,samples:0,shadow:Infinity},
 {scale:.23,samples:0,shadow:Infinity}
]
// Everything here is measured in milliseconds rather than frames, so a very
// slow device reaches a comfortable level in seconds, not half a minute.
export function makePace({start=0,best=0,limit=31,quick=19.5,window=750,settle=400,strikes=2,patience=4000}={}){
 const fresh=()=>({level:start,wait:levels.map(()=>15000),closed:levels.map(()=>0),raised:-1e9})
 const views={}
 let view=views.whole=fresh(),clock=0,total=0,count=0,skip=settle,slow=0,fast=0
 const rest=()=>{skip=settle;total=count=slow=fast=0}
 let nap=0
 return {
  get level(){return view.level},
  get now(){return levels[view.level]},
  // Name what is on screen. Returns true when that view uses another level.
  look(name){
   const next=views[name]||=({...fresh(),level:Math.max(best,view.level)})
   if(next===view)return false
   const changed=next.level!==view.level;view=next;rest();return changed
  },
  // Feed the time between frames in milliseconds. Returns true when detail changes.
  // `front` is false while another window has the visitor's attention.
  sample(ms,front=true){
   if(ms>2500||ms<=0){rest();return false} // tab switch or stall
   // Behind another window, browsers draw about once a second to save power.
   // Frames that arrive on that beat say nothing about the device.
   if(!front&&ms>940){nap++;rest();return false}
   if(nap){nap=0;rest();return false} // back in front: the first frame is still a late one
   clock+=ms
   if(skip>0){skip-=ms;return false}
   total+=ms;count++
   if(total<window||count<3)return false
   const mean=total/count,spent=total;total=count=0
   slow=mean>limit?slow+1:0 // one busy moment is not enough
   fast=mean<quick?fast+spent:0
   if(slow>=strikes&&view.level<levels.length-1){
    // A level that failed soon after being tried is left alone for longer each time.
    if(clock-view.raised<9000){view.closed[view.level]=clock+view.wait[view.level];view.wait[view.level]*=2}
    view.level++;rest();return true
   }
   if(fast>=patience&&view.level>best&&clock>=view.closed[view.level-1]){
    view.level--;view.raised=clock;rest();return true
   }
   return false
  }
 }
}
