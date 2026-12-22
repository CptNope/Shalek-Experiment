import * as T from 'three'

// Loft closed cross-sections along the local Y axis. Each ring defines the
// height, half-width, half-depth, forward offset and optional sideways sweep.
// Weld the seam so a rotating model keeps a continuous highlight.
function loft(rings, sides, fabric=false){
 const positions=[],indices=[],colors=[]
 rings.forEach(([y,w,d,z=0,x=0],j)=>{
  for(let i=0;i<sides;i++){
   const a=i*Math.PI*2/sides
   const ripple=fabric?Math.sin(a*8+y*7)*.016+Math.cos(a*5-y*4)*.019:0
   const r=1+ripple
   positions.push(x+w*r*Math.sin(a),y,z+d*r*Math.cos(a))
   const value=(j===1?.89:1)+ripple*2.1
   colors.push(value,value,value)
   if(j){
    const a=(j-1)*sides+i,b=(j-1)*sides+(i+1)%sides
    indices.push(a,b,a+sides,b,b+sides,a+sides)
   }
  }
 })
 const geometry=new T.BufferGeometry()
 geometry.setAttribute('position',new T.Float32BufferAttribute(positions,3))
 geometry.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 geometry.setIndex(indices)
 geometry.computeVertexNormals()
 return geometry
}

const cuts={
 face:[
  [-.256,0,0,.052],[-.248,.064,.073,.054],[-.223,.114,.117,.049],
  [-.183,.165,.154,.038],[-.132,.201,.181,.028],[-.079,.223,.202,.017],
  [-.009,.234,.216,.004],[.08,.236,.216,-.004],[.147,.218,.192,-.009],
  [.212,.163,.136,-.01],[.258,.076,.064],[.266,0,0]
 ],
 shirt:[
  [.026,0,0],[.027,.176,.114],[.044,.196,.131],[.066,.194,.132],
  [.09,.185,.125],[.112,.19,.131],[.176,.179,.117],[.252,.178,.123],
  [.341,.199,.137],[.417,.219,.131],[.469,.217,.117],
  [.509,.182,.092],[.531,.11,.078],[.533,0,0]
 ],
 thigh:[
  [-.372,0,0],[-.355,.066,.066],[-.308,.074,.076],[-.273,.079,.081],
  [-.253,.077,.078],[-.163,.087,.097],[-.032,.093,.101],[.043,.087,.092],[.085,0,0]
 ],
 shorts:[
  [-.282,0,0],[-.281,.09,.09],[-.263,.091,.091],[-.25,.087,.088],
  [-.155,.092,.098],[-.048,.093,.104],[.045,.089,.093],[.085,0,0]
 ],
 trouser:[
  [-.325,0,0],[-.323,.072,.072],[-.306,.073,.073],[-.292,.069,.071],
  [-.256,.071,.08,-.005],[-.214,.068,.077,-.006],[-.134,.077,.083,-.008],
  [-.08,.077,.08,-.006],[-.031,.073,.073],[.012,.074,.073],[.051,0,0]
 ],
 calf:[
  [-.34,0,0],[-.32,.042,.045],[-.234,.045,.047,-.005],
  [-.144,.056,.063,-.012],[-.091,.059,.065,-.012],[-.044,.056,.055],
  [.004,.058,.06],[.049,.036,.038],[.061,0,0]
 ],
 sleeve:[
  [-.279,0,0],[-.257,.068,.068],[-.227,.072,.076],[-.202,.068,.071],
  [-.144,.079,.08],[-.053,.08,.083],[.001,.078,.079],[.048,.059,.06],[.072,0,0]
 ],
 forearm:[
  [-.24,0,0],[-.228,.041,.043],[-.171,.043,.046],[-.084,.053,.055],
  [-.024,.056,.054],[.025,.047,.047],[.052,0,0]
 ],
 shoe:[
  [-.073,0,0,.037],[-.067,.078,.141,.037],[-.035,.077,.139,.037],
  [-.014,.076,.126,.027],[.009,.071,.097,.006],[.044,.064,.069,-.016],
  [.056,.059,.061,-.017],[.057,0,0,-.017]
 ],
 sole:[
  [-.095,0,0,.037],[-.094,.076,.134,.037],[-.088,.08,.143,.037],
  [-.065,.08,.143,.037],[-.059,.078,.139,.037],[-.058,0,0,.037]
 ],
 lock:[
  [-1,0,0,0,.41],[-.83,.38,.41,.04,.32],[-.58,.73,.67,.07,.13],
  [-.19,.954,.92,.08,-.06],[.14,1,1,0,-.12],[.55,.826,.839,0,-.061],
  [.82,.536,.485],[1,0,0]
 ]
}

export function figureGeometry(kind,close){
 const fabric=['shirt','thigh','shorts','sleeve','trouser'].includes(kind)
 return loft(cuts[kind],close?32:8,fabric)
}
export const shapeNames=Object.keys(cuts)
