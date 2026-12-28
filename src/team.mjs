import {hairForms, hairGeometry, styleHair} from './portrait-hair.mjs'
import {portraitPose,marks,gestures} from './portrait-poses.mjs'
import { shapeNames, figureGeometry } from './figure-forms.mjs'
import {lighter,triangles} from './lighter.mjs'
import {makeTownsfolk} from './crowd.mjs'
import * as T from 'three'
import placements from './placements.json' with { type: 'json' }

// One wardrobe entry per drawing, in order of first appearance on the map.
// Name, hair color, top, trousers, details, action.
const wardrobe = [
 ['Sidney Allison','967151','335769','394152','plaid specs cuffs hoops','pocket'],
 ['Ankit Basak','221d22','5778a1','374356','jacket specs moustache','pocket'],
 ['Jim Kaminski','392a26','3e4146','606d7c','shorts beard','hip'],
 ['Miguel Franco Rodriguez','201c22','74787b','25232c','jacket cuffs','pocket'],
 ['Benoit Desbiolles','38221e','862f3b','c99465','hood specs beard cuffs','tool'],
 ['Feng Shan','161724','41749c','495368','jacket shorts','hip'],
 ['Max Reynolds','695250','617f70','363239','jacket cuffs','cradle'],
 ['Manny Guzman','191920','4c673e','242329','specs jacket','lapel'],
 ['Kasey Tenggren','9d5937','327354','78a5cc','dogs','peace'],
 ['Ameerah Schmidt','483535','50744e','282831','jacket specs','pocket'],
 ['Sergio Triana','15141c','88898b','41616e','','pocket'],
 ['Alex K. Shalek','2d1d19','d3d3d6','4d5260','shorts beard shades','hip'],
 ['Adam Rubin','613e2d','a69f9b','323243','beard','wave'],
 ['Trent Campos','4b2e27','324880','1d1d25','','relaxed'],
 ['Daniela Russo','d3ac7c','c8a97e','27272b','jacket','flower'],
 ['Constantine Tzouanas','654b40','b8d6e0','d4b48b','jacket specs shorts cuffs','relaxed'],
 ['Tracy Leidan Chen','27232c','fffaf2','98b9cb','specs','hip'],
 ['Bokai Zhu','201c22','1d3452','2e3137','hood shoulderCat','pocket'],
 ['Maïsha Kasole','231920','24242b','466397','overalls specs','wave'],
 ['Hyery Yoo','402522','787e78','29262a','collar','hip'],
 ['Karla Manzanares','50302a','222331','d93142','shorts watch hoops','soda'],
 ['Zoë Steier','62392d','41b5e7','495e7b','shorts dog','hip'],
 ['Tammy Lan','17151b','408dd2','20202a','jacket tote skirt shiba','purse'],
 ['Evelyn Yuzhou Tong','1c1922','e0ecf0','25242b','cat cuffs','bread'],
 ['Mark Godek','39271f','1e2842','aebdc5','beard collar','relaxed'],
 ['Ananeah Nevil','281915','775331','45769c','jacket cropTop hound goose hoops','mic'],
 ['Sonny Young','16151a','272d4a','434e5c','shorts','hip'],
 ['Evie Zhang','191620','b1afb3','29272b','specs','pocket'],
 ['Sophia Chen','1d1921','6aa3e6','1b2129','stripes phones track','hip'],
 ['Jasmin Joseph-Chazan','17151c','fff0df','4e7390','shorts boots','point'],
 ['James Bole Pan','141723','414f6a','678eaa','jacket','pocket'],
 ['Tyler Dao','191921','fcfaf3','72a1c1','specs pendant','hip'],
 ['Nancy Tran','24171c','25222a','41485a','jacket sun boots','relaxed'],
 ['Elliot Zaleznik','c48d4d','547174','68899f','specs jacket pinstripe collie tabby','hip'],
 ['Jeff Gahan','311e1e','1e3a50','477da9','jacket beard headphones','racket'],
 ['Bokai Zhu','201c22','1d3452','2e3137','hood shoulderCat board goggles boots','crouch'],
 ['Evelyn Yuzhou Tong','191822','d65786','695460','hood board muffs boots','bread'],
 ['Tyler Dao','191921','fcfaf3','72a1c1','specs pendant shorts','run']
]
// Portrait proportions traced by eye. Alternate poses use the same face.
const likeness=[
 // head width, height, eye spacing, smile width, shoulder width
 [95,102,91,89,99],[99,101,94,114,95],[94,105,100,115,108],[99,101,98,119,108],
 [94,108,95,119,97],[94,97,101,94,106],[96,103,94,104,97],[102,97,99,119,99],
 [98,100,100,117,98],[94,105,97,86,92],[101,98,100,93,109],[97,103,97,92,113],
 [94,104,96,102,103],[97,100,103,118,108],[94,105,102,118,94],[93,105,92,95,97],
 [96,101,101,82,95],[100,98,101,96,104],[96,102,99,107,95],[92,105,101,97,92],
 [97,101,99,111,94],[95,103,98,119,97],[97,101,94,113,89],[93,104,99,109,92],
 [95,105,100,112,109],[91,107,103,115,96],[101,96,98,115,108],[92,104,100,86,94],
 [92,106,101,94,93],[99,102,98,118,93],[94,102,99,91,96],[98,99,98,119,101],
 [94,103,100,117,94],[96,104,99,103,98],[95,105,96,112,104]
]
const skin=[
 'ffcfb8','ae7061','ffccb7','f89c78','ffe0c9','ffc7a4','ffe0db','d69a81',
 'ffceb0','ffceb3','d9987c','ffccb0','ffdac0','f0b593','ffd6c4','ffddd1',
 'ffcfb3','f7c2a3','9c5834','ffc5a6','fabc90','ffcfb0','ffdfc9','ffcab6',
 'ffe1c9','bc7952','ffbd93','ffe2cb','ffd8b9','efab7c','ffcfac','ffceaa',
 'ffbb9c','ffc2ab','ffb99f'
]
// Lower face contour, brow angle, lid opening and nose projection.
// The sports outfits reuse the measurements of the standing portrait.
const featuresByPerson=[
 [1,.12,.70,1.12],[3,.09,.71,1.01],[2,.04,.63,1.23],[1,.14,.61,1.06],
 [2,.11,.64,1.08],[1,.13,.53,.93],[1,.14,.61,1.13],[3,.06,.68,1.04],
 [0,.18,.63,.92],[1,.14,.82,1.02],[3,.07,.84,1.05],[2,.11,.68,1.12],
 [2,.17,.65,1.2],[1,.19,.79,.99],[1,.19,.67,.93],[1,.16,.77,.98],
 [1,.10,.68,1.04],[3,.14,.54,.86],[1,.13,.92,1.03],[1,.15,.57,.97],
 [0,.19,.81,1],[1,.12,.68,.85],[1,.13,.68,.93],[1,.12,.54,.82],
 [2,.15,.56,1.15],[1,.23,.79,1.02],[3,.06,.56,.96],[1,.14,.68,1.07],
 [1,.15,.67,.92],[0,.14,.61,1.14],[1,.23,.61,.98],[1,.17,.63,.91],
 [1,.2,.71,1.12],[1,.14,.74,1.13],[2,.10,.61,1.13]
]
const {PI,sin,cos}=Math
const ink='242235',snow='fffaf1',red='bb293b',brass='ffc058'
const color=hex=>new T.Color('#'+hex)
const tint=(hex,n)=>color(hex).multiplyScalar(n).getHexString()
const vec=(...p)=>new T.Vector3(...p)
const up=vec(0,1,0)
const ease=u=>{u=Math.min(1,Math.max(0,u));return u*u*(3-2*u)}
const node=(parent,x=0,y=0,z=0)=>{
 const g=new T.Object3D()
 g.position.set(x,y,z)
 parent?.add(g)
 return g
}
function makePerson([id,x,z,y,facing],zone,slot){
 const [name,hair,shirt,pants,details,pose]=wardrobe[id]
 const style=portraitPose(id),down=vec(0,-1,0)
 const features=new Set(details.split(' '))
 const has=k=>features.has(k)
 const identity=({35:17,36:23,37:31})[id]??id
 const [width,length,spacing,smileWidth,shoulders]=likeness[identity]
 const face=skin[identity], shadow=tint(face,.7), locks=tint(hair,1.56)
 const jacket=has('jacket')||has('plaid'), inner=has('plaid')||id===22?ink:id===33?shirt:snow
 const height=.258+.012*sin(id*5.13)
 const root=node(),pieces=[],motions=[]
 // Keep each primitive in joint space and submit its final matrix to a shared batch.
 function part(g,kind,c,x,y,z,w,h,d,a=0,b=0,r=0,fine=false){
  if(w<0){kind+='Mirror';w=-w}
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
 const hip=node(root,0,.91,0),chest=node(hip),head=node(chest,0,.682,0)
 const nod=node(head,0,-.026,0)
 const torsoWidth=.85
 chest.scale.set(torsoWidth,1.08,.885)
 head.scale.set(width*.00533/torsoWidth,length*.00558/1.08,.595)
 const legs=[],arms=[],eyes=[],brows=[]
 const form=(g,kind,c,w=1,h=1,d=1)=>part(g,kind,c,0,0,0,w,h,d)
 const run=pose==='run',crouch=pose==='crouch',board=has('board')
 // Arc-length sampling keeps the runner's cadence constant through the bends.
 const circuit=run?new T.EllipseCurve(-2.8,-.09,.57,.18,0,PI*2,false,-1):null
 const boot=has('boots'),short=has('shorts')||has('skirt')
 const shoe=style.shoe
 for(const side of [-1,1]){
  const upper=node(hip,.079*side,0,0),lowerJoint=node(upper,0,-.428,0),foot=node(lowerJoint,0,-.428,0)
  const thigh=node(upper),knee=node(lowerJoint)
  const legWidth=short?.912:1.002*style.cut
  thigh.scale.set(short?.934:.978*Math.sqrt(style.cut),1.248,.906)
  knee.scale.set(legWidth,1.259,short?.864:.931)
  foot.scale.set(.834,.833,.843)
  legs.push({upper,lowerJoint,foot,side})
  const lower=short?face:pants
  const hem=({20:.51,29:.48,37:.77,21:.86})[id]??1
  form(thigh,short?'shorts':'thigh',pants,1,hem,1)
  if(short)line(thigh,face,[0,-.246*hem,0],[0,-.348,0],.061)
  oval(knee,lower,0,0,0,short?.059:.073,.064,short?.06:.074)
  form(knee,short?'calf':'trouser',lower)
  if(!short){
   line(knee,tint(pants,.83),[0,-.292,0],[0,-.308,0],.073,true)
   line(thigh,tint(pants,1.28),[side*.084,-.083,.036],[side*.072,-.241,.036],.004,true)
  }else line(thigh,tint(pants,1.21),[0,-.26*hem,0],[0,-.268*hem,0],.092,true)
  if(has('track'))for(let q of [thigh,knee])line(q,snow,[side*(q===thigh?.086:.072),0,0],[side*(q===thigh?.086:.072),-.32,0],.006,true)
  if((short&&![15,21,22].includes(id))||boot)line(knee,boot?ink:snow,[0,boot?-.214:-.263,0],[0,-.34,0],.054)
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
 oval(hip,pants,0,.005,0,.157,.112,.114)
 if(has('skirt'))part(hip,'skirt',pants,0,-.328,0,.208,.754,.169)
 // Torso, shirt panels and folded collars.
 const fit=shoulders*.01
 form(chest,'shirt',shirt,fit,1,1)
 line(chest,tint(face,.865),[0,.458,0],[0,.621,0],.067)
 oval(chest,has('hood')?tint(shirt,.6):face,0,.513,.025,.068,.027,.043)
 if(!jacket&&!has('hood')){
  oval(chest,tint(shirt,.74),0,.521,.029,.093,.017,.064)
  oval(chest,face,0,.526,.028,.08,.014,.06)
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
  form(chest,'shirt',inner,.812,.987,1.107)
  for(let d of [-1,1]){
   line(chest,tint(inner,.87),[0,.096,.141],[d*.079,.124,.113],.004,true)
   line(chest,tint(inner,.81),[0,.109,.137],[d*.068,.135,.109],.002,true)
  }
  oval(chest,inner,0,.459,.097,.087,.038,.024)
  for(let d of [-1,1])line(chest,tint(inner,.82),[0,.438,.146],[.063*d,.48,.119],.004,true)
  for(let d of [-1,1]){
   oval(chest,shirt,.128*d,.276,.078,.066,.257,.069,0,0,-d*.05)
   box(chest,tint(shirt,1.28),d*.086,.437,.128,.036,.16,.021,.13,0,-d*.31)
   line(chest,tint(shirt,1.11),[d*.079,.123,.134],[d*.068,.38,.143],.01,true)
   if(id===32||id===14)box(chest,tint(shirt,1.26),.139*d,.383,.139,.067,.187,.025,.13,0,-d*.44)
   if(has('plaid'))for(let j=0;j<5;j++)box(chest,'294358',d*.124,.122+j*.073,.147,.094,.012,.004)
   if(has('plaid')||has('pinstripe'))for(let i=0;i<4;i++)box(chest,has('pinstripe')?'92a5a4':tint(shirt,.81),d*(.086+i*.023),.274,.148,.006,.418,.006)
  }
  if(id===32)for(let d of [-1,1]){
   line(chest,'977d72',[d*.083,.356,.167],[d*.145,.422,.173],.005,true)
   detail(chest,'bdac98',d*.14,.392,.169,.009,.009,.005)
  }
  if(id===25)box(chest,face,0,.089,.146,.152,.074,.016)
  for(let j=0;j<4;j++)detail(chest,'dacabb',.095,.125+j*.073,.157,.008,.008,.008)
 }
 if([19,23,27,29,33].includes(id)){
  line(hip,id===29?'724a31':'2b2525',[0,.021,0],[0,.054,0],.158)
  box(hip,brass,0,.038,.155,.036,.026,.011)
 }
 if(id===23||id===33)for(let j=0;j<5;j++)detail(chest,'53606b',0,.11+j*.078,.15,.007,.008,.007)
 if(has('stripes'))for(let i=0;i<6;i++)oval(chest,'d1eeff',0,.083+i*.072,0,.193,.012,.142)
 if(identity===0){
  for(let j=0;j<5;j++)box(hip,['af4157','d99454','efc054','7eb64b','428abc'][j],-.071+j*.021,.022,.121,.021,.017,.014)
  for(let d of [-1,1])oval(legs[d<0?0:1].foot,'f4eee2',0,-.035,.144,.069,.035,.043)
 }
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
 if(has('pendant')){
  for(let d of [-1,1])line(chest,ink,[d*.094,.519,.065],[d*.057,.447,.137],.006,true)
  for(let d of [-1,1])line(chest,ink,[d*.057,.447,.137],[0,.343,.164],.006,true)
  oval(chest,'2ca5a0',0,.341,.168,.028,.037,.013)
 }
 if(has('shades')){
  // Sunglasses hooked over the collar by one arm.
  for(let j=0;j<2;j++){
   oval(chest,'2b2c33',-.034-.012*j,.415-j*.105,.148,.04,.046,.012,0,0,.16)
   detail(chest,'53565f',-.04-.012*j,.422-j*.105,.158,.023,.027,.006,0,0,.16)
   line(chest,'2b2c33',[-.034-.012*j,.452-j*.19,.147],[-.082-.012*j,.468-j*.215,.13],.008,true)
  }
  line(chest,'2b2c33',[-.036,.374,.153],[-.042,.35,.153],.009)
 }
 if(has('tote')){
  box(chest,'ba8050',-.302,.147,-.011,.164,.28,.135)
  line(chest,'976737',[-.295,.235,.083],[-.168,.523,.082],.014)
 }
 // Rounded cheeks, separate eyelids and layered, sculpted hair.
 const [contour,browAngle,lid,nose]=featuresByPerson[identity]
 form(head,'face'+contour,face)
 const wire=[7,15,16,18,27,31].includes(identity)
 const frameColor=identity===33?'832137':identity===27?'bba799':wire?'947458':'302637'
 for(let d of [-1,1]){
  oval(head,face,d*.225,-.044,0,.043,.064,.041)
  detail(head,shadow,d*.239,-.047,.03,.018,.032,.014)
  if(has('hoops'))ring(head,brass,d*.245,-.121,.092,identity===0?.014:.031,identity===0?.022:.055)
  const eye=node(nod,d*.089*spacing*.01,-.011,.201)
  eyes.push(eye)
  eye.rotation.y=d*.36
  eye.rotation.z=d*(browAngle-.112)
  eye.scale.set([3,6,13,26,31].includes(identity)?1.18:1.08,lid,1)
  const gaze=node(eye,0,.001,.001)
  gaze.scale.set(.853,.848,1)
  oval(eye,'fff5ef',0,0,-.002,.047,.025,.012)
  part(eye,'eyelid',ink,0,.024,.019,1,1,1)
  detail(eye,ink,d*.043,.013,.017,.012,.004,.007,0,0,d*.47)
  oval(gaze,ink,0,.004,.006,.021,.025,.011)
  detail(gaze,([0,8,14,15,33].includes(identity)?'45615b':'754332'),0,-.008,.011,.018,.016,.007)
  detail(gaze,ink,0,.003,.015,.015,.018,.006)
  detail(gaze,snow,-.007,.008,.023,.006,.006,.004)
  detail(gaze,'fff2bd',.009,-.009,.018,.003,.003,.003)
  if([0,3,6,7,8,12,14,15,20,25,29,33].includes(identity))for(let j=0;j<3;j++){
   detail(nod,tint(face,.674),d*(.104+j*.016),-.057+.006*cos(j*4),.198-j*.011,.0045,.004,.004,0,0,0,true)
  }
  const brow=node(nod,d*.089,.049,.201)
  brows.push(brow)
  brow.rotation.y=d*.36
  detail(brow,hair,0,0,0,.054,has('beard')?.013:.01,.009,0,0,d*browAngle*.49)
  detail(brow,hair,d*.043,.002,0,.018,.006,.007,0,0,-d*.41)
  if(has('specs')){
   const square=[0,1,4,7,15,33].includes(identity)
   part(nod,wire?'wire':square?'frames':'ring',frameColor,.09*d,-.009,.235,.076,square?.052:.065,.061)
   line(nod,frameColor,[.165*d,0,.233],[.237*d,0,.025],.007)
   detail(nod,'c7b59e',d*.158,.011,.243,.005,.005,.004)
  }
 }
 if(has('specs'))line(nod,frameColor,[-.018,0,.24],[.018,0,.24],.008)
 oval(nod,face,0,-.043,.217,.016,.042,.027*nose,-.21)
 oval(nod,face,0,-.067,.224,.027*nose,.015,.022*nose)
 for(let d of [-1,1])detail(nod,tint(face,.54),d*.017,-.077,.232,.007,.003,.006)
 detail(nod,shadow,.004,-.077,.225,.014,.006,.007)
 if(has('beard')){
  const trim=[2,4,12].includes(identity)
  for(let j=-12;j<=12;j++){
   const u=j/12
   const x=.169*u,y=-.228+.109*u*u,z=.177-.054*u*u
   detail(head,j%4?hair:locks,x,y,z,.022,trim?.034:.043,.017,0,0,-u*.71)
  }
  oval(head,hair,0,-.192,.056,trim?.155:.165,trim?.085:.092,.144)
  for(let d of [-1,1])oval(head,hair,.177*d,-.135,.079,.032,.104,.054,.12,0,-d*.51)
 }
 if(identity===11)for(const d of [-1,1]){
  // The moustache runs down into the beard.
  for(let j=0;j<9;j++)oval(nod,hair,d*(.058+.0065*j),-.092-.0105*j,.199-.0035*j,.02,.022,.013,0,0,d*.45)
 }
 if(identity===11)for(let j=0;j<22;j++){
  const u=((j*.618)%1-.5)*1.5,v=(j*.37)%1
  detail(head,j%3?'8d8078':'b0a299',.115*u,-.17-.065*v+.05*u*u,.213-.05*u*u-.012*v,.0045,.018,.006,0,0,-u*.4,true)
 }
 if([0,1,7].includes(identity)){
  const scruff=tint(identity===0?hair:face,identity===0?1.49:.56)
  for(let k=-10;k<=10;k++){
   const u=k/10
   detail(head,scruff,.156*u,-.246+.111*u*u,.159-.04*u*u,.013,.013,.009,0,0,-u*.71,true)
  }
 }
 if(has('moustache')||has('beard'))for(let d of [-1,1])oval(nod,hair,d*.035,-.088,.208,.043,.011,.011,0,0,-d*.203)
 const mouth=node(nod,0,-.127,0)
 const grin=(smileWidth>=109&&identity!==20)||[6,12,19].includes(identity)
 mouth.scale.x=smileWidth/(grin?77:82)
 if([9,16,18,20,27,28,33].includes(identity)){
  detail(mouth,identity===27?'b94a5b':'c16a63',0,-.004,.205,.046,.014,.006)
 }
 if(grin){
  part(mouth,'smile','95413f',0,0,.207,1,1,1)
  part(mouth,'teeth','fff8eb',0,.005,.218,1,1,1)
 }else{
  part(mouth,'lip','743f40',0,0,.207,1,identity===27?.49:1,1)
 }
 styleHair({head,part,oval,node,motions,hair,locks,identity,style,tint})
 if(has('sun')||has('goggles')){
  for(let d of [-1,1])oval(head,'28425b',d*.089,.206,.228,.104,.062,.02)
  box(head,'56bbcc',0,.221,.247,.286,.016,.015)
 }
 if(has('muffs')||has('headphones')){
  const g=has('muffs')?head:chest
  for(let d of [-1,1])oval(g,has('muffs')?'fff2ed':'9ca2b9',d*(g===head?.321:.133),g===head?0:.493,g===head?.06:.132,.063,.072,.064)
  if(g===head)ring(g,'ffe7ed',0,.028,-.028,.307,.284)
  else for(let d of [-1,1])oval(g,'47516a',d*.138,.494,.189,.041,.046,.016)
 }

 // Joint rotations are local to the upper arm. Hands and props follow the wrist.
 for(const d of [-1,1]){
  const shoulder=node(chest,d*.184*fit,.456,0),elbow=node(shoulder,0,-.261,0),hand=node(elbow,0,-.237,0)
  arms.push({d,shoulder,elbow,hand})
  const sleeves=jacket&&![5,34].includes(id)||has('hood')||[8,16,22,23,28,33].includes(id)
  const bare=has('cuffs')||!sleeves
  const sleeveColor=id===20?face:shirt
  form(shoulder,'sleeve',sleeveColor,id===20?.79:1,sleeves?1:.589,id===20?.79:1)
  if(!sleeves&&id!==20)line(shoulder,tint(shirt,.85),[0,-.133,0],[0,-.148,0],.071,true)
  if(!sleeves)line(shoulder,face,[0,-.15,0],[0,-.264,0],.053)
  oval(elbow,sleeves?shirt:face,0,0,0,sleeves?.068:.055,.069,.059)
  form(elbow,'forearm',bare?face:shirt,bare?1:1.35,1,bare?1:1.35)
  if(!bare)line(elbow,tint(shirt,.88),[0,-.199,0],[0,-.23,0],.061)
  if(has('cuffs')){
   line(elbow,tint(shirt,1.25),[0,-.004,0],[0,-.081,0],.071)
   line(elbow,tint(shirt,1.4),[0,-.051,0],[0,-.074,0],.076)
  }
  if(has('stripes'))for(const a of [shoulder,elbow])for(let k=1;k<4;k++)line(a,snow,[0,-k*.067,0],[0,-k*.067-.011,0],a===elbow?.063:.071,true)
  if(has('watch')&&d===1){
   line(elbow,ink,[0,-.18,0],[0,-.214,0],.054)
   detail(elbow,brass,0,-.197,.051,.023,.025,.01)
   detail(elbow,snow,0,-.197,.059,.018,.02,.006)
  }
  const glove=board||identity===17?'37333f':face
  const action=d<0?style.left:style.right
  const spread=['wave','greet','waist','loose','dog','out'].includes(action)
  oval(hand,glove,0,-.026,0,.048,spread?.044:action==='pocket'?.034:.051,spread?.025:.037)
  if(spread&&!board)for(let j=0;j<4;j++){
   const u=j-1.5,fan=action==='wave'||action==='greet'
   const x=u*(fan?.035:.022),y=(fan?-.136:-.106)+.008*u*u
   line(hand,glove,[u*.019,-.048,0],[x,y,.007],.011)
   detail(hand,glove,x,y,.007,.011,.011,.011)
  }
  detail(hand,glove,-d*.041,-.021,.015,.018,.036,.017)
  if(d===1&&has('phones')){
   ring(hand,red,0,-.135,0,.104,.121)
   for(let sign of [-1,1])oval(hand,red,.082*sign,-.212,0,.052,.075,.062)
  }
  if(d===1&&pose==='purse')oval(hand,red,0,-.104,.016,.058,.078,.037)
  const prop=node(hand)
  if(id===34&&d===1)line(hand,face,[.03,-.028,0],[.051,-.124,0],.017)
  if(d===-1&&['soda','peace','mic','bread','tool','flower','racket'].includes(pose)){
   motions.push(()=>prop.quaternion.copy(shoulder.quaternion).multiply(elbow.quaternion).invert())
   if(pose==='soda'||pose==='peace'){
    line(prop,pose==='soda'?'2c9cbc':'e9ddc4',[-.025,-.082,.04],[-.025,.11,.04],.059)
    line(prop,snow,[-.025,.102,.04],[-.025,.127,.04],.067)
    if(pose==='peace')line(prop,'31969b',[-.025,.116,.04],[-.059,.21,.04],.009)
    else ring(prop,'97dae1',-.018,.133,.046,.037,.026)
   }
   if(pose==='mic'){
    line(prop,ink,[0,-.058,0],[.044,.147,0],.025)
    oval(prop,'363747',.044,.149,0,.054,.059,.054)
   }
   if(pose==='bread')for(let j=-2;j<=2;j++){
    const size=.053-.008*Math.abs(j)
    oval(prop,j%2?'c78041':'e39a4f',j*.041,.079-.008*j*j,0,size,size*.898,.041,0,0,-j*.27)
    detail(prop,'f1c07f',j*.041,.092-.008*j*j,.035,.017,.006,.008,0,0,-j*.27)
   }
   if(pose==='flower'){
    line(prop,'489157',[0,-.025,0],[-.066,.178,0],.009)
    for(let j=0;j<6;j++)oval(prop,'ee558c',-.066+.045*cos(j*1.047),.178+.045*sin(j*1.047),0,.033,.032,.019)
    oval(prop,brass,-.066,.178,.018,.023,.023,.02)
   }
   if(pose==='tool'){
    prop.position.x=-.016
    line(prop,'6e7280',[-.05,-.09,0],[.093,.233,0],.025)
    for(let j=0;j<2;j++)box(prop,'858a91',.047+j*.028,.169+j*.063,0,.173,.033,.05,0,0,-.403)
   }
   if(pose==='racket'){
    prop.rotation.order='XYZ'
    const bat=node(prop)
    bat.rotation.z=-.18
    bat.rotation.x=-.69
    line(bat,'614233',[0,-.086,0],[0,.23,0],.022)
    ring(bat,'274a31',0,.396,0,.137,.18)
    for(let j=-3;j<=3;j++){
     const r=Math.sqrt(1-(j*.234)**2)
     line(bat,'7d926e',[j*.032,.396-r*.172,0],[j*.032,.396+r*.172,0],.004,true)
     line(bat,'7d926e',[-r*.133,.396+j*.042,0],[r*.133,.396+j*.042,0],.004,true)
    }
   }
  }
  if((pose==='point'&&d===-1)||(pose==='peace'&&d===1)){
   for(let k=0;k<(pose==='point'?1:2);k++)line(hand,face,[0,-.07,0],[(k-.5)*.077,-.178,0],.015)
  }
 }
 function pet(parent,x,y,z,s,fur,patch,cat=false,held=false){
  const g=node(parent,x,y,z)
  const tall=[8,21,25,33].includes(id)&&!cat
  g.scale.set(s*(tall?.883:1),s*(tall?1.283:cat&&!held?1.17:1),s*(tall?.873:1))
  g.rotation.y=id===25?1.71:id===8&&x>0?-.88:x<0?.54:-.56
  const h=node(g,0,.315,.123),tail=node(g,0,.183,-.167)
  if(tall)h.scale.set(.923,.638,.961)
  oval(g,fur,0,.168,0,.103,.114,.221)
  oval(g,patch,0,.165,.134,.089,.109,.094)
  oval(h,fur,0,0,0,.14,.125,.123)
  oval(h,patch,0,-.038,.087,.093,.072,.083)
  for(let d of [-1,1]){
   if(cat||id===22||id===8&&x<0){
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
  if(id===21||id===23||id===33&&cat){
   oval(g,fur,0,.128,-.093,.143,.137,.131)
   oval(g,patch,0,.167,.066,.115,.142,.093)
   if(id===23)for(let j=0;j<15;j++)oval(g,j%3?patch:fur,.121*cos(j*2.4),.159-.092*sin(j),.054+.041*sin(j*2.4),.037,.081,.043,0,0,.245*cos(j*2.4))
  }
  if(id===8&&x<0||id===33&&!cat)for(let j=0;j<7;j++){
   detail(g,j%2?fur:'ad794f',.075*cos(j*2.4),.144+.05*sin(j),.207,.024,.024,.021)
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
  pet(root,-.337,0,.036,1.42,'383443',snow)
  pet(root,.266,0,.314,1.29,'242430','534e52')
 }
 if(has('dog'))pet(root,-.322,0,.09,1.42,'a26437','dfad70')
 if(has('shiba'))pet(root,-.371,0,.152,1.04,'da9648',snow)
 if(has('cat'))pet(root,-.318,0,.181,.95,'d8d0c4',snow,true)
 if(has('tabby'))pet(root,.328,0,.055,.994,'73706c','aca090',true)
 if(has('collie'))pet(root,-.355,0,.066,1.32,'3f3740','f1e5d5')
 if(has('hound'))pet(root,-.323,0,.145,1.36,'ebd4b8',snow)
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
 if(has('shoulderCat'))pet(chest,-.231,.452,-.037,.713,'594f51',snow,true,true)
 if(pose==='cradle')pet(chest,-.131,.188,.221,.888,'39333c',snow,true,true)
 // The arm that is free to wave hello, if this pose leaves one free.
 const idle=['loose','waist','pocket'],free=board||run||pose==='cradle'?0:idle.includes(style.right)&&pose!=='purse'&&!has('phones')?1:idle.includes(style.left)?-1:0
 const envelope=(t,length)=>t<=0||t>=length?0:ease(t/.55)*ease((length-t)/.7)
 const self={helloAt:-100,talk:null}
 // A wave on request, plus one every so often in a different order per person.
 function hello(time,portrait){
  const cycle=portrait?13:31,turn=((time+id*7.3+slot*2.9)%cycle+cycle)%cycle
  return Math.max(envelope(time-self.helloAt,2.9),envelope(turn-cycle+3.4,2.9))
 }
 // Where this person is on the map, which way they face and how they lean.
 function stand(time,portrait){
  const a=time*(1.68+.17*cos(id*4))+id*1.81+slot*.6,breath=sin(a)
  root.position.set(x,y,z)
  root.rotation.set(0,portrait?facing:facing-style.angle*.61,0)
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
 }
 function animate(time,portrait){
  const a=time*(1.68+.17*cos(id*4))+id*1.81+slot*.6
  const beat=time*8.31+zone, breath=sin(a), gesture=.5+.5*sin(.81*a)
  stand(time,portrait)
  const glance=glanceAt(time+id),still=!run&&!board&&pose!=='point'
  const weight=still?.023*Math.tanh(2.1*sin(.37*a+identity)):0
  const low={knee:.891,cross:.906,ankle:.904,bend:.912,kick:.923}
  hip.position.y=crouch?.538+.029*breath:board?.881+.022*breath:(low[style.stance]??.928)+.002*breath
  hip.position.x=weight+(style.stance==='knee'?.062:style.stance==='bend'?.045:0)
  // Limit the pelvis height to the reach of the supporting leg. Without
  // this bound a sideways weight shift can drag a planted ankle off its mark.
  if(!run){
   const mark=marks[style.stance]
   for(const {side,upper} of legs){
    if(style.stance==='kick'&&side>0)continue
    const j=side<0?0:2
    const dx=mark[j]-hip.position.x-upper.position.x
    const reach=Math.sqrt(.856**2-dx**2-mark[j+1]**2)
    hip.position.y=Math.min(hip.position.y,(board?.125:.079)+reach)
   }
  }
  chest.rotation.set(run?.146+.026*cos(2*beat):crouch?.458:.013*breath+.045*glance*Math.abs(petSide),
    run?.181*cos(beat):.059*sin(a*.63)+petSide*.079*glance,
    style.lean+(board?.085*sin(a*.84):.017*cos(a*.87)+weight))
  chest.scale.y=1.08+.007*breath
  const nodAmount=pose==='wave'?.114*sin(3*a)*glance:0
  const glanceDown=petSide?(has('shoulderCat')?.118:.229)*glance:0
  head.rotation.set(run?-.148:crouch?-.24:-.106+.046*sin(1.27*a)+nodAmount+glanceDown,
   style.turn+(run?-.112*cos(beat):.084*sin(.68*a+.65)+petSide*.258*glance),
   style.tip-style.lean*.65+.034*cos(.74*a)+petSide*.079*glance)
  const wave=free?hello(time,portrait):0
  if(wave){
   head.rotation.y+=wave*(-.55*style.turn-.07*free)
   head.rotation.x-=.05*wave
   head.rotation.z+=.07*wave*free*sin(time*2.6)
   chest.rotation.z-=.025*wave*free
  }
  // Neighbours take turns to look at each other: one talks, one nods along.
  if(self.talk&&!portrait&&still){
   const {yaw,beat:offset,lead}=self.talk
   const turn=((time+offset)%11+11)%11,look=envelope(turn,6.2)*(1-wave)
   head.rotation.y+=(yaw-head.rotation.y)*look*.85
   chest.rotation.y+=yaw*.16*look
   const speaking=(turn<3.1)===lead
   head.rotation.x+=look*(speaking?.035*sin(time*5.1+id):.075*Math.max(0,sin(time*3.3+id)))
  }
  const blink=Math.pow(Math.max(0,cos(a*.96+.26*sin(.83*a))),138)
  for(const eye of eyes){
   eye.scale.y=(lid+.11)*(1-.955*blink)
   eye.children[0].position.x=.006+.005*Math.tanh(3.4*sin(a*.69+identity))
  }
  for(const brow of brows)brow.position.y=.049+.006*cos(1.14*a)+.014*wave
  mouth.scale.y=1+.152*sin(a*.91)+.24*wave
  // Solve the two segments against a fixed ankle and a preferred knee direction.
  for(const {upper,lowerJoint,foot,side:d} of legs){
   if(run){
    const swing=beat+1.31
    upper.rotation.set(-.37+d*.85*sin(swing),0,d*.036)
    lowerJoint.rotation.set(.731+.656*cos(swing-.89+(d<0?PI:0)),0,0)
    foot.rotation.set(.223*d*cos(swing),d*.117,0)
    continue
   }
   const mark=marks[style.stance],j=d<0?0:2
   const kicked=style.stance==='kick'&&d>0
   const heelUp=(style.stance==='knee'||style.stance==='cross')&&d<0||style.stance==='ankle'&&d>0
   const ankle=vec(mark[j],kicked?.518+.026*breath:heelUp?.135:board?.125:.079,mark[j+1])
   const path=ankle.sub(hip.position).sub(upper.position)
   const radius=path.length()
   path.normalize()
   const sideBend=crouch?d*.178:style.stance==='knee'&&d<0?-.962:style.stance==='bend'&&d<0?-.64:kicked?-.762:d*.102
   const pole=vec(sideBend,0,1)
   pole.addScaledVector(path,-pole.dot(path)).normalize()
   const kneeTarget=path.clone().multiplyScalar(radius*.5)
   kneeTarget.addScaledVector(pole,Math.sqrt(Math.max(0,.428**2-radius**2*.25)))
   const shin=path.multiplyScalar(radius).sub(kneeTarget)
   const upperQ=upper.quaternion.setFromUnitVectors(down,kneeTarget.normalize())
   const lowerQ=new T.Quaternion().setFromUnitVectors(down,shin.normalize())
   lowerJoint.quaternion.copy(upperQ).invert().multiply(lowerQ)
   const shoeAngle=new T.Quaternion().setFromEuler(new T.Euler(kicked?.92:heelUp?.4:0,mark[d<0?4:5],0))
   foot.quaternion.copy(lowerQ).invert().multiply(shoeAngle)
  }
  if(run){
   const reach=legs.map(({upper,lowerJoint})=>.428*cos(upper.rotation.x)+.428*cos(upper.rotation.x+lowerJoint.rotation.x)+.08)
   hip.position.y=Math.max(...reach)+.091*sin(beat+1.31)**2
  }
  for(const {d,shoulder,elbow,hand} of arms){
   const action=d<0?style.left:style.right
   if(run){
    shoulder.rotation.set(.47-.89*d*sin(beat+1.31),0,d*.133)
    elbow.rotation.set(-1.55,-d*.39,0,'YXZ')
    continue
   }
   const [ex,ey,ez,wx,wy,wz]=gestures[action]
   const elbowGoal=vec(d*ex,ey,ez)
   const wristGoal=vec(d*wx,wy,wz)
   if(action==='waist')wristGoal.z+=.036
   let wristTilt=0
   if(action==='wave'||action==='greet'||action==='peace'){
    const rate=action==='wave'?3.84:2.72
    const amount=action==='peace'?.024:.072
    const sweep=sin(a*rate)*(.3+.7*gesture)
    wristGoal.x+=amount*sweep
    wristGoal.y+=.026*breath
    wristTilt=.31*sweep
   }else if(action==='loose'||action==='out'||action==='dog'){
    wristGoal.z+=.052*sin(a*.71+d)
    elbowGoal.z+=.014*sin(a*.71+d)
    if(board)wristGoal.y+=.085*breath
   }else if(action==='cradle'||action==='support'){
    wristGoal.y+=.011*sin(a*1.53)
   }else if(['tool','flower','cup','soda','mic','racket','bread','point','thumb'].includes(action)){
    const reach=action==='racket'?.037:.03
    wristGoal.x+=d*reach*sin(a*1.09)
    wristGoal.y+=.034*breath+.045*glance
    wristGoal.z+=.055*glance
    if(d<0)head.rotation.y-=.194*glance
   }else{
    elbowGoal.z+=.013*breath
   }
   const hi=d===free?wave:0
   if(hi){
    // Swing out and up through an arc, then wave from the elbow.
    const arc=sin(PI*hi)
    elbowGoal.lerp(vec(d*.41,.33,.1),hi)
    wristGoal.lerp(vec(d*(.47+.1*sin(time*7.4)*hi),.57,.17),hi)
    wristGoal.x+=d*.09*arc;wristGoal.z+=.05*arc
   }
   shoulder.quaternion.setFromUnitVectors(down,elbowGoal.sub(shoulder.position).normalize())
   elbowGoal.copy(shoulder.position).addScaledVector(down.clone().applyQuaternion(shoulder.quaternion),.261)
   const target=wristGoal.sub(elbowGoal)
   const total=new T.Quaternion().setFromUnitVectors(down,target.normalize())
   elbow.quaternion.copy(shoulder.quaternion).invert().multiply(total)
   if(action==='waist'||action==='pocket'||action==='wave'||action==='greet'||action==='peace'){
    hand.quaternion.copy(total).invert()
    hand.rotateZ(action==='waist'?-d*1.37:action==='pocket'?-d*.34:PI+wristTilt-d*.25)
   }else hand.rotation.set(0,0,wristTilt)
   if(hi)hand.quaternion.slerp(total.clone().invert().multiply(new T.Quaternion().setFromAxisAngle(vec(0,0,1),PI+.3*sin(time*7.4-.7)-d*.25)),hi)
  }
  for(const f of motions)f(time+id)
  root.updateMatrixWorld(true)
 }
 return Object.assign(self,{id,name,zone,slot,x,y,z,height,facing,angle:style.angle,still:!run&&!board,free,arms,root,head,pieces,animate,stand})
}


// Static part transforms are shared between the map and the close-up studio.
// Batch by shape so the number of draw calls is independent of the team size.
export function makeTeam(scene,paper=null){
 const groups=placements.map((zone,i)=>zone.map((p,j)=>makePerson(p,i,j)))
 // Pair people who stand close enough to chat.
 for(const group of groups)for(const a of group){
  if(!a.still||a.talk)continue
  const near=group.filter(b=>b!==a&&b.still&&!b.talk).map(b=>[Math.hypot(b.x-a.x,b.z-a.z),b]).sort((p,q)=>p[0]-q[0])[0]
  if(!near||near[0]>1.1)continue
  const b=near[1],yawTo=(p,q)=>{
   const v=Math.atan2(q.x-p.x,q.z-p.z)-(p.facing-p.angle*.61)
   return Math.max(-.95,Math.min(.95,Math.atan2(sin(v),cos(v))))
  }
  const beat=a.slot*2.7+a.zone
  a.talk={yaw:yawTo(a,b),beat,lead:true};b.talk={yaw:yawTo(b,a),beat,lead:false}
 }
 const greet=(zone,time)=>{for(const a of groups[zone])a.helloAt=time+.7+a.slot*.13}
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
 const material=new T.MeshLambertMaterial()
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
 // A single bent, tapered surface for each stroke avoids seams when the
 // face is magnified or seen from the side.
 function stroke(width,height,depth,rise,bend,close){
  const g=new T.SphereGeometry(1,close?32:10,close?18:6)
  const p=g.attributes.position
  for(let i=0;i<p.count;i++){
   const x=p.getX(i),s=x*x
   p.setXYZ(i,x*width,p.getY(i)*height*(1-.41*s)+rise*s,p.getZ(i)*depth-bend*s)
  }
  g.computeVertexNormals()
  return g
 }
 const kinds={
  oval:()=>new T.SphereGeometry(1,18,13),
  detail:()=>new T.SphereGeometry(1,12,8),
  tip:()=>new T.ConeGeometry(1,1,12),
  box:()=>new T.BoxGeometry(),
  skirt:()=>new T.CylinderGeometry(.75,1,1,20),
  tube:()=>new T.CylinderGeometry(1,1,1,12),
  wire:()=>new T.TorusGeometry(1,.059,6,36),
  ring:()=>new T.TorusGeometry(1,.104,7,36),
  frames:()=>{
   const points=Array.from({length:48},(_,j)=>{
    const a=j*PI/24,q=x=>Math.sign(x)*Math.abs(x)**.63
    return vec(q(sin(a)),q(cos(a)),0)
   })
   return new T.TubeGeometry(new T.CatmullRomCurve3(points,true),48,.09,7,true)
  }
 }
 function batch(target,close){
  const result={}
  const factories={
   ...kinds,
   smile:()=>stroke(.052,.021,.013,.019,.009,close),
   teeth:()=>stroke(.044,.012,.007,.011,.008,close),
   lip:()=>stroke(.054,.0058,.006,.013,.009,close),
   eyelid:()=>stroke(.052,.0067,.006,-.019,.004,close)
  }
  for(const k of shapeNames)if(k!=='face')factories[k]=()=>figureGeometry(k,close)
  for(const [index,taper] of [.065,.184,.026,-.024].entries()){
   factories['face'+index]=()=>{
    const g=figureGeometry('face',close),p=g.attributes.position
    for(let j=0;j<p.count;j++){
     const jaw=Math.min(1,Math.max(0,(-p.getY(j)-.075)/.165))
     p.setX(j,p.getX(j)*(1-taper*jaw))
     p.setY(j,p.getY(j)-jaw*(index===1?.02:.009))
     p.setZ(j,p.getZ(j)+jaw*jaw*.019)
    }
    g.computeVertexNormals()
    return g
   }
  }
  for(const k of hairForms){
   factories[k]=()=>hairGeometry(k,close)
   factories[k+'Mirror']=()=>hairGeometry(k,close,true)
  }
  if(!close){
   factories.oval=factories.detail=()=>new T.SphereGeometry(1,7,5)
   factories.frames=factories.ring=()=>new T.TorusGeometry(1,.134,4,12)
   factories.tube=()=>new T.CylinderGeometry(1,1,1,6)
  }
  for(const [k,fn] of Object.entries(factories)){
   const counts=all.map(a=>a.pieces.filter(p=>p.kind===k).length)
   if(!counts.some(Boolean))continue
   const geo=fn()
   if(k.startsWith('face')&&close){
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
   if(!close){
    geo.computeBoundingSphere()
    mesh.userData={near:geo,far:triangles(geo)>50?lighter(geo,geo.boundingSphere.radius*.36):geo}
   }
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
  const pad=new T.Mesh(new T.CylinderGeometry(.868-i*.008,.866,.045,80),new T.MeshLambertMaterial({color:[0x317486,0xf2ae54,0xffedc4][i]}))
  pad.receiveShadow=true
  pad.position.y=-.115+i*.045
  plinth.add(pad)
 }
 const shade=new T.Mesh(new T.CircleGeometry(1,48),new T.MeshBasicMaterial({color:0x73563d,opacity:.22,transparent:true,depthWrite:false}))
 shade.scale.set(.379,.208,1);shade.rotation.x=-PI/2;shade.position.set(.044,.001,-.029)
 plinth.add(shade)

 // Height of each drawing in units of the person's scale, where it differs.
 const stature={22:1.911,35:1.364,36:1.775}
 // On the map, each person keeps the same slots until the set on screen changes,
 // so a frame can refresh just a `share` of them.
 let cast='',cursor=0,folk=null,waiting=false
 const write=(actor,i)=>{
  const [mesh,at,p]=actor.slots[i]
  matrix.multiplyMatrices(p.g.matrixWorld,p.m);mesh.setMatrixAt(at,matrix);mesh.instanceMatrix.needsUpdate=true
 }
 function draw(time,selected,focus,width,tall=1,{tiny=false,shadows=true,share=1}={}){
  for(const o of studio.children)if(o.isSkinnedMesh)o.visible=o===selected?.figure?.mesh
  if(selected&&(selected.figure||selected.loading>time)){
   // The empty stage waits briefly for a figure that is still on its way.
   for(const mesh of Object.values(large))mesh.visible=false
   if(selected.figure){
    const {mesh,move,view}=selected.figure,h=selected.height*(stature[selected.id]||1.845)
    if(!mesh.parent)studio.add(mesh)
    move(time,(time-(selected.helloAt??1e9))%18,selected.matched)
    mesh.scale.setScalar(h);mesh.position.set(selected.x,selected.y+h/2,selected.z);mesh.rotation.y=selected.facing+selected.angle-view
    mesh.updateMatrix();mesh.updateMatrixWorld(true)
   }
   cast='';return
  }
  if(selected){
   for(const mesh of Object.values(large))mesh.count=0
   selected.animate(time,true)
   for(const p of selected.pieces){
    const mesh=large[p.kind],i=mesh.count++
    matrix.multiplyMatrices(p.g.matrixWorld,p.m)
    mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,p.c)
   }
   for(const mesh of Object.values(large)){mesh.visible=mesh.count>0;mesh.instanceMatrix.needsUpdate=true;if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true}
   cast='' // poses are shared with the map, so start it afresh afterwards
   return
  }
  if(folk||waiting){
   // The finished people, or nobody for the moment it takes them to arrive.
   for(const mesh of Object.values(map))mesh.visible=false
   if(!folk){for(const actor of all)actor.stand(time,false);runShade.visible=false;return}
   const seen=all.filter(a=>Math.hypot(focus.x-a.x,focus.z-a.z)<=width*.6*tall+1.6),n=Math.ceil(seen.length*Math.min(1,share))
   const pose=a=>{if(a.posed===time)return;a.stand(time,false);folk.pose(a,time);a.posed=time}
   for(let k=0;k<n;k++)pose(seen[cursor++%seen.length])
   // Besides those whose turn it is: whoever travels, waves back, or just came into view.
   for(const a of seen)if(!a.still||time-a.helloAt<3.6&&time>=a.helloAt||!(time-a.posed<.25&&time>=a.posed))pose(a)
   folk.mesh.castShadow=shadows&&width<=19 // painted footprints stand in for shadows from afar
   runShade.visible=true;runShade.position.copy(all.find(a=>a.id===37).root.position).y+=.006
   return
  }
  const shown=[];let key=(width>19)+'/'+tiny+'/'
  for(const actor of all){
   const away=Math.hypot(focus.x-actor.x,focus.z-actor.z)
   if(away>width*.6*tall+1.6){key+=0;continue} // skip anyone outside the view
   actor.far=width>19||away>width*.78+1.8
   shown.push(actor);key+=actor.far?1:2
  }
  const fresh=key!==cast
  if(!fresh){
   const n=Math.min(shown.length,Math.ceil(shown.length*share))
   for(let k=0;k<n;k++){
    const actor=shown[cursor++%shown.length];actor.animate(time,false);actor.posed=time
    for(let i=0;i<actor.slots.length;i++)write(actor,i)
   }
  }else{
   cast=key
   for(const mesh of Object.values(map))mesh.count=0
   for(const actor of shown){
    // People already in view keep their pose for a moment; newcomers are posed now.
    if(!(time-actor.posed<.25&&time>=actor.posed))actor.animate(time,false),actor.posed=time
    actor.slots=[]
    for(const p of actor.pieces){
     const size=p.m.getMaxScaleOnAxis()
     // In the lightest mode, parts smaller than a pixel are left out.
     if(tiny&&actor.far&&size*(map[p.kind].geometry.boundingSphere?.radius||1)<.085)continue
     if(p.fine||actor.far&&(p.kind==='eyelid'||p.kind==='teeth'||p.kind==='ring'||p.kind==='detail'||(p.kind==='oval'&&size<.068)))continue
     const mesh=map[p.kind];actor.slots.push([mesh,mesh.count,p]);mesh.setColorAt(mesh.count++,p.c)
     if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true
    }
    for(let i=0;i<actor.slots.length;i++)write(actor,i)
   }
  }
  const runner=all.find(a=>a.id===37);runShade.position.copy(runner.root.position).y+=.006
  for(const mesh of Object.values(map)){
   mesh.visible=mesh.count>0
   const g=mesh.userData[width>19?'far':'near'];if(mesh.geometry!==g)mesh.geometry=g
   mesh.castShadow=shadows&&width<=19 // painted footprints stand in for shadows from afar
  }
 }
 function poseCamera(actor,w,h,angle,tilt,detail=0,paired=false){
  const r=actor.height
  plinth.position.set(actor.x,actor.y,actor.z)
  plinth.scale.setScalar(r)
  lamp.target.position.copy(plinth.position)
  lamp.target.position.y+=r*.8
  lamp.position.copy(lamp.target.position).add(vec(-2.2,3.8,2.7))
  const focus=vec(actor.x,actor.y+((actor.id===35?.705:.81)-.081*tilt)*r,actor.z)
  const upper=vec().setFromMatrixPosition(actor.head.matrixWorld)
  if(actor.figure||actor.loading){upper.set(actor.x,actor.y+((stature[actor.id]||1.845)-.185)*r,actor.z);if(actor.figure){const [x,z]=actor.figure.face.map(v=>v*r*(stature[actor.id]||1.845)),a=actor.facing+actor.angle-actor.figure.view;upper.x+=x*cos(a)+z*sin(a);upper.z+=z*cos(a)-x*sin(a)}}
  upper.y-=.158*r
  focus.lerp(upper,detail)
  const heading=angle+actor.facing
  camera.position.copy(focus).addScaledVector(vec(sin(heading)*cos(tilt),sin(tilt),cos(heading)*cos(tilt)),5)
  camera.lookAt(focus)
  const clearance=paired?(h>580?235:156):(h>580?198:128)
  const broad=[8,25,29,33,34,35,36,37].includes(actor.id)
  const full=Math.max(paired?1.58:1.49,(paired?(broad?1.25:.975):.963)*h/w,1.036*h/Math.max(124,h-clearance))
  const close=Math.max(.498,(paired?.424:.34)*h/w,.401*h/Math.max(124,h-clearance))
  const size=r*(full+(close-full)*detail)
  const offset=paired?.5:0
  Object.assign(camera,{left:-size*w/h*(1+offset),right:size*w/h*(1-offset),top:size,bottom:-size})
  camera.updateProjectionMatrix()
  return 2*size*w/h
 }
 const figurePaint=options=>{
  const m=new T.MeshLambertMaterial(options);m.onBeforeCompile=material.onBeforeCompile
  // A little of the drawing's own colour shows through, so faces stay bright in shade.
  if(options.map){m.emissiveMap=options.map;m.emissive.set(0x7a7672)}
  m.customProgramCacheKey=()=>'figure'+!!options.map;return m
 }
 // Replace the simple built-in figures with the finished people; they stay only if the file fails.
 async function arrive(file){
  waiting=true
  try{const f=await makeTownsfolk(await file,all,figurePaint,stature);for(const a of all)a.posed=-1;scene.add(f.mesh);folk=f}
  finally{waiting=false;cast='';runShade.visible=true}
 }
 return {arrive,likeness:id=>folk?.likeness(id,figurePaint),viewOf:id=>folk?.viewOf(id),groups,all,greet,draw,studio,camera,poseCamera,figurePaint}
}
