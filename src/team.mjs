import { shapeNames, figureGeometry } from './figure-forms.mjs'
import * as T from 'three'
import placements from './placements.json' with { type: 'json' }

// One wardrobe entry per drawing, in order of first appearance on the map.
// Name, complexion palette, hair color and cut, top, trousers, details, action.
const wardrobe = [
 ['Sidney Allison',1,'967151','sweep','335769','394152','plaid specs','pocket'],
 ['Ankit Basak',4,'221d22','crop','5778a1','374356','jacket specs moustache','pocket'],
 ['Jim Kaminski',2,'392a26','waves','3e4146','606d7c','shorts beard','hip'],
 ['Miguel Franco Rodriguez',3,'201c22','crop','74787b','25232c','jacket cuffs','pocket'],
 ['Benoit Desbiolles',1,'38221e','crop','862f3b','c99465','hood specs beard cuffs','tool'],
 ['Feng Shan',1,'161724','crop','41749c','495368','jacket shorts','hip'],
 ['Max Reynolds',0,'695250','crop','617f70','363239','jacket cuffs','cradle'],
 ['Manny Guzman',2,'191920','waves','4c673e','242329','specs jacket','lapel'],
 ['Kasey Tenggren',1,'9d5937','fringe','327354','78a5cc','dogs','peace'],
 ['Ameerah Schmidt',1,'483535','bob','50744e','282831','jacket specs','pocket'],
 ['Sergio Triana',3,'15141c','waves','88898b','41616e','','pocket'],
 ['Island guide',4,'382337','puff','008893','1a4662','lanyard yellowcap','wave'],
 ['Adam Rubin',2,'613e2d','waves','a69f9b','323243','beard','wave'],
 ['Trent Campos',2,'4b2e27','part','324880','1d1d25','','relaxed'],
 ['Daniela Russo',1,'d3ac7c','bob','c8a97e','27272b','jacket','flower'],
 ['Constantine Tzouanas',0,'654b40','sweep','b8d6e0','d4b48b','jacket specs shorts cuffs','relaxed'],
 ['Tracy Leidan Chen',1,'27232c','layer','fffaf2','98b9cb','specs','hip'],
 ['Bokai Zhu',2,'201c22','tuft','1d3452','2e3137','hood shoulderCat','pocket'],
 ['Maïsha Kasole',5,'231920','puff','24242b','466397','overalls specs','wave'],
 ['Hyery Yoo',1,'402522','bob','787e78','29262a','collar','hip'],
 ['Karla Manzanares',2,'50302a','long','222331','d93142','shorts watch','soda'],
 ['Zoë Steier',1,'62392d','wavesLong','41b5e7','495e7b','shorts dog','hip'],
 ['Tammy Lan',0,'17151b','bun','408dd2','20202a','jacket tote specs skirt shiba','purse'],
 ['Evelyn Yuzhou Tong',1,'1c1922','long','e0ecf0','25242b','cat cuffs','bread'],
 ['Mark Godek',0,'39271f','part','1e2842','aebdc5','beard collar','relaxed'],
 ['Ananeah Nevil',4,'281915','long','775331','45769c','jacket cropTop hound goose hoops','mic'],
 ['Sonny Young',2,'16151a','crop','272d4a','434e5c','shorts','hip'],
 ['Evie Zhang',0,'191620','wavesLong','b1afb3','29272b','','pocket'],
 ['Sophia Chen',1,'1d1921','wavesLong','6aa3e6','1b2129','stripes phones track','hip'],
 ['Jasmin Joseph-Chazan',3,'17151c','curls','fff0df','4e7390','shorts boots','point'],
 ['James Bole Pan',1,'141723','part','414f6a','678eaa','jacket','pocket'],
 ['Tyler Dao',2,'191921','crop','fcfaf3','72a1c1','specs pendant','hip'],
 ['Nancy Tran',1,'24171c','long','25222a','41485a','jacket sun boots','relaxed'],
 ['Elliot Zaleznik',0,'c48d4d','bob','547174','68899f','specs jacket pinstripe collie tabby','hip'],
 ['Jeff Gahan',1,'311e1e','bob','1e3a50','477da9','jacket beard headphones','racket'],
 ['Bokai Zhu',2,'201c22','tuft','1d3452','2e3137','hood shoulderCat board goggles boots','crouch'],
 ['Evelyn Yuzhou Tong',1,'191822','long','d65786','695460','hood board muffs boots','bread'],
 ['Tyler Dao',2,'191921','crop','fcfaf3','72a1c1','specs pendant shorts','run']
]
// Portrait proportions traced by eye. Alternate poses use the same face.
const likeness=[
 // head width, height, eye spacing, smile width, shoulder width, part direction
 [95,102,91,89,99,-1],[99,101,94,114,95,1],[94,105,100,115,108,-1],[99,101,98,119,108,1],
 [94,108,95,119,97,1],[94,97,101,94,106,-1],[96,103,94,104,97,-1],[102,97,99,119,99,1],
 [98,100,100,117,98,1],[94,105,97,86,92,-1],[101,98,100,93,109,-1],[100,100,100,112,100,1],
 [94,104,96,102,103,-1],[97,100,103,118,108,1],[94,105,102,118,94,1],[93,105,92,95,97,1],
 [96,101,101,82,95,1],[100,98,101,96,104,-1],[96,102,99,107,95,1],[92,105,101,97,92,-1],
 [97,101,99,111,94,1],[95,103,98,119,97,-1],[97,101,94,113,89,1],[93,104,99,109,92,-1],
 [95,105,100,112,109,1],[91,107,103,115,96,1],[101,96,98,115,108,1],[92,104,100,86,94,-1],
 [92,106,101,94,93,1],[99,102,98,118,93,1],[94,102,99,91,96,1],[98,99,98,119,101,1],
 [94,103,100,117,94,-1],[96,104,99,103,98,1],[95,105,96,112,104,-1]
]
const skin=['ffe0cc','ffcba8','efac83','c6845d','945139','70391e']
const {PI,sin,cos}=Math
const ink='242235',snow='fffaf1',red='bb293b',brass='ffc058'
const color=hex=>new T.Color('#'+hex)
const tint=(hex,n)=>color(hex).multiplyScalar(n).getHexString()
const vec=(...p)=>new T.Vector3(...p)
const up=vec(0,1,0)
const node=(parent,x=0,y=0,z=0)=>{
 const g=new T.Object3D()
 g.position.set(x,y,z)
 parent?.add(g)
 return g
}
function makePerson([id,x,z,y,facing],zone,slot){
 const [name,t,hair,cut,shirt,pants,details,pose]=wardrobe[id]
 const features=new Set(details.split(' '))
 const has=k=>features.has(k)
 const identity=({35:17,36:23,37:31})[id]??id
 const [width,length,spacing,smileWidth,shoulders,partSide]=likeness[identity]
 const face=skin[t], shadow=tint(face,.7), locks=tint(hair,1.56)
 const jacket=has('jacket')||has('plaid'), inner=has('plaid')||id===22?ink:snow
 const height=.258+.012*sin(id*5.13)
 const root=node(),pieces=[],motions=[]
 // Keep each primitive in joint space and submit its final matrix to a shared batch.
 function part(g,kind,c,x,y,z,w,h,d,a=0,b=0,r=0,fine=false){
  const m=new T.Matrix4().compose(vec(x,y,z),new T.Quaternion().setFromEuler(new T.Euler(a,b,r)),vec(w,h,d))
  pieces.push({g,kind,c:color(c),m,fine})
 }
 const oval=(g,c,...p)=>part(g,'oval',c,...p)
 const detail=(g,c,...p)=>part(g,'detail',c,...p)
 const box=(g,c,...p)=>part(g,'box',c,...p)
 const ring=(g,c,x,y,z,w,h=w)=>part(g,'ring',c,x,y,z,w,h,w)
 function line(g,c,p,q,r,fine=false){
  const a=vec(...p),b=vec(...q),dir=b.clone().sub(a)
  const m=new T.Matrix4().compose(a.lerp(b,.5),new T.Quaternion().setFromUnitVectors(up,dir.clone().normalize()),vec(r,dir.length(),r))
  pieces.push({g,kind:'tube',c:color(c),m,fine})
 }
 const petSide=has('dogs')||has('dog')||has('shiba')||has('cat')||has('hound')||has('collie')||has('shoulderCat')||pose==='cradle'?-1:0
 const glanceAt=t=>Math.pow(.5+.5*cos(t*.944+slot*.74),5)
 const hip=node(root,0,.777,0),chest=node(hip),head=node(chest,0,.805,0)
 const nod=node(head,0,-.026,0)
 head.scale.set(width*.00932,length*.00926,.943)
 const legs=[],arms=[],eyes=[],brows=[]
 const form=(g,kind,c,w=1,h=1,d=1)=>part(g,kind,c,0,0,0,w,h,d)
 const run=pose==='run',crouch=pose==='crouch',board=has('board')
 // Arc-length sampling keeps the runner's cadence constant through the bends.
 const circuit=run?new T.EllipseCurve(-2.8,-.09,.57,.18,0,PI*2,false,-1):null
 const boot=has('boots'),short=has('shorts')
 const shoe=id===20?red:boot||[0,2,3,4,9,10,13,17,19,22,24,26,27,28,34].includes(id)?ink:'ecedf1'
 for(const side of [-1,1]){
  const thigh=node(hip,.089*side,0,0),knee=node(thigh,0,-.343,0),foot=node(knee,0,-.34,0)
  legs.push({thigh,knee,foot,side})
  const lower=short?face:pants
  form(thigh,short?'shorts':'thigh',pants)
  if(short)line(thigh,face,[0,-.265,0],[0,-.348,0],.054)
  oval(knee,lower,0,0,0,short?.059:.073,.064,short?.06:.074)
  form(knee,short?'calf':'trouser',lower)
  if(!short){
   line(knee,tint(pants,.83),[0,-.292,0],[0,-.308,0],.073,true)
   line(thigh,tint(pants,1.28),[side*.084,-.083,.036],[side*.072,-.241,.036],.004,true)
  }else line(thigh,tint(pants,1.21),[0,-.26,0],[0,-.268,0],.092,true)
  if(has('track'))for(let q of [thigh,knee])line(q,snow,[side*(q===thigh?.086:.072),0,0],[side*(q===thigh?.086:.072),-.32,0],.006,true)
  if(short||boot)line(knee,boot?ink:snow,[0,-.219,0],[0,-.34,0],.06)
  form(foot,'shoe',shoe)
  form(foot,'sole',boot?'393744':'ebe2d6')
  if(boot)line(knee,'3e3b4b',[0,-.22,0],[0,-.244,0],.071)
  for(let j=0;j<3;j++){
   const y=.046-j*.013,z=.052+j*.023
   for(let d of [-1,1])line(foot,boot?'ac9c7a':shoe===ink?snow:'92a4b4',[-.04,y+d*.006,z-d*.009],[.04,y-d*.006,z+d*.009],.005,true)
  }
 }
 if(board){
  oval(root,'212434',0,.006,0,.548,.032,.155)
  for(let d of [-1,1]){
   oval(root,'333548',d*.471,.026,0,.115,.025,.122,0,0,d*.27)
   box(root,'4b4d65',d*.193,.055,0,.16,.056,.195)
  }
 }
 oval(hip,pants,0,.005,0,.18,.114,.119)
 if(has('skirt'))part(hip,'skirt',pants,0,-.267,0,.24,.644,.165)
 // Torso, shirt panels and folded collars.
 const fit=shoulders*.01
 form(chest,'shirt',shirt,fit,1,1)
 line(chest,shadow,[0,.458,0],[0,.616,0],.081)
 oval(chest,has('hood')?tint(shirt,.6):shadow,0,.515,.054,.079,.047,.059)
 if(!jacket&&!has('hood')){
  oval(chest,tint(shirt,.69),0,.514,.053,.101,.039,.069)
  oval(chest,face,0,.532,.05,.079,.039,.069)
 }
 if(has('collar'))for(let d of [-1,1]){
  box(chest,tint(shirt,1.28),.058*d,.477,.113,.068,.095,.018,.36,0,d*.51)
  for(let j=0;j<3;j++)detail(chest,tint(shirt,.62),0,.342+j*.046,.14,.007,.007,.007)
 }
 for(let d of [-1,1]){
  line(chest,tint(shirt,.86),[d*.165*fit,.121,.069],[d*.106*fit,.083,.113],.005,true)
  line(chest,tint(shirt,1.17),[d*.151*fit,.151,.075],[d*.113*fit,.116,.112],.004,true)
 }
 if(jacket){
  box(chest,inner,0,.264,.132,.171,.428,.029)
  oval(chest,inner,0,.453,.107,.089,.057,.041)
  for(let d of [-1,1])line(chest,tint(inner,.69),[0,.432,.152],[.063*d,.484,.137],.005,true)
  for(let d of [-1,1]){
   oval(chest,shirt,.132*d,.278,.093,.066,.258,.057,0,0,-d*.045)
   box(chest,tint(shirt,1.34),d*.092,.424,.145,.036,.193,.026,0,0,-d*.31)
   if(id===32||id===14)box(chest,tint(shirt,1.26),.139*d,.383,.139,.067,.187,.025,.13,0,-d*.44)
   if(has('plaid'))for(let j=0;j<5;j++)box(chest,'24334b',d*.137,.118+j*.073,.151,.094,.009,.005)
   if(has('plaid')||has('pinstripe'))for(let i=0;i<4;i++)box(chest,tint(shirt,.59),d*(.086+i*.023),.274,.148,.006,.418,.006)
  }
  for(let j=0;j<4;j++)detail(chest,'dacabb',.095,.125+j*.073,.157,.008,.008,.008)
 }
 if(has('stripes'))for(let i=0;i<6;i++)oval(chest,'d1eeff',0,.083+i*.072,0,.193,.012,.142)
 if(has('hood')){
  oval(chest,shirt,0,.494,-.101,.239,.114,.121)
  for(let d of [-1,1])line(chest,'ead6be',[d*.032,.49,.09],[d*.044,.317,.163],.006,true)
  box(chest,tint(shirt,.82),0,.176,.129,.21,.108,.017)
 }
 if(has('overalls')){
  box(chest,pants,0,.199,.126,.302,.291,.047)
  for(let d of [-1,1]){
   line(chest,pants,[d*.112,.276,.146],[d*.14,.523,.036],.024)
   detail(chest,brass,d*.112,.318,.159,.016,.016,.011)
  }
  box(chest,'96bfd7',0,.265,.152,.093,.028,.008)
 }
 if(has('pendant')||has('lanyard')){
  for(let d of [-1,1])line(chest,ink,[d*.094,.519,.065],[d*.057,.447,.137],.006,true)
  for(let d of [-1,1])line(chest,ink,[d*.057,.447,.137],[0,.343,.164],.006,true)
  if(has('lanyard'))box(chest,snow,0,.28,.168,.104,.12,.017)
  oval(chest,'2ca5a0',0,.341,.168,.028,.037,.013)
 }
 if(has('tote')){
  box(chest,'ba8050',-.237,.139,-.032,.151,.24,.12)
  line(chest,'976737',[-.205,.22,.094],[-.17,.519,.02],.014)
 }
 // Rounded cheeks, separate eyelids and layered, sculpted hair.
 form(head,'face',face)
 const frameColor=[15,18,31,33].includes(identity)?'835938':'302637'
 for(let d of [-1,1]){
  oval(head,face,d*.225,-.044,0,.043,.064,.041)
  detail(head,shadow,d*.239,-.047,.03,.018,.032,.014)
  if(has('hoops'))ring(head,brass,d*.245,-.121,.028,.031,.055)
  const eye=node(nod,d*.089*spacing*.01,-.011,.201)
  eyes.push(eye)
  eye.rotation.y=d*.36
  const gaze=node(eye)
  oval(eye,'fff5df',0,0,-.002,.035,.029,.011)
  oval(gaze,ink,0,0,.006,.023,.028,.011)
  detail(gaze,'754332',0,-.008,.011,.018,.016,.007)
  detail(gaze,ink,0,.003,.015,.015,.018,.006)
  detail(gaze,snow,-.007,.012,.02,.008,.008,.004)
  detail(gaze,'fff2bd',.009,-.009,.018,.003,.003,.003)
  const brow=node(nod,d*.089,.054,.201)
  brows.push(brow)
  brow.rotation.y=d*.36
  detail(brow,hair,0,0,0,.049,has('beard')?.013:.01,.009,0,0,-d*.12)
  detail(brow,hair,d*.039,-.008,0,.018,.006,.007,0,0,-d*.41)
  if(has('specs')){
   const square=[0,1,4,7,15,33].includes(identity)
   part(nod,square?'frames':'ring',frameColor,.09*d,-.009,.235,.076,square?.052:.065,.061)
   line(nod,frameColor,[.165*d,0,.233],[.237*d,0,.025],.007)
   detail(nod,'c7b59e',d*.158,.011,.243,.005,.005,.004)
  }
 }
 if(has('specs'))line(nod,frameColor,[-.018,0,.24],[.018,0,.24],.008)
 oval(nod,face,0,-.054,.217,.021,.029,.026)
 detail(nod,shadow,.004,-.077,.225,.014,.006,.007)
 if(has('beard')){
  oval(head,hair,0,-.179,.061,.18,.096,.139)
  for(let d of [-1,1])oval(head,hair,.162*d,-.116,.087,.052,.116,.06,.12,0,-d*.47)
 }
 if(has('moustache')||has('beard'))for(let d of [-1,1])oval(nod,hair,d*.034,-.095,.214,.046,.016,.015,0,0,-d*.203)
 const mouth=node(nod,0,-.127,0)
 const grin=smileWidth>=109
 mouth.scale.x=smileWidth/100
 const lip=k=>[k*.013,.00126*k*k,.207-.00059*k*k]
 if(!grin)for(let j=-4;j<4;j++)line(mouth,'773238',lip(j),lip(j+1),.006,true)
 if(grin){
  for(let j=-4;j<4;j++){
   const smile=k=>[k*.012,.0012*k*k,.207-.00049*k*k]
   const radius=.005+.0085*(1-((j+.5)/4)**2)
   line(mouth,'833137',smile(j),smile(j+1),radius,true)
   if(j>-4&&j<3){
    const teeth=k=>[k*.012,.003+.00091*k*k,.218-.00068*k*k]
    line(mouth,'fff8eb',teeth(j),teeth(j+1),.005,true)
   }
  }
 }
 oval(head,hair,0,.138,-.048,.26,.182,.245)
 oval(head,hair,0,.013,-.115,.25,.218,.147)
 const long=['long','bob','layer','fringe','wavesLong','curls'].includes(cut)
 if(long){
  const length=cut==='bob'?(id===14?.288:.341):cut==='curls'?.295:id===32?.538:.454
  oval(head,hair,0,-.166,-.137,.275,length,.134)
  for(let d of [-1,1])for(let j=0;j<4;j++){
   const side=node(head,d*(.206+j*.011),.121,-.09+j*.056)
   const h=length*(.76+.12*sin(j+d))
   part(side,'lock',j===2?locks:hair,0,-h,0,.072,h+.096,.08,-.053,d<0?PI:0,d*(.02+j*.019))
   if(cut==='wavesLong'||cut==='layer'||cut==='fringe')oval(side,hair,d*.041,-h*1.76,.024,.065,h*.4,.068,0,0,-d*.34)
   motions.push(t=>{side.rotation.z=.046*sin(t*1.95+d+j*.18);side.rotation.x=.062*cos(t*1.4+j*.06)})
  }
 }
 if(cut==='bun'){
  oval(head,'912a40',.04,.296,0,.102,.056,.096)
  oval(head,hair,.066,.361,-.022,.136,.12,.122)
 }
 if(cut==='curls'||cut==='puff'||cut==='waves'||cut==='tuft'){
  const r=cut==='curls'?.097:cut==='puff'?.079:.058
  for(let j=0;j<(cut==='curls'?40:19);j++){
   const a=j*2.4,v=j/39
   oval(head,j%5?hair:locks,.235*cos(a),.211-.65*v*(.56-sin(a)*.47),.18*sin(a)-.024,r,r*1.17,r)
  }
 }
 if(cut==='curls'||cut==='wavesLong'){
  for(let d of [-1,1])for(let j=0;j<12;j++){
   const r=cut==='curls'?.096:.054
   oval(head,j%3?hair:locks,d*(.256+.028*cos(3.4*j)),.172-.046*j,.054+.081*cos(4*j),r,1.32*r,r)
  }
 }
 // Alternate a swept fringe, a parted crown, long side locks and curls.
 const parted=long&&cut!=='fringe'||cut==='part'||cut==='bun'
 const curls=cut==='puff'||cut==='curls'
 if(!curls){
  const bangs=cut==='fringe'
  for(let j=0;j<9;j++){
   const u=(j-4)*.25, side=parted?Math.sign(u+.16*partSide):partSide
   const h=bangs?.122:parted?.134:cut==='waves'||cut==='sweep'?.133:.099
   const slope=parted?.097:.042
   const y=(bangs?.184:parted?.249:.196)-slope*u*u+.014*cos(j*.82+identity)
   const z=.159-.094*u*u
   const lean=bangs?.124*partSide:parted?side*(1.07-.68*Math.abs(u)):side*(.85+.24*sin(j*.9))
   const x=u*(parted?.189:.17)
   const streak=tint(hair,j%4===1?1.39:1+.135*cos(j*2.4))
   part(head,'lock',streak,x,y,z,.068,h,.079,-.03,side<0?PI:0,lean)
   if(j===2||j===4||j===6)part(head,'lock',tint(streak,1.55),x,y+.016,z+.074,.006,h*.48,.009,0,side<0?PI:0,lean,true)
  }
  if(parted)for(let d of [-1,1]){
   part(head,'lock',hair,.193*d,.09,.093,.057,.163,.066,-.088,d<0?PI:0,d*.294)
   part(head,'lock',locks,.199*d,.094,.137,.009,.084,.011,-.031,d<0?PI:0,d*.35,true)
  }
 }
 if(has('yellowcap')){
  oval(head,brass,0,.21,0,.277,.149,.26)
  oval(head,brass,0,.172,.239,.219,.019,.173)
 }
 if(has('sun')||has('goggles')){
  for(let d of [-1,1])oval(head,'28425b',d*.089,.206,.228,.104,.062,.02)
  box(head,'56bbcc',0,.221,.247,.286,.016,.015)
 }
 if(has('muffs')||has('headphones')){
  const g=has('muffs')?head:chest
  for(let d of [-1,1])oval(g,has('muffs')?'fff2ed':'9ca2b9',d*(g===head?.277:.142),g===head?0:.504,g===head?0:.132,.071,.092,.074)
  if(g===head)ring(g,'ffe7ed',0,.048,-.082,.288,.289)
 }

 // Joint rotations are local to the upper arm. Hands and props follow the wrist.
 for(const d of [-1,1]){
  const shoulder=node(chest,d*.184*fit,.456,0),elbow=node(shoulder,0,-.261,0),hand=node(elbow,0,-.237,0)
  arms.push({d,shoulder,elbow,hand})
  const sleeves=jacket||has('hood')||[8,16,22,23,28,33].includes(id)
  const bare=has('cuffs')||!sleeves
  form(shoulder,'sleeve',shirt,1,sleeves?1:.589,1)
  if(!sleeves)line(shoulder,tint(shirt,.85),[0,-.133,0],[0,-.148,0],.071,true)
  if(!sleeves)line(shoulder,face,[0,-.15,0],[0,-.264,0],.053)
  oval(elbow,sleeves?shirt:face,0,0,0,sleeves?.068:.055,.069,.059)
  form(elbow,'forearm',bare?face:shirt,bare?1:1.35,1,bare?1:1.35)
  if(!bare)line(elbow,tint(shirt,.88),[0,-.199,0],[0,-.23,0],.061)
  if(has('cuffs'))line(elbow,tint(shirt,1.25),[0,-.004,0],[0,-.081,0],.071)
  if(has('stripes'))for(const a of [shoulder,elbow])for(let k=1;k<4;k++)line(a,snow,[0,-k*.067,0],[0,-k*.067-.011,0],a===elbow?.063:.071,true)
  if(has('watch')&&d===1){
   line(elbow,ink,[0,-.18,0],[0,-.214,0],.054)
   detail(elbow,brass,0,-.197,.051,.023,.025,.01)
   detail(elbow,snow,0,-.197,.059,.018,.02,.006)
  }
  const glove=board?'37333f':face
  oval(hand,glove,0,-.032,0,.055,.079,.055)
  detail(hand,glove,-d*.044,-.025,.026,.024,.046,.025)
  if(d===1&&has('phones')){
   ring(hand,red,0,-.135,0,.104,.121)
   for(let sign of [-1,1])oval(hand,red,.082*sign,-.212,0,.052,.075,.062)
  }
  if(d===1&&pose==='purse')box(hand,red,0,-.104,.016,.122,.17,.078)
  const prop=node(hand)
  if(d===-1&&['soda','peace','mic','bread','tool','flower','racket'].includes(pose)){
   motions.push(()=>prop.quaternion.copy(shoulder.quaternion).multiply(elbow.quaternion).invert())
   if(pose==='soda'||pose==='peace'){
    line(prop,pose==='soda'?'2c9cbc':'e9ddc4',[-.025,-.082,.04],[-.025,.11,.04],.059)
    line(prop,snow,[-.025,.102,.04],[-.025,.127,.04],.067)
    line(prop,'31969b',[-.025,.116,.04],[-.059,.21,.04],.009)
   }
   if(pose==='mic'){
    line(prop,ink,[0,-.058,0],[.044,.147,0],.025)
    oval(prop,'363747',.044,.149,0,.054,.059,.054)
   }
   if(pose==='bread')for(let j=-1;j<=1;j++)oval(prop,j?'bc6936':'e39a4f',j*.063,.083-.014*j*j,0,.067,.055,.046,0,0,-j*.44)
   if(pose==='flower'){
    line(prop,'489157',[0,-.025,0],[-.066,.178,0],.009)
    for(let j=0;j<6;j++)oval(prop,'ee558c',-.066+.045*cos(j*1.047),.178+.045*sin(j*1.047),0,.033,.032,.019)
    oval(prop,brass,-.066,.178,.018,.023,.023,.02)
   }
   if(pose==='tool'){
    line(prop,'6e7280',[-.05,-.09,0],[.093,.233,0],.025)
    for(let j=0;j<2;j++)box(prop,'858a91',.047+j*.028,.169+j*.063,0,.173,.033,.05,0,0,-.403)
   }
   if(pose==='racket'){
    prop.rotation.order='XYZ'
    const bat=node(prop)
    bat.rotation.z=.43
    line(bat,'614233',[0,-.086,0],[0,.23,0],.022)
    ring(bat,'274a31',0,.396,0,.137,.18)
    for(let j=-3;j<=3;j++){
     const r=Math.sqrt(1-(j*.234)**2)
     line(bat,'7d926e',[j*.032,.396-r*.172,0],[j*.032,.396+r*.172,0],.004,true)
     line(bat,'7d926e',[-r*.133,.396+j*.042,0],[r*.133,.396+j*.042,0],.004,true)
    }
   }
  }
  if(pose==='wave'&&d===-1){
   for(let k=-2;k<=2;k++)line(hand,face,[k*.014,-.059,0],[k*.025,-.151+.008*k*k,0],.012)
  }
  if((pose==='point'&&d===-1)||(pose==='peace'&&d===1)){
   for(let k=0;k<(pose==='point'?1:2);k++)line(hand,face,[0,-.07,0],[(k-.5)*.077,-.178,0],.015)
  }
 }
 function pet(parent,x,y,z,s,fur,patch,cat=false,held=false){
  const g=node(parent,x,y,z)
  g.scale.setScalar(s)
  g.rotation.y=x<0?.54:-.56
  const h=node(g,0,.315,.123),tail=node(g,0,.183,-.167)
  oval(g,fur,0,.168,0,.103,.114,.221)
  oval(g,patch,0,.191,.134,.089,.109,.094)
  oval(h,fur,0,0,0,.14,.125,.123)
  oval(h,patch,0,-.038,.087,.093,.072,.083)
  for(let d of [-1,1]){
   if(cat||id===22||id===8){
    part(h,'tip',fur,d*.083,.102,0,.059,.128,.059,0,0,-d*.204)
    part(h,'tip','df9c98',d*.084,.104,.024,.034,.092,.038,0,0,-d*.204)
   }else oval(h,tint(fur,.46),d*.125,0,0,.051,.109,.063,0,0,d*.34)
   oval(h,ink,d*.056,.009,.119,.016,.023,.016)
   detail(h,snow,d*.056,.017,.134,.006,.007,.005)
   for(let side of [-1,1]){
    line(g,side>0?patch:fur,[d*.065,.179,side*.114],[d*.07,.029,side*.141],.032)
    oval(g,patch,d*.07,.027,side*.141,.039,.03,.049)
   }
  }
  oval(h,cat?'b97375':ink,0,-.022,.166,.027,.021,.017)
  if(!cat)oval(h,'e77576',0,-.093,.144,.032,.046,.019)
  line(tail,fur,[0,0,0],[0,.126,-.139],.029)
  oval(tail,patch,0,.14,-.146,.033,.049,.039)
  if(!held)oval(g,'493d43',0,.004,0,.134,.005,.231)
  motions.push(t=>{
   tail.rotation.y=sin(t*(cat?2.4:6.5)+x*8)*.74
   h.rotation.y=.424*sin(t*1.29+z*8)
   h.rotation.z=.162*cos(t*2.13+x*7)
   const greet=glanceAt(t)
   h.rotation.x=.087*sin(2*t)-.46*greet
   h.rotation.y+=(x<0?.56:-.56)*greet
  })
 }
 if(has('dogs')){
  pet(root,-.351,0,.053,1.42,'383443',snow)
  pet(root,.245,0,.32,1.29,'242430','534e52')
 }
 if(has('dog'))pet(root,-.322,0,.09,1.42,'a26437','dfad70')
 if(has('shiba'))pet(root,-.371,0,.152,1.04,'da9648',snow)
 if(has('cat'))pet(root,-.318,0,.181,.95,'d8d0c4',snow,true)
 if(has('tabby'))pet(root,.328,0,.055,.994,'73706c','aca090',true)
 if(has('collie'))pet(root,-.39,0,.124,1.32,'3f3740','f1e5d5')
 if(has('hound'))pet(root,-.384,0,.106,1.54,'ebd4b8',snow)
 if(has('goose')){
  const bird=node(root,.284,0,.238),neck=node(bird,0,.15,.053)
  oval(bird,snow,0,.13,0,.085,.088,.15)
  line(neck,snow,[0,0,0],[0,.164,0],.035)
  oval(neck,snow,0,.168,.01,.06,.059,.058)
  oval(neck,'ed9226',0,.154,.075,.041,.017,.061)
  for(let d of [-1,1]){
   oval(neck,ink,d*.04,.178,.055,.009,.011,.009)
   line(bird,'ed9226',[d*.035,.125,0],[d*.035,.015,0],.009)
   oval(bird,'ed9226',d*.035,.013,.022,.024,.01,.045)
  }
  motions.push(t=>neck.rotation.y=.7*sin(t*2))
 }
 if(has('shoulderCat'))pet(chest,-.241,.444,-.037,.797,'594f51',snow,true,true)
 if(pose==='cradle')pet(chest,-.074,.183,.231,1,'39333c',snow,true,true)
 function animate(time,portrait){
  const a=time*(1.68+.17*cos(id*4))+id*1.81+slot*.6
  const beat=time*8.31+zone, breath=sin(a), gesture=.5+.5*sin(.81*a)
  root.position.set(x,y,z)
  root.rotation.set(0,facing,0)
  root.scale.setScalar(height)
  if(run&&!portrait){
   const phase=time*8.31/(12*PI)%1
   const v=circuit.getPointAt(phase),dir=circuit.getTangentAt(phase)
   root.position.set(v.x,y,v.y)
   root.rotation.y=Math.atan2(dir.x,dir.y)
  }
  if(board&&!portrait){
   // Follow the same snow surface as drift() in scene.js, balancing on the edge.
   const v=crouch?.65:.32, u=(crouch?-.23:.16)+.081*sin(a*.78)
   const fall=.31+1.11*v+.06*sin(v*7)
   const snowY=.44+fall*Math.sqrt(1-u*u)+.066*(1-u*u)*sin(14*u+8*v)*cos(13*v)
   root.position.set(-.79+2.49*v+.114*sin(5*v)+u*(1.39+.21*cos(7*v)),.49+.85*(snowY-.49)+.013,-1.26-3.56*v+.393*u)
   root.rotation.set(.102+.062*breath,facing+.11*breath,.15+.103*sin(a*.78),'YXZ')
  }
  const bend=crouch?.851+.062*breath:board?.32+.088*breath:0
  hip.position.y=run?.759+.039*cos(beat*2):.777+.003*breath+(board?.048-.686*(1-cos(bend)):0)
  const glance=glanceAt(time+id)
  const still=!run&&!board&&pose!=='point'
  const weight=still?.026*Math.tanh(1.4*sin(.37*a+identity)):0
  hip.position.x=weight
  chest.rotation.set(run?.226+.026*cos(2*beat):crouch?.385:.016*breath+.042*glance*Math.abs(petSide),
    run?.185*cos(beat):.099*sin(a*.63)+petSide*.098*glance,
    board?.123*sin(a*.84):.025*cos(a*.87)+weight*1.24)
  chest.scale.y=1+.012*breath
  const nodAmount=pose==='wave'?.114*sin(3*a)*glance:0
  const glanceDown=petSide?(has('shoulderCat')?.118:.338)*glance:0
  head.rotation.set(run?-.148:crouch?-.24:-.048+.046*sin(1.27*a)+nodAmount+glanceDown,
   run?-.132*cos(beat):.144*sin(.68*a+.65)+petSide*.473*glance,
   .045*cos(.74*a)+petSide*.094*glance)
  const blink=Math.pow(Math.max(0,cos(a*.96+.26*sin(.83*a))),138)
  for(const eye of eyes){
   eye.scale.y=1-.955*blink
   eye.children[0].position.x=.006*Math.tanh(3.4*sin(a*.69+identity))
  }
  for(const brow of brows)brow.position.y=.054+.007*cos(1.14*a)
  mouth.scale.y=1+.152*sin(a*.91)
  for(const {thigh,knee,foot,side:d} of legs){
   const lifted=pose==='point'&&d===1
   thigh.rotation.x=run?-.27+d*.77*sin(beat):lifted?-.32:-bend
   knee.rotation.x=run?.691+.615*cos(beat-.89+(d<0?PI:0)):lifted?1.42+.1*breath:2*bend
   thigh.rotation.z=d*(board?.168:.054)-weight/.682
   foot.rotation.z=-thigh.rotation.z
   foot.rotation.x=run?.176*d*cos(beat):lifted?.37:-bend
   foot.rotation.y=d*(board?.48:.155)
  }
  if(run){
   // The supporting shoe meets the ground once on each half of the stride.
   const reach=legs.map(({thigh,knee})=>.343*cos(thigh.rotation.x)+.34*cos(thigh.rotation.x+knee.rotation.x)+.097)
   hip.position.y=Math.max(...reach)+.076*sin(beat)**2
  }
  for(const {d,shoulder,elbow,hand} of arms){
   let swing=.061*sin(a+d),spread=.145,fold=-.255,turn=-d*.38
   const wave=pose==='wave'&&d===-1
   const upHand=(d===-1&&['peace','soda','mic','tool','racket','point','bread','flower'].includes(pose))||(pose==='peace'&&d===1)
   if(wave||upHand){
    swing=-.64-.12*breath
    spread=wave?1.17+.154*gesture:.61
    fold=wave?-1.89-.17*sin(a*2.13):-1.71-.196*sin(a*1.34)
    turn=wave?-.34:pose==='mic'?.532:.08
   }else if(run){
    swing=.41-.81*d*sin(beat);fold=-1.49;turn=-d*.36
   }else if(pose==='cradle'){
    swing=-.63;spread=.143;fold=-1.54;turn=-d*1.23
   }else if(pose==='lapel'&&d===-1||pose==='racket'&&d===1){
    swing=-.446;spread=.22;fold=-1.891-.093*breath;turn=-d*.622
   }else if(pose==='pocket'||pose==='relaxed'||d===1&&!board){
    spread=.491;swing=.305;fold=-.994-.058*breath;turn=-d*1.13
   }else if(board){
    spread=.692+.21*breath;swing=-.56+.122*d*breath;fold=-.436
   }
   shoulder.rotation.set(swing,0,d*spread,'ZXY')
   elbow.rotation.set(fold,turn,0,'YXZ')
   if(wave||upHand&&pose!=='mic'){
    const dir=vec(d*(wave?.8:.56),wave?-.49:-.68,.45).normalize()
    shoulder.quaternion.setFromUnitVectors(vec(0,-1,0),dir)
    const reach=vec(d*(wave?.12+.33*sin(a*2.48):pose==='racket'?.02:-.063),.892+.08*breath,wave?.274:.447+.163*breath).normalize()
    elbow.quaternion.copy(shoulder.quaternion).invert().multiply(new T.Quaternion().setFromUnitVectors(vec(0,-1,0),reach))
   }
   if(wave){
    const greeting=.19+.81*Math.pow(.5+.5*cos(.612*a),2)
    shoulder.rotateZ(.23*(1-greeting))
    hand.rotation.z=greeting*.544*sin(a*4.016)
   }else{
    hand.rotation.z=.065*breath
    if(d===-1&&['flower','soda','tool','bread','peace'].includes(pose)){
     shoulder.rotateX(-.315*glance)
     shoulder.rotateZ(.16*glance)
     head.rotation.y-=.273*glance
     head.rotation.x+=.071*glance
    }
    if(d===-1&&pose==='racket')shoulder.rotateZ(.264*sin(a*1.49))
    if(d===1&&pose==='point')shoulder.rotateZ(.184*gesture)
    if(pose==='cradle')elbow.rotateX(-.074*sin(a*1.53))
   }
  }
  for(const f of motions)f(time+id)
  root.updateMatrixWorld(true)
 }
 return {id,name,zone,slot,x,y,z,height,facing,root,head,pieces,animate}
}


// Static part transforms are shared between the map and the close-up studio.
// Batch by shape so the number of draw calls is independent of the team size.
export function makeTeam(scene,paper=null){
 const groups=placements.map((zone,i)=>zone.map((p,j)=>makePerson(p,i,j)))
 const all=groups.flat(),matrix=new T.Matrix4()
 const studio=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,40)
 const lamp=new T.DirectionalLight(0xffeed5,1.93)
 lamp.castShadow=true
 lamp.shadow.mapSize.set(1024,1024)
 Object.assign(lamp.shadow.camera,{left:-.395,right:.395,bottom:-.42,top:.42,near:1,far:9})
 lamp.shadow.normalBias=.0012
 lamp.shadow.bias=-.00027
 lamp.shadow.radius=2
 studio.add(lamp.target)
 const edge=new T.DirectionalLight(0xffdbc1,1.13)
 edge.position.set(3,1,-4)
 studio.add(new T.HemisphereLight(0xfff8eb,0xd1ddff,1.61),lamp,edge)
 const material=new T.MeshStandardMaterial({roughness:1})
 material.onBeforeCompile=shader=>{
  // The coordinates stay on the mesh as the character or camera turns.
  shader.uniforms.paperWash={value:paper}
  shader.vertexShader='varying vec3 pigmentAt;\n'+shader.vertexShader.replace('#include <begin_vertex>',`
    #include <begin_vertex>
    pigmentAt=position;
  `)
  shader.fragmentShader='varying vec3 pigmentAt; uniform sampler2D paperWash;\n'+shader.fragmentShader
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
   float key=dot(normal, normalize(vec3(-.44,.74,.54)));
   float brush=.84+.13*smoothstep(-.2,.04,key)+.078*smoothstep(.6,.66,key);
   vec2 uv=pigmentAt.xy+pigmentAt.z*vec2(.37,.64);
   float dry=texture2D(paperWash,uv*.77).r-.5;
   float wash=texture2D(paperWash,uv*vec2(.43,1.18)).g-.5;
   float light=smoothstep(.49,.61,key+dry*.23);
   outgoingLight=mix(outgoingLight,brush*diffuseColor.rgb,.30);
   outgoingLight*=1.+.124*dry+.115*wash;
   outgoingLight+=vec3(.012,.008,.004)*light;

   #include <opaque_fragment>`)
 }
 const cloth=material.clone()
 cloth.vertexColors=true
 cloth.onBeforeCompile=material.onBeforeCompile
 const kinds={
  oval:()=>new T.SphereGeometry(1,18,13),
  detail:()=>new T.SphereGeometry(1,12,8),
  tip:()=>new T.ConeGeometry(1,1,12),
  box:()=>new T.BoxGeometry(),
  skirt:()=>new T.CylinderGeometry(.75,1,1,20),
  tube:()=>new T.CylinderGeometry(1,1,1,12),
  ring:()=>new T.TorusGeometry(1,.104,7,36),
  frames:()=>{
   const points=Array.from({length:48},(_,j)=>{
    const a=j*PI/24,q=x=>Math.sign(x)*Math.abs(x)**.63
    return vec(q(sin(a)),q(cos(a)),0)
   })
   return new T.TubeGeometry(new T.CatmullRomCurve3(points,true),48,.12,7,true)
  }
 }
 function batch(target,close){
  const result={}
  const factories={...kinds}
  for(const k of shapeNames)factories[k]=()=>figureGeometry(k,close)
  if(!close){
   factories.oval=factories.detail=()=>new T.SphereGeometry(1,7,5)
   factories.frames=factories.ring=()=>new T.TorusGeometry(1,.134,4,12)
   factories.tube=()=>new T.CylinderGeometry(1,1,1,6)
  }
  for(const [k,fn] of Object.entries(factories)){
   const counts=all.map(a=>a.pieces.filter(p=>p.kind===k).length)
   const geo=fn()
   if(k==='face'&&close){
    const {position,color}=geo.attributes
    for(let v=0;v<position.count;v++){
     const x=Math.abs(position.getX(v)),y=position.getY(v)
     const blush=position.getZ(v)>.08?Math.exp(-(((x-.139)/.067)**2+((y+.08)/.046)**2)):0
     color.setXYZ(v,1+.045*blush,1-.26*blush,1-.23*blush)
    }
   }
   const mat=geo.attributes.color?cloth:material
   const mesh=new T.InstancedMesh(geo,mat,close?Math.max(...counts):counts.reduce((a,b)=>a+b,0))
   mesh.frustumCulled=false
   mesh.castShadow=mesh.receiveShadow=true
   mesh.instanceMatrix.setUsage(T.DynamicDrawUsage)
   target.add(mesh)
   result[k]=mesh
  }
  return result
 }
 const map=batch(scene,false),large=batch(studio,true)
 const runShade=new T.Mesh(new T.CircleGeometry(.103,20),new T.MeshBasicMaterial({color:0x453439,transparent:true,opacity:.29,depthWrite:false}))
 runShade.rotation.x=-PI/2
 scene.add(runShade)
 const gradient=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
  uniforms:{paperWash:{value:paper}},
  vertexShader:'varying vec2 st;void main(){st=uv;gl_Position=vec4(position.xy,1.,1.);}',
  fragmentShader:`varying vec2 st;
  uniform sampler2D paperWash;
  void main(){
   vec3 bg=mix(vec3(.55,.788,.82),vec3(.982,.936,.807),smoothstep(.09,.70,st.y));
   float d=length((st-.5)*vec2(1.14,.8));
   float grain=fract(sin(dot(floor(gl_FragCoord.xy),vec2(41.13,289.13)))*43758.54);
   float mottling=texture2D(paperWash,st*vec2(1.25,1.)).g-.5;
   float strokes=texture2D(paperWash,st*vec2(2.8,4.)).r-.5;
   float brush=mottling*.127+strokes*.086;
   bg+=brush*(.31+smoothstep(.17,.48,d));
   gl_FragColor=vec4(bg*(1.02-.151*d)+.024*(grain-.5),1.);
   #include <colorspace_fragment>
  }`,depthWrite:false
 }))
 gradient.frustumCulled=false
 gradient.renderOrder=-5
 studio.add(gradient)
 const plinth=new T.Group()
 studio.add(plinth)
 for(let i=0;i<3;i++){
  const pad=new T.Mesh(new T.CylinderGeometry(.868-i*.008,.866,.045,80),new T.MeshStandardMaterial({color:[0x317486,0xf2ae54,0xffedc4][i]}))
  pad.receiveShadow=true
  pad.position.y=-.115+i*.045
  plinth.add(pad)
 }
 const shade=new T.Mesh(new T.CircleGeometry(1,48),new T.MeshBasicMaterial({color:0x73563d,opacity:.22,transparent:true,depthWrite:false}))
 shade.scale.set(.379,.208,1);shade.rotation.x=-PI/2;shade.position.set(.044,.001,-.029)
 plinth.add(shade)

 function draw(time,selected,focus,width){
  const pools=selected?large:map
  for(const mesh of Object.values(pools))mesh.count=0
  for(const actor of selected?[selected]:all){
   const far=!selected&&(width>19||Math.hypot(focus.x-actor.x,focus.z-actor.z)>width*.78+1.8)
   actor.animate(time,!!selected)
   if(actor.id===37&&!selected)runShade.position.copy(actor.root.position).y+=.006
   for(const p of actor.pieces){
    if(!selected&&(p.fine||far&&(p.kind==='ring'||p.kind==='detail'||(p.kind==='oval'&&p.m.getMaxScaleOnAxis()<.068))))continue
    const mesh=pools[p.kind],i=mesh.count++
    matrix.multiplyMatrices(p.g.matrixWorld,p.m)
    mesh.setMatrixAt(i,matrix)
    mesh.setColorAt(i,p.c)
   }
  }
  for(const mesh of Object.values(pools)){
   mesh.instanceMatrix.needsUpdate=true
   if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true
  }

 }
 function poseCamera(actor,w,h,angle,tilt,detail=0){
  const r=actor.height
  plinth.position.set(actor.x,actor.y,actor.z)
  plinth.scale.setScalar(r)
  lamp.target.position.copy(plinth.position)
  lamp.target.position.y+=r*.8
  lamp.position.copy(lamp.target.position).add(vec(-2.2,3.8,2.7))
  const focus=vec(actor.x,actor.y+(.81-.081*tilt)*r,actor.z)
  const upper=vec().setFromMatrixPosition(actor.head.matrixWorld)
  upper.y-=.244*r
  focus.lerp(upper,detail)
  const heading=angle+actor.facing
  camera.position.copy(focus).addScaledVector(vec(sin(heading)*cos(tilt),sin(tilt),cos(heading)*cos(tilt)),5)
  camera.lookAt(focus)
  const size=r*Math.max(1.58,.963*h/w,1.18*h/Math.max(126,h-(h>580?178:122)))*(1-.39*detail)
  Object.assign(camera,{left:-size*w/h,right:size*w/h,top:size,bottom:-size})
  camera.updateProjectionMatrix()
  return 2*size*w/h
 }
 return {groups,all,draw,studio,camera,poseCamera}
}
