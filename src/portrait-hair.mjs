import * as T from 'three'

// One continuous lock, from root to tip. The local Y axis points up. A
// curved centerline lets the tips turn away from the face in a three-quarter view.
const curves={
 parting:[[0,.204,.12],[.068,.25,.14],[.165,.197,.137],[.216,.091,.092],[.249,-.026,.045]],
 sweep:[[0,.209,.135],[.068,.224,.175],[.164,.167,.159],[.231,.136,.11],[.296,.153,.076]],
 fringe:[[0,.23,.115],[.024,.201,.17],[.036,.141,.206],[.063,.056,.225]],
 wave:[[.21,.109,.079],[.249,-.076,.099],[.236,-.269,.164],[.287,-.463,.194],[.244,-.647,.254]],
 curl:[[0,0,0],[.038,-.048,.019],[-.014,-.088,.047],[-.042,-.146,.012],[.022,-.19,.025],[.039,-.22,.068]],
 straight:[[.212,.127,.087],[.248,-.085,.086],[.245,-.336,.116],[.211,-.503,.163]],
 quiff:[[0,.149,.123],[.059,.251,.155],[.189,.233,.135],[.238,.098,.067]]
}
export const hairForms=Object.keys(curves)
export function hairGeometry(name,close,mirror=false){
 const curve=new T.CatmullRomCurve3(curves[name].map(p=>new T.Vector3(...p)))
 const n=close?24:8,m=close?12:5
 const geometry=new T.TubeGeometry(curve,n,1,m,false)
 const {position,normal}=geometry.attributes
 const colors=[]
 for(let j=0;j<=n;j++){
  const t=j/n,v=curve.getPointAt(t)
  const root=({curl:.024,straight:.071,wave:.064,parting:.067,sweep:.074,fringe:.041,quiff:.087})[name]
  const r=root*(.01+Math.sin(Math.PI*t)**.57)*(1.19-.66*t)
  for(let k=0;k<=m;k++){
   const index=j*(m+1)+k
   position.setXYZ(index,v.x+r*normal.getX(index),v.y+r*normal.getY(index),v.z+r*.86*normal.getZ(index))
   const glint=.88+.23*Math.sin(t*5.2)+.25*Math.cos(k*4*Math.PI/m+t*.87)**8
   colors.push(glint,glint,glint)
  }
 }

 if(mirror){
  geometry.scale(-1,1,1)
  const ix=geometry.index.array
  for(let j=0;j<ix.length;j+=3){
   const tmp=ix[j]
   ix[j]=ix[j+1]
   ix[j+1]=tmp
  }
 }
 geometry.computeVertexNormals()
 geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 return geometry
}

// Part position, crown height, direction of the heavy side and fringe style.
const cuts=[
 [.068,1.08,-1,'sweep'],[.075,.95,-1,'sweep'],[-.035,1,1,'part'],[.082,.94,-1,'short'],
 [-.061,.92,1,'short'],[.083,.91,-1,'short'],[.058,.94,-1,'short'],[.023,.98,-1,'curl'],
 [.006,1,1,'bangs'],[-.031,.97,1,'part'],[.016,1.08,-1,'part'],[.03,1.1,-1,'sweep'],
 [.033,1.04,-1,'sweep'],[-.04,1.14,1,'part'],[-.019,.935,1,'part'],[.068,1.02,-1,'sweep'],
 [-.044,1.04,1,'part'],[.064,.952,-1,'short'],[0,1.09,1,'curl'],[-.027,.975,1,'part'],
 [-.052,1.012,1,'part'],[.054,.975,-1,'part'],[-.032,.969,1,'part'],[-.022,.929,1,'part'],
 [-.077,.98,1,'part'],[-.023,1,1,'part'],[.035,.95,-1,'bangs'],[.039,.992,-1,'part'],
 [-.022,1,1,'part'],[0,1.054,-1,'curl'],[-.034,1.03,1,'part'],[.081,.938,-1,'short'],
 [.024,.94,-1,'part'],[-.033,1,1,'part'],[-.073,.967,1,'part']
]

export function styleHair({head,part,oval,node,motions,hair,locks,identity:i,style,tint}){
 const [partX,volume,direction,cut]=cuts[i]
 const {sin,cos,PI}=Math
 const long=style.fall>.23,curly=cut==='curl'
 const layered=[8,16,20,21,25,27,28].includes(i)
 const fall=style.fall
 const parting=tint(hair,1.48)
 oval(head,hair,0,.143,-.054,.255,.164*volume,.23)
 oval(head,hair,0,.032,-.111,.248,.216,.15)
 if(long){
  // A continuous mantle joins the part to the locks behind the ears.
  oval(head,hair,0,.094-fall*.57,-.135,.28,fall*.69+.161,.144)
  oval(head,hair,0,.054-fall*.81,-.181,.266,fall*.98,.12)
  for(const d of [-1,1]){
   const side=node(head),v=layered?'wave':'straight'
   const length=fall*(d===direction?1.23:1.035)
   oval(side,hair,.204*d,.106-.42*length,-.022,.078,.52*length+.092,.144)
   for(let j=0;j<3;j++){
    const reach=1.015+j*.073
    part(side,'parting',j===1?locks:hair,partX,.016-j*.022,-j*.049,d*(1-partX*d*3.35)*reach,1.043,1.023)
   }
   for(let j=0;j<4;j++){
    const off=j*.007-.019
    part(side,v,j===2?parting:hair,d*off,.015,-j*.058, d*(1+.024*sin(j)),length*(layered?1.62:2.01)*(.93+.065*cos(j*3.1)),1,0,0,d*.024)
   }
   motions.push(t=>{side.rotation.x=.027*sin(t*1.51+d);side.rotation.z=.029*cos(t*1.67+d)})
  }
 }
 if(curly){
  const count=i===29?54:i===18?42:31
  const radius=i===29?.077:i===18?.064:.055
  for(let j=0;j<count;j++){
   const a=j*2.4,v=(j+.5)/count
   const rad=.226*Math.sqrt(1-(1-v)**2)
   const x=rad*cos(a),y=.265-v*(.223-.091*sin(a)),z=.91*rad*sin(a)-.029
   const r=radius*(.937+.125*cos(j))
   oval(head,j%4?hair:locks,x,y,z,r,r*1.14,r)
   part(head,'curl',j%5?tint(hair,1.19):parting,x,y+.038,z+.035,.627,.464,.752,.087,a,.34*sin(a),true)
  }
  for(let j=-4;j<=4;j++){
   const x=j*.045,y=.163+.027*cos(j*2.7),z=.178-.006*j*j
   oval(head,hair,x,y,z,.052,.061,.041)
   part(head,'curl',locks,x,y+.028,z+.028,.48,.518,.663,0,.28*j,.22*sin(j),true)
  }
  if(i===29)for(let d of [-1,1])for(let j=0;j<24;j++){
   const x=d*(.271+.043*cos(j*2.4)),y=.21-.028*j,z=.061+.093*sin(2.37*j)
   oval(head,j%4?hair:locks,x,y,z,.065,.08,.067)
   part(head,'curl',j%2?locks:hair,x,y+.035,z+.05,1,.91,1,0,0,.185*d)
  }
 }else{
  for(let side of [-1,1]){
   const heavy=side===direction
   const span=1-partX*side*3.83
   const styleName=cut==='part'?(long||i===22?'parting':'sweep'):heavy?'sweep':'parting'
   const narrow=cut==='short'&&!heavy
   if(!long)oval(head,hair,.157*side,.122,.054,.082,.119,.102,.093,0,side*.24)
   for(let j=0;j<4;j++){
    const h=(volume-.085*j)*(narrow?.805:1)
    part(head,styleName,j===1?locks:hair,partX,.023*j-.009,.002-.036*j,side*span*(cut==='short'?.878:long?1:.933),h,heavy?1.055:.965,.077*j,0,
     side*(heavy&&cut==='sweep'?-.1:cut==='part'&&!long?-.14:.018))
   }
   if([0,13,15,30].includes(i)&&heavy)part(head,'quiff',locks,partX,-.012,0,side*span,volume*.947,1.018)
   if(!long&&i!==22)oval(head,hair,.21*side,.077,-.039,.048,.116,.124)
  }
  if(cut==='bangs'||i===10||i===13||i===30){
   const n=cut==='bangs'?9:3
   for(let j=0;j<n;j++){
    const u=(j-(n-1)/2)*.039
    part(head,'fringe',j%3?hair:locks,u+partX*.59,.025*sin(j*4),-.019*Math.abs(u)*7,(j%3===0?-1:1)*.804,.98,1,0,0,i===8?.074:.171)
   }
  }
 }
 if(i===11){
  // Swept crown with loose ends over the ears and nape.
  for(const d of [-1,1]){
   oval(head,hair,.2*d,.01,-.1,.058,.15,.1)
   for(let j=0;j<4;j++)part(head,'tip',j%2?hair:locks,d*(.226-.028*j),-.12-.018*(j%2),-.075-.036*j,.034,.12,.03,0,0,PI+d*(.5-.1*j))
   part(head,'tip',hair,d*.262,.075,.02,.036,.1,.034,0,0,-d*1.9)
  }
  // Bridge the parting and comb the front back over it.
  oval(head,hair,.02,.226,.045,.15,.088,.14)
  for(let j=0;j<6;j++)oval(head,j%2?locks:hair,-.105+.05*j,.236+.012*cos(j*2.1),.092-.004*j,.03,.062,.085,.5,0,.22-.1*j)
 }
 if(i===22){
  oval(head,'93293b',.064,.282,-.025,.102,.048,.096)
  oval(head,hair,.079,.334,-.047,.126,.111,.12)
  part(head,'curl','a73852',.11,.437,.036,.875,.701,.713,0,0,-.29)
 }
 if(i===20)oval(head,'d6bba1',-.018,.169,.133,.17,.035,.061)
}
