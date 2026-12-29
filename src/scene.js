import {makeTeam} from './team.mjs'
import {inflate} from './pack.mjs'
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js'
import {keepStillShadows} from './still-shadows.mjs'
import {cetacean, sealRoute, fishRoute, rayRoute, turtleRoute, turtleBeat, swimPose} from './marine-motion.mjs'
import {makePace,levels} from './pace.mjs'
import {makeClock,ease} from './clock.mjs'
import {lighter,triangles} from './lighter.mjs'
import shade from './shade.json'
import {figure} from './portrait-body.mjs'
import {campus,pads} from './buildings.mjs'
import * as landmark from './landmarks.mjs'
import {makeArea} from './area.mjs'
import * as T from 'three'
const $=s=>document.getElementById(s), V=(...a)=>new T.Vector3(...a), C=c=>new T.Color(c)
const {sin,cos,PI,abs,exp,hypot,pow,max,min,sqrt}=Math, tau=PI*2
let seed=86167
const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296),R=(a=0,b=1)=>a+rand()*(b-a), pick=a=>a[Math.floor(rand()*a.length)]
const scene=new T.Scene, cam=new T.OrthographicCamera(-20,20,12,-12,.1,200)
if(!$('world').getContext('webgl2',{stencil:false,antialias:false,powerPreference:'high-performance'})){document.body.innerHTML='<main style="max-width:460px;margin:20vh auto;padding:30px;color:white"><h1>Shalek Lab</h1><p style="color:white">This 3D map needs WebGL 2. Open it in a browser with hardware acceleration enabled.</p><a style="color:white" href="https://shaleklab.com/">Visit the original map</a></main>';throw new Error("WebGL 2 unavailable")}
const gfx=new T.WebGLRenderer({canvas:$('world'),stencil:false,antialias:false,powerPreference:'high-performance'})
const gl=gfx.getContext(),rendererInfo=gl.getExtension('WEBGL_debug_renderer_info')
const software=rendererInfo&&/SwiftShader|llvmpipe|Software Rasterizer/i.test(gl.getParameter(rendererInfo.UNMASKED_RENDERER_WEBGL))
let warm=false
// Phones, small laptops and machines without a graphics chip begin lighter, then adapt.
let crisp=false,stillAt=0 // a paused map gets one full-size picture
let posing=false // one portrait is cheap to draw, so it stays sharp
const steady=location.hash.includes('best')
const modest=(navigator.deviceMemory||8)<=4||(navigator.hardwareConcurrency||8)<=4||matchMedia('(pointer:coarse)').matches
// Phones that keep up get a finer picture at the top level, still without redrawing shadows.
const handheld=!steady&&matchMedia('(pointer:coarse)').matches
if(handheld)levels[0]={scale:1.3,samples:2,shadow:Infinity}
const pace=makePace({start:steady?0:location.hash.includes('lite')?2:software?4:modest?1:0}),density=()=>min(2,devicePixelRatio,2050/W,sqrt(2450000/(W*H)))*max(pace.now.scale,crisp?levels[0].scale:posing?.8:0)**.5
function applyPace(){
 const {samples}=pace.now
 sheet.dispose();sheet.samples=min(samples,gfx.capabilities.maxSamples)
 for(const mesh of movers)mesh.castShadow=pace.now.shadow<1e4
 for(const map of paints)if(map.anisotropy>1&&pace.level>2){map.anisotropy=1;map.needsUpdate=true}
 gfx.setPixelRatio(density());gfx.setSize(W,H);dirty=true;shadowTime=-1e9
 if(warm&&pace.level)savePaint()
}
// Checking each program in turn forces the browser to compile them one by one.
gfx.debug.checkShaderErrors=steady
gfx.shadowMap.enabled=true
gfx.shadowMap.type=software?T.PCFShadowMap:T.PCFSoftShadowMap
const hemi=new T.HemisphereLight(0xfff7ec,0xb2c3de,2.06), sun=new T.DirectionalLight(0xffeed3,2.18)
sun.position.set(-10,29,7)
Object.assign(sun.shadow.camera,{left:-20,right:20,top:18,bottom:-18,near:.5,far:70})
sun.shadow.mapSize.setScalar(software?1024:1536); sun.shadow.normalBias=.028;sun.shadow.bias=-.00024;sun.castShadow=true
scene.add(sun,hemi)
const clay=new T.MeshLambertMaterial(), gloss=new T.MeshLambertMaterial(),lit=new T.MeshBasicMaterial(),windows=new T.MeshLambertMaterial(),materials=[clay,gloss,lit,windows],parts=new Map,update=[]
import shapes from './sculpts.json'
const forms={}
for(const [key,{v,i}] of Object.entries(shapes)){
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(v,3))
 geo.setIndex(i);geo.computeVertexNormals();forms[key]=geo
}
forms.Canopy=landmark.crown
// Painted swatches, prepared by paint-tiles.mjs. A flat tint stands in until each one decodes.
const loading=[]
const paints=[PAINTS].map((src,i)=>{
 const flat=document.createElement('canvas');flat.width=flat.height=1
 const c=flat.getContext('2d');c.fillStyle=['#b9ba78','#dcbda3','#4a6d3a','#506a77','#838486'][i];c.fillRect(0,0,1,1)
 const map=new T.Texture(flat);map.wrapS=map.wrapT=i<4?T.MirroredRepeatWrapping:T.RepeatWrapping;map.anisotropy=4;map.needsUpdate=true
 const img=new Image();img.src=src
 loading.push(img.decode().then(()=>{map.dispose();map.image=img;map.needsUpdate=true;dirty=true},()=>{}))
 return map
})
const groundShade=new Image();groundShade.src=GROUNDSHADE;loading.push(groundShade.decode().then(()=>{
 poolCtx.resetTransform();poolCtx.globalAlpha=.62;poolCtx.globalCompositeOperation='multiply';poolCtx.drawImage(groundShade,0,0,1536,1152)
 poolCtx.globalAlpha=1;poolCtx.globalCompositeOperation='source-over';footprintTexture.needsUpdate=true
},()=>{}))
const [fieldPaint,dunePaint,leafPaint,stonePaint,dryPaint]=paints
const shadeWash=new T.MeshLambertMaterial(),leafWash=shadeWash.clone(),rockWash=shadeWash.clone(),scaleWash=shadeWash.clone(),cellWash=shadeWash.clone(),stromaWash=shadeWash.clone(),hotWash=shadeWash.clone(),discWash=shadeWash.clone()
for(let [m,n] of [[shadeWash,1],[leafWash,2],[rockWash,3],[scaleWash,4],[gloss,5],[cellWash,6],[stromaWash,7],[hotWash,8],[discWash,9]]){
 m.userData.wash=n
 if(!materials.includes(m))materials.push(m)
}

// A separate wash sits just under the planted geometry. It stays in the same
// world coordinates as the ground and is independent of the camera.
const pools=document.createElement('canvas')
pools.width=1536;pools.height=1152
const poolCtx=pools.getContext('2d')
poolCtx.fillStyle='white';poolCtx.fillRect(0,0,1536,1152)
const footprintTexture=new T.CanvasTexture(pools)
footprintTexture.flipY=false
function poolAt(x,z,w,h,a,opacity,rect=false){
 const b=poolCtx
 b.setTransform(40,0,0,40,768,576);b.translate(x+.051,z-.034);b.rotate(-a)
 b.fillStyle='#182039'
 for(let j=0;j<3;j++){
  const width=w*(1.35-j*.22),depth=h*(1.35-j*.21)
  b.globalAlpha=opacity*[.28,.53,.61][j]
  b.beginPath()
  if(rect)b.roundRect(-width,-depth,width*2,depth*2,.068)
  else b.ellipse(.023*sin(z*4+j),.026*cos(3*x-j),width,depth,0,0,tau)
  b.fill()
 }
}


const dusk={value:0}
// Baked shade travels in the red channel of a shape's colour: whole steps of two,
// fifteen in all, on top of the colour itself. It costs no extra data per corner.
const HUSH='varying float hush;\n',readHush=`#include <color_vertex>
 hush=0.;
 #if defined(USE_COLOR)||defined(USE_INSTANCING_COLOR)
  hush=floor(vColor.r*.5);vColor.r-=hush*2.;hush/=15.;
 #endif`
const palette={tick:{value:0},footprint:{value:footprintTexture},dusk,paperWash:{value:dryPaint},meadow:{value:fieldPaint},beachSand:{value:dunePaint},canopy:{value:leafPaint},slate:{value:stonePaint}}
const pigmentGL=`uniform sampler2D paperWash,meadow,beachSand,canopy,slate;
uniform float dusk;
vec3 srgbInk(vec3 color){return sRGBTransferEOTF(vec4(max(vec3(0.),color),1.)).rgb;}
vec3 paintRGB(vec3 color){return sRGBTransferOETF(vec4(max(vec3(0.),color),1.)).rgb;}
`
// Save the directional light's existing shadow sample. Night continues to use
// the physically shaded pass, including window emission and the crater light.
function shadowSample(shader){
 const chunk=T.ShaderChunk.lights_fragment_begin.replace(/directLight\.color \*= (.*getShadow\( directionalShadowMap.*);/, 'paintVisibility = $1; directLight.color *= paintVisibility;')
 shader.fragmentShader=shader.fragmentShader.replace('#include <lights_fragment_begin>', 'float paintVisibility=1.0;\n'+chunk)
}
function bindSurface(mat){
 const kind=mat.userData.wash||0
 mat.customProgramCacheKey=()=> 'gouache'+kind
 mat.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,palette);shadowSample(shader)
  shader.vertexShader=HUSH+'uniform float tick;varying vec3 brushCoords;varying vec3 localGrain;varying float clump;\n'+shader.vertexShader.replace('#include <color_vertex>',readHush).replace('#include <begin_vertex>',`#include <begin_vertex>
   localGrain=position;
   brushCoords=position;clump=.5;
   #ifdef USE_INSTANCING
     brushCoords=(instanceMatrix*vec4(position,1.)).xyz;
     vec3 seat=instanceMatrix[3].xyz;
     #if PAINTKIND==2
       clump=fract(sin(dot(seat.xz,vec2(41.3,17.9)))*24634.6);
       // Gusts roll across the island. The crowns lean and their leaves flutter.
       float gust=.5+.5*sin(seat.x*.55+seat.z*.38-tick*1.15);
       float lift=max(0.,seat.y-.45);
       vec3 wind=vec3(.055*gust+.016*sin(tick*2.6+seat.x*5.+position.y*2.),.012*sin(tick*3.1+seat.z*6.+position.x*3.),.022*gust*sin(tick*1.7+seat.z*3.));
       wind*=smoothstep(0.,.5,lift+.1)*(1.+.25*position.y);
       mat3 seatScale=mat3(instanceMatrix);
       transformed+=vec3(dot(wind,seatScale[0])/dot(seatScale[0],seatScale[0]),dot(wind,seatScale[1])/dot(seatScale[1],seatScale[1]),dot(wind,seatScale[2])/dot(seatScale[2],seatScale[2]));
     #elif PAINTKIND==6
       // Cells swell in slow waves through the tissue; a few are about to divide.
       float own=fract(sin(dot(seat,vec3(12.9,78.2,37.7)))*43758.5);
       float swell=.035*sin(tick*1.25+seat.x*1.4+seat.y*1.1);
       swell+=step(.9,own)*.13*pow(.5+.5*sin(tick*.9+own*60.),3.);
       transformed*=1.+swell;
     #elif PAINTKIND==8
       float own=fract(sin(dot(seat,vec3(12.9,78.2,37.7)))*43758.5);
       float hot=smoothstep(5.3,5.9,seat.y);
       transformed*=1.+(.05+.1*hot)*sin(tick*(1.7+2.*own)+own*40.);
       transformed.y+=hot*.22*sin(tick*2.3+own*30.);
     #endif
   #endif`.replaceAll('PAINTKIND',String(kind)))
  shader.fragmentShader=HUSH+pigmentGL+'\nvarying vec3 brushCoords; varying vec3 localGrain; varying float clump;\n'+shader.fragmentShader
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
    vec3 pos=brushCoords;
    vec2 uvp=pos.xz+vec2(.393,-.874)*pos.y;
    float tooth=texture2D(paperWash,uvp*1.31).r-.5;
    float wash=texture2D(paperWash,vec2(-uvp.y,uvp.x)*.424).r-.5;
    vec3 baseInk=paintRGB(diffuseColor.rgb);
    vec3 wn=inverseTransformDirection(normal,viewMatrix);
    float rim=1.-abs(dot(normal,geometryViewDir));
    float lightVal=dot(wn,normalize(vec3(-.425,.856,.296)))+.32*tooth+.52*wash;
    float detail=max(fwidth(lightVal)*.44,.023);
    float halfTone=smoothstep(.18-detail,.243+detail,lightVal);
    float sunTone=smoothstep(.723-detail,.79+detail,lightVal);
    float cool=1.-smoothstep(-.37,-.226,lightVal);
    float up=smoothstep(.42,.82,wn.y);
    float inkShadow=1.-smoothstep(.116,.87,paintVisibility+wash*.26);
    vec3 burnt=baseInk*vec3(.654,.654,.754)+vec3(.052,.031,.049);
    vec3 body=mix(burnt,baseInk*vec3(.99,.966,.953),halfTone);
    body=mix(body,baseInk*vec3(1.02,1.001,.97)+vec3(.029,.023,.019),sunTone);
    body=mix(body,burnt*vec3(.82,.867,.964),cool*.72);
    vec3 painted=body;
    float edgeGain=.23;
    #if PAINTKIND==2
      // Each rounded clump: shaded foot, mid green, then a sunlit cap of small dabs.
      vec3 leaf=texture2D(canopy,uvp*.36+localGrain.xz*.03).rgb;
      float dab=leaf.g-.42;
      float own=fract(sin(dot(floor(pos.xz*1.4+.3*wash),vec2(12.9,78.2)))*43758.5);
      float lit3=lightVal+.75*dab-.05;
      float bright=clamp(smoothstep(.3,.66,baseInk.g)*.62+.62*own-.2-(pos.x>.9&&pos.z<.1&&pos.x<6.?.34:0.),0.,1.);
      // The western wood is a patchwork: deep green hollows under olive and lime crowns.
      float west=smoothstep(-2.,-2.35,pos.x)*smoothstep(.1,.5,pos.z);
      bright=mix(bright,clump<.58?.04:clump<.8?.5:1.,west);
      vec3 foot=mix(vec3(.075,.225,.19),vec3(.165,.35,.185),bright);
      vec3 mid=mix(vec3(.15,.335,.2),vec3(.4,.57,.19),bright);
      vec3 cap=mix(vec3(.31,.485,.2),vec3(.71,.81,.28),bright);
      if(baseInk.b>.42&&baseInk.g>.66){foot=vec3(.36,.53,.27);mid=vec3(.53,.68,.36);cap=vec3(.69,.79,.47);west=0.;}
      foot=mix(foot,foot*vec3(1.35,1.02,.8),west);mid=mix(mid,mid*vec3(1.2,.99,.85),west);cap=mix(cap,cap*vec3(1.02,.95,.88),west);
      if(baseInk.b>baseInk.r*1.6&&west<.5){foot=vec3(.06,.2,.21);mid=vec3(.125,.36,.32);cap=vec3(.27,.53,.38);}
      painted=mix(foot,mid,smoothstep(.12-detail,.2+detail,lit3));
      painted=mix(painted,cap,smoothstep(.62-detail,.7+detail,lit3));
      painted=mix(painted,cap*1.12,.6*smoothstep(.93-detail,.99+detail,lit3));
      edgeGain=.3;
    #elif PAINTKIND==3
      vec2 axis=vec2(pos.x+.18*pos.z,.62*pos.z-1.03*pos.y);
      vec3 stone=texture2D(slate,axis*.167).rgb;
      if(pos.x>6.6&&pos.z<-.43&&pos.y>.47){
       float crown=max(smoothstep(3.0,5.0,pos.y+2.98*(stone.g-.4)+wash),.62*smoothstep(.35,2.3,pos.x-10.7-.35*(pos.z+5.1)+1.6*(stone.g-.4))*smoothstep(.7,1.5,pos.y));
       vec3 shale=mix(mix(stone,vec3(.344,.517,.512),.236),vec3(.252,.254,.361)+(stone-.365)*vec3(.34,.56,.57),crown*.844);
       float whorl=texture2D(slate,axis*.154+vec2(.264,.37)).g;
       vec3 coolRock=mix(vec3(.223,.34,.394),vec3(.198,.203,.295),crown);
       float poolMark=1.-smoothstep(.321,.367,whorl+.087*tooth);
       painted=mix(mix(shale,body,.091),coolRock,.565*poolMark)*(.879+.126*halfTone+.044*sunTone);
       painted+=vec3(.029,.019,.013)*(1.-halfTone);
       painted*=mix(vec3(.74,.72,.86),vec3(1.07,1.08,1.06),smoothstep(-.12,.42,dot(wn,normalize(vec3(-.8,.35,.5)))+.25*wash));
       // Broad basalt cells with darker nuclei follow the flank of the cone.
       if(pos.y>.7){
        vec2 q=vec2(atan(pos.z+5.12,pos.x-10.72)*2.1,pos.y*1.32)+.16*vec2(wash,tooth);
        vec2 id=floor(q);float skin=9.,nucleus=9.;
        for(int gx=-1;gx<=1;gx++)for(int gy=-1;gy<=1;gy++){
         vec2 g=id+vec2(gx,gy);
         vec2 j=fract(sin(vec2(dot(g,vec2(127.1,311.7)),dot(g,vec2(269.5,183.3))))*43758.5453);
         vec2 d=(q-g-.2-.6*j)*vec2(1.12,.86);
         float k=length(d)/(.29+.15*j.x);
         if(k<skin){skin=k;nucleus=length(d-.03)/(.1+.05*j.y);}
        }
        float membrane=1.-smoothstep(.94,1.03,skin),seedling=1.-smoothstep(.9,1.08,nucleus);
        painted=mix(painted,painted*vec3(.8,.83,.9),.62*membrane);
        painted=mix(painted,painted*vec3(.66,.68,.79),.75*seedling);
       }
      }else painted=mix(body,stone,.46);
      edgeGain=.134;
    #elif PAINTKIND==1
      vec3 slip=texture2D(beachSand,uvp*.27).rgb;
      painted=mix(body,body*slip*1.37,.22);
      edgeGain=.112;
    #elif PAINTKIND==4
      float dye=texture2D(beachSand,uvp*.73).g;
      painted*=.814+dye*.28;
      painted+=vec3(.098,.052,.003)*sunTone;
    #elif PAINTKIND==5
      // Painted inclusions and a broad broken crescent on translucent cells.
      vec3 pool=texture2D(slate,uvp*.49).rgb;
      float blue=smoothstep(.138,.31,baseInk.b-max(baseInk.r,baseInk.g));
      float rich=smoothstep(.12,.54,baseInk.r-baseInk.b);
      vec3 hue=baseInk*vec3(.98,.962,1.05);
      vec3 core=mix(hue*vec3(.58,.501,.665),hue,.4+.6*halfTone);
      vec3 bright=mix(vec3(1.,.872,.633),vec3(.461,.663,1.),blue);
      float seed=pool.g-.401;
      float cellVal=lightVal+seed*.68;
      vec3 cell=mix(core*.83,hue*vec3(1.15,1.11,1.09),smoothstep(.36-detail,.391+detail,cellVal));
      cell=mix(cell,bright,(.13+blue*.12)*sunTone);
      vec3 rn=normal+vec3(tooth*.34,wash*.46,0.);
      vec2 xy=rn.xy;
      float glint=length((xy-vec2(-.324,.448))*vec2(1.,1.36));
      float dim=length((xy-vec2(-.197,.292))*vec2(1.,1.18));
      float mark=(1.-smoothstep(.367,.421,glint))*smoothstep(.254,.307,dim);
      float dotLight=1.-smoothstep(.081,.145,length((xy-vec2(.139,.534))*vec2(1.,1.33)));
      float lower=length((xy-vec2(.31,-.385))*vec2(1.14,1.));
      float curl=(1.-smoothstep(.298,.34,lower))*smoothstep(.31,.37,length(xy-vec2(.148,-.268)));
      cell=mix(cell,bright,clamp(.39*mark+.52*dotLight+.304*curl,0.,1.)*smoothstep(.29,.61,rn.z));
      // A deep swath of indigo in the lower part of the blue mass.
      float cobalt=blue*(1.-smoothstep(.49,.736,baseInk.r));
      float skirt=1.-smoothstep(.984,2.504,pos.y+1.41*seed);
      float cap=1.-smoothstep(.64,.959,baseInk.b);
      vec3 indigo=mix(vec3(.141,.104,.23),vec3(.117,.154,.437),smoothstep(.22,.79,cellVal));
      cell=mix(cell,indigo,skirt*cobalt*cap*.65);
      cell*=1.-.146*cobalt*(1.-.47*halfTone);
      cell+=vec3(.072,.031,.021)*rich*halfTone;
      float jewel=rich*smoothstep(.595,.818,baseInk.r);
      float disc=length(xy+vec2(.026,.032))+.224*seed+.13*tooth;
      float feather=clamp(fwidth(disc)*.77,.042,.178);
      float arc=smoothstep(.389-feather,.485+feather,disc)*(1.-smoothstep(.657-feather,.748+feather,disc));
      vec3 goldPaint=mix(vec3(.972,.418,.169),vec3(1.,.924,.522),smoothstep(.3,.59,baseInk.g));
      vec3 glaze=mix(cell*.66,cell,smoothstep(-.28,.31,xy.y-xy.x));
      glaze=mix(glaze,goldPaint,.788*arc);
      glaze=mix(glaze,vec3(1.,.973,.799),.745*mark+.72*dotLight);
      cell=mix(cell,glaze,jewel*.95);
      painted=mix(body,cell,.932);
      edgeGain=.315;
    #elif PAINTKIND==6||PAINTKIND==8
      // Painted cell: dark membrane, flat body, pale nucleus and a wet glint.
      float warm=step(baseInk.b,baseInk.r);
      float lum=dot(baseInk,vec3(.3,.45,.25));
      vec2 disk=normal.xy;
      float ring=length(disk);
      float soft=max(fwidth(ring)*.8,.03);
      vec3 deep=baseInk*mix(vec3(.4,.42,.62),vec3(.9,.5,.24),warm);
      vec3 pale=mix(vec3(.66,.74,1.),vec3(1.,.93,.62),warm);
      float glowing=mix(.12,1.,smoothstep(.14,.3,lum));
      float shade=smoothstep(.1-detail,.2+detail,lightVal+.1*wash);
      vec3 cell=mix(mix(deep,baseInk,.42),baseInk*1.06,shade);
      float core=length((disk-vec2(-.1,.17))*vec2(1.,1.08))+.16*wash+.05*tooth;
      float inner=1.-smoothstep(.43-soft,.43+soft,core);
      float halo=smoothstep(.4,.5,core)*(1.-smoothstep(.56,.7,core));
      cell=mix(cell,deep,.22*halo);
      cell=mix(cell,mix(baseInk*1.1,pale,.36*glowing),inner*.86);
      float arc=smoothstep(.26,.31,core)*inner*smoothstep(.0,.2,disk.y-disk.x-.16);
      cell=mix(cell,pale,.5*arc*glowing);
      float spark=1.-smoothstep(.1,.1+soft*1.4,length((disk-vec2(-.24,.36))*vec2(1.,1.25)));
      cell=mix(cell,mix(pale,vec3(1.),.45),.85*spark*glowing);
      cell=mix(cell,deep*vec3(.72,.72,.86),smoothstep(.76-soft,.9+soft,ring+.08*tooth)*.9);
      painted=cell;
      edgeGain=.12;
    #elif PAINTKIND==9
      // Blood cell: a rounded ring, a darker dimple and wet highlights.
      float rad=length(localGrain.xz)+.018*wash;
      float rf=max(fwidth(rad)*.8,.02);
      vec2 tilt9=normal.xy;float lean=length(tilt9);
      vec3 deep9=baseInk*vec3(.66,.42,.42),pale9=mix(baseInk,vec3(1.,.93,.72),.62);
      vec3 disc9=mix(baseInk*vec3(.86,.72,.74),baseInk*vec3(1.08,1.06,1.03),smoothstep(-.12,.34,dot(normal,normalize(vec3(-.3,.62,.6)))-.35+.1*wash));
      disc9=mix(disc9,deep9,(1.-smoothstep(.45-rf,.45+rf,rad))*.8);
      disc9=mix(disc9,baseInk*vec3(.96,.8,.78),(1.-smoothstep(.2-rf,.2+rf,length(localGrain.xz-vec2(-.07,.1))))*.75);
      float upper=dot(tilt9,normalize(vec2(.5,.8))),under=dot(tilt9,normalize(vec2(-.8,-.5)));
      float band=smoothstep(.55,.6,rad);
      disc9=mix(disc9,pale9,band*smoothstep(.5,.56,upper)*(1.-smoothstep(.76,.82,upper))*.95);
      disc9=mix(disc9,mix(baseInk,pale9,.5),band*smoothstep(.42,.48,under)*(1.-smoothstep(.62,.68,under))*.8);
      disc9=mix(disc9,deep9,smoothstep(.86,.95,lean)*.75);
      painted=disc9;
      edgeGain=.1;
    #elif PAINTKIND==7
      // Fibroblast: a tapered outline, long lit flank and a plum nucleus.
      float across=(localGrain.y-.13*sin(localGrain.x*2.6))/max(.06,1.-pow(abs(localGrain.x),1.7));
      float fw=max(fwidth(across)*.7,.04);
      vec3 skin=mix(baseInk*vec3(.8,.74,.84),baseInk*1.04,smoothstep(-.42-fw,-.3+fw,across+.5*wash));
      skin=mix(skin,vec3(.93,.81,.8),.5*smoothstep(.22-fw,.28+fw,across+.4*wash)*(1.-smoothstep(.56-fw,.64+fw,across))*(1.-smoothstep(.55,.8,abs(localGrain.x))));
      float nuc=length(vec2((localGrain.x-.02)*3.1,(localGrain.y+.01)*2.5));
      float nf=max(fwidth(nuc)*.7,.04);
      skin=mix(skin,vec3(.52,.36,.46),(1.-smoothstep(.98-nf,.98+nf,nuc))*.85);
      skin=mix(skin,vec3(.7,.5,.58),(1.-smoothstep(.42-nf,.46+nf,length(vec2((localGrain.x+.05)*3.1,(localGrain.y-.07)*2.7))))*.8);
      skin=mix(skin,vec3(.36,.25,.37),smoothstep(.8-fw,.88+fw,abs(across))*.8);
      painted=skin*(.9+.1*halfTone);
      edgeGain=.2;
    #else
      // Warm architectural whites, lilac shadow planes, dark red paths.
      float cream=smoothstep(.72,.94,min(min(baseInk.r,baseInk.g),baseInk.b));
      vec3 chalk=mix(vec3(.622,.577,.562),vec3(.958,.932,.877),.62*halfTone+.38*up);
      painted=mix(painted,chalk,.79*cream);
      float clayRed=smoothstep(.24,.414,baseInk.r-baseInk.g)*(1.-smoothstep(.58,.704,baseInk.r));
      painted=mix(painted,baseInk*vec3(1.15,1.037,1.03)*(.8+.167*halfTone+.058*sunTone),clayRed*.92);
    #endif
    // Shade baked in Blender: cool and deep where little sky is visible.
    float den=clamp(hush+.12*wash*step(.01,hush),0.,1.);
    #if PAINTKIND==2
     painted*=mix(vec3(1.),vec3(.52,.63,.66),den*den);
    #elif PAINTKIND==6||PAINTKIND==7
     painted*=mix(vec3(1.),vec3(.3,.28,.52),smoothstep(.12,1.,den));
    #else
     painted*=mix(vec3(1.),vec3(.62,.58,.72),den*den);
    #endif
    float ridge=smoothstep(.564,.848,rim+.39*tooth);
    painted=mix(painted,painted*vec3(.39,.39,.62)+vec3(.014,.019,.042),ridge*edgeGain);
    vec3 coolWash=painted*vec3(.756,.769,.845)+vec3(.029,.019,.036);
    painted=mix(painted,coolWash,inkShadow*.77);
    painted*=1.+.156*tooth+.097*wash;
    vec3 dayInk=mix(srgbInk(painted),outgoingLight,.069);
    vec3 nightInk=mix(outgoingLight,outgoingLight*(.58+.42*painted/max(baseInk,vec3(.11))),.48);
    #if PAINTKIND==8
      nightInk=srgbInk(painted)*1.02; // molten cells light themselves
    #endif
    #if PAINTKIND==9
      nightInk=mix(nightInk,srgbInk(painted)*vec3(.42,.4,.6),.75); // keep the dimple readable at night
    #endif
    outgoingLight=mix(dayInk,nightInk,dusk);
    #include <opaque_fragment>`.replaceAll('PAINTKIND',String(kind)))
 }
}


let parent=null
function group(x=0,y=0,z=0){
 const g=new T.Group; (parent||scene).add(g);g.position.set(x,y,z);return g
}
function batch(g,fn){
 const save=parent;parent=g;fn();parent=save
}
let water=false // set while the water itself is being built
// The river runs from the north-east shore to a pool sunk into the island.
const pool={x:3.42,z:.06,w:1.02,d:.86,y:.09},river=[[5.5,-2.72],[5.05,-2.2],[4.7,-1.66],[4.36,-1.14],[4.04,-.6]]
const inPool=(x,z)=>{const u=(x-pool.x)/pool.w,v=(z-pool.z)/pool.d,a=Math.atan2(v,u);return hypot(u,v)/(1+.06*sin(3*a)+.04*cos(5*a))}
const toRiver=(x,z)=>{
 let d=9
 for(let i=1;i<river.length;i++){
  const [a,b]=river[i-1],[c,e]=river[i],u=c-a,v=e-b,t=min(1,max(0,((x-a)*u+(z-b)*v)/(u*u+v*v)));d=min(d,hypot(x-a-u*t,z-b-v*t))
 }
 return d
}
function obj(geo,c,x=0,y=0,z=0,w=1,h=1,d=1,m=clay){
 if(!parent&&(geo===forms.Cell||geo===forms.Canopy||geo===forms.Spindle||geo===forms.Basalt||geo===forms.Corpuscle)&&y-h<.72&&y>0&&w>.072)poolAt(x,z,w,d,0,.262)
 const mesh=new T.Mesh(geo,m);mesh.position.set(x,y,z);mesh.scale.set(w,h,d);mesh.userData.color=C(c)
 // Keep a clearing so the curved towers and the wedge stay in view.
 if(!parent&&(m===leafWash||c===0x6c4737||c===0xb5c954)&&(hypot(x-2.1,(z-3.75)*.85)<.82||hypot(x-.35,(z-4.75)*.9)<.6||inPool(x,z)<1.24||toRiver(x,z)<.36))return mesh
 if(!parent&&!water&&y<.8&&y>.3&&(inPool(x,z)<1.03||toRiver(x,z)<.2))return mesh
 if(parent)parent.add(mesh)
 else {if(!parts.has(geo))parts.set(geo,materials.map(()=>[]));parts.get(geo)[materials.indexOf(m)].push(mesh)}
 return mesh
}
// Still models are merged into one indexed mesh per paint. Sharing vertices and
// materials keeps both the merge and every later frame light.
const tinted=new Map
function sharedPaint(m){
 if(!tinted.has(m)){const mat=m.clone();mat.vertexColors=true;if(m===windows)mat.emissive=windows.emissive;tinted.set(m,mat)}
 return tinted.get(m)
}
const nm=new T.Matrix3(),pt=V()
function merge(list){ // [geometry, matrix, colour or null to keep its own]
 let nv=0,ni=0
 for(const [g] of list){nv+=g.attributes.position.count;ni+=g.index?g.index.count:g.attributes.position.count}
 const P=new Float32Array(nv*3),N=new Float32Array(nv*3),K=new Float32Array(nv*3),I=nv>65535?new Uint32Array(ni):new Uint16Array(ni)
 let v=0,k=0
 for(const [g,m,c] of list){
  const {position:p,normal:n,color}=g.attributes,ix=g.index,flip=m.determinant()<0;nm.getNormalMatrix(m)
  for(let i=0;i<p.count;i++){
   const at=(v+i)*3
   pt.fromBufferAttribute(p,i).applyMatrix4(m);P[at]=pt.x;P[at+1]=pt.y;P[at+2]=pt.z
   pt.fromBufferAttribute(n,i).applyNormalMatrix(nm);N[at]=pt.x;N[at+1]=pt.y;N[at+2]=pt.z
   if(c){K[at]=c.r;K[at+1]=c.g;K[at+2]=c.b}else{K[at]=color.getX(i);K[at+1]=color.getY(i);K[at+2]=color.getZ(i)}
  }
  const count=ix?ix.count:p.count
  for(let i=0;i<count;i++){const j=flip?i-i%3+[0,2,1][i%3]:i;I[k++]=v+(ix?ix.getX(j):j)}
  v+=p.count
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.BufferAttribute(P,3));geo.setAttribute('normal',new T.BufferAttribute(N,3));geo.setAttribute('color',new T.BufferAttribute(K,3))
 geo.setIndex(new T.BufferAttribute(I,1));return geo
}
function combine(a,m,g){
 const geo=merge(a.map(o=>{o.updateMatrix();return [o.geometry,o.matrix,o.userData.color]}))
 const mesh=new T.Mesh(geo,sharedPaint(m));mesh.userData.packed=m;mesh.castShadow=mesh.receiveShadow=m!==lit;g.add(mesh)
}
// Groups that never move are merged again by paint and by area, so close-ups skip the rest of the map.
function settle(){
 const all=[],still=new Map
 scene.updateMatrixWorld()
 scene.traverse(o=>{if(o.isMesh&&o.userData.packed&&o.parent!==scene&&o.material===sharedPaint(o.userData.packed)&&!o.children.length)all.push([o,o.matrixWorld.clone()])})
 for(let i=0;i<14&&all.length;i++){
  for(const fn of update)fn(i*7.37+.6)
  scene.updateMatrixWorld()
  for(let j=all.length;j--;){const [o,was]=all[j];let seen=true;for(let p=o;p;p=p.parent)seen&&=p.visible;if(!seen||o.matrixWorld.elements.some((v,k)=>abs(v-was.elements[k])>1e-5))all.splice(j,1)}
 }
 const seat=V()
 for(const [o,m] of all){
  seat.setFromMatrixPosition(m);const key=materials.indexOf(o.userData.packed)+'/'+Math.floor((seat.x+20)/8)+'/'+Math.floor((seat.z+14)/9)
  if(!still.has(key))still.set(key,[]);still.get(key).push([o,m])
 }
 for(const list of still.values()){
  const paint=list[0][0].userData.packed,mesh=new T.Mesh(merge(list.map(([o,m])=>[o.geometry,m,null])),sharedPaint(paint))
  mesh.castShadow=mesh.receiveShadow=paint!==lit;scene.add(mesh)
  for(const [o] of list){o.removeFromParent();o.geometry.dispose()}
 }
 // Drop groups that merging left empty, innermost first.
 const bare=[];scene.traverse(o=>{if(o.isGroup)bare.push(o)})
 for(const o of bare.reverse())if(!o.children.length&&o.parent)o.removeFromParent()
}
// Everything that moves in one piece (cable cars, birds, fish, planes, dragon joints)
// shares one draw per paint. Each piece keeps its own place in the scene graph.
const crews=[],movers=[]
function enlist(){
 const sets=new Map
 scene.updateMatrixWorld()
 scene.traverse(o=>{
  if(!o.isMesh||o.isInstancedMesh||o.children.length||!(o.userData.packed&&o.parent!==scene||o.userData.silhouette))return
  const key=o.material.uuid+o.castShadow;if(!sets.has(key))sets.set(key,[]);sets.get(key).push(o)
 })
 for(const parts of sets.values()){
  if(parts.length<2)continue
  const {material,castShadow,receiveShadow}=parts[0],shared=[...tinted.values()].includes(material)
  let nv=0,ni=0;for(const {geometry:g} of parts){nv+=g.attributes.position.count;ni+=g.index.count}
  // A paint also used outside this set gets its own copy, or three.js would switch its program back and forth every frame.
  let elsewhere=false;scene.traverse(o=>{if(o.isMesh&&o.material===material&&!parts.includes(o))elsewhere=true})
  const own=!shared&&elsewhere&&material.isMeshLambertMaterial,paint=shared||own?material.clone():material
  if(own){paint.onBeforeCompile=material.onBeforeCompile;paint.customProgramCacheKey=material.customProgramCacheKey;if(material.emissive)paint.emissive=material.emissive}
  if(shared){if(material.emissive)paint.emissive=material.emissive;if(paint.isMeshLambertMaterial)bindSurface(paint)}
  const mesh=new T.BatchedMesh(parts.length,nv,ni,paint)
  mesh.frustumCulled=false;mesh.sortObjects=false;mesh.castShadow=castShadow;mesh.receiveShadow=receiveShadow
  for(const o of parts){mesh.setMatrixAt(mesh.addInstance(mesh.addGeometry(o.geometry)),o.matrixWorld);o.isMesh=false;o.material=null}
  scene.add(mesh);crews.push({mesh,parts});if(castShadow)movers.push(mesh)
 }
 scene.matrixWorldAutoUpdate=false // the frame loop updates it once, before placing the crews
}
// Far away, repeated shapes swap to a lighter outline made by snapping
// neighbouring corners together. The painted shading hides the change.
const lod=[]
function thin(){
 const made=new Map
 scene.traverse(o=>{
  if(!o.isInstancedMesh||!materials.includes(o.material)||triangles(o.geometry)<75||triangles(o.geometry)*o.count<6000)return
  const g=o.geometry;if(!made.has(g))made.set(g,lighter(g,.4))
  if(triangles(made.get(g))<triangles(g)*.8)lod.push([o,g,made.get(g)])
 })
}
let light3d=null
function detail(far){
 const tiny=far&&zoom<1.75&&(pace.level>=4||min(W,H)<520&&(handheld||pace.level>0))&&!crisp,want=tiny?2:far?1:0
 if(want===light3d)return
 light3d=want
 if(tiny)rough()
 for(const l of lod)l[0].geometry=l[tiny&&l[3]?3:far?2:1]
}
// The lightest mode draws a very small picture. Details under a pixel are
// folded together here, the first time that mode is needed.
function rough(){
 if(rough.done)return;rough.done=true
 const made=new Map
 for(const l of lod){const of=l[1].userData.of||l[1];if(!made.has(of))made.set(of,lighter(of,.8,.4));if(triangles(made.get(of))>7)l[3]=l[1].userData.of?shell(made.get(of)):made.get(of)}
}
function pack(g){
 for(let m of materials){
   const a=g.children.filter(o=>o.isMesh&&o.material===m)
   if(a.length){combine(a,m,g);g.remove(...a)}
 }
}
function finish(){
 materials.forEach((m,i)=>{
   let rest=[]
   parts.forEach((arr,geo)=>{
    const a=arr[i]
    if(a.length<5){rest.push(...a);return}
    // Large sets are split by area so that close-ups only draw what is near.
    const areas=new Map,split=triangles(geo)*a.length>15000
    for(const o of a){const key=split?Math.floor((o.position.x+20)/8):0;if(!areas.has(key))areas.set(key,[]);areas.get(key).push(o)}
    for(const list of areas.values()){
     const mesh=new T.InstancedMesh(geo,m,list.length)
     list.forEach((o,j)=>{o.updateMatrix();mesh.setMatrixAt(j,o.matrix);mesh.setColorAt(j,o.userData.color)})
     mesh.castShadow=mesh.receiveShadow=m!==lit;scene.add(mesh)
    }
   })
   if(rest.length)combine(rest,m,scene)
 })
 parts.clear()
}
const cube=new T.BoxGeometry(),ball=new T.SphereGeometry(1,11,8),ball14=new T.SphereGeometry(1,16,10),stone=new T.DodecahedronGeometry(1),leaf=new T.IcosahedronGeometry(1,0),cone=new T.ConeGeometry(1,1,8),cylinder=new T.CylinderGeometry(1,1,1,14)
const box=(x,y,z,w,h,d,c,m)=>obj(cube,c,x,y,z,w,h,d,m)
const orb=(x,y,z,w,h,d,c,m)=>obj(ball,c,x,y,z,w,h,d,m)
const rock=(x,y,z,w,h,d,c,m)=>obj(stone,c,x,y,z,w,h,d,m)
const cyl=(x,y,z,r,h,c,m)=>obj(cylinder,c,x,y,z,r,h,r,m)
function rod(a,b,r,c,m,geo=cylinder){
 const u=V(...a),v=V(...b),mid=u.clone().lerp(v,.5)
 const o=obj(geo,c,...mid,r,u.distanceTo(v),r,m)
 o.quaternion.setFromUnitVectors(V(0,1,0),v.sub(u).normalize());return o
}
const curve=(pts,loop=false)=>new T.CatmullRomCurve3(pts.map(p=>V(...p)),loop)
function tube(path,r,c,m=clay,n=60){
 obj(new T.TubeGeometry(path,n,r,7,path.closed),c,0,0,0,1,1,1,m)
}
const white=0xf4efe3,iron=0x24405a,red=0xed432d,gold=0xffad23,wood=0xa76040,glass=0x506775, sand=0xefceb0
// Control points measured on the 1920 x 1176 illustration, at sea level.
// At the reference angle x=960+50*xWorld, y=665+33*zWorld-37.56*(height-.24).
const isles=[[0,0,6.7,6.5],[-11.43,-5.04,6,5.5],[11,-4,5.25,4.2],[-10.19,8.21,6,4.5],[-.78,8.06,1.38,.92],[1.51,7.99,.66,.59],[-5.2,11.48,.49,.37],[-14.03,11.269,.81,.819],[-13.751,12.942,.657,.564]]
const traces=[
 [[646,719],[681,687],[686,634],[726,584],[757,565],[803,548],[845,494],[905,481],[969,460],[1010,465],[1057,446],[1094,453],[1124,493],[1188,513],[1211,552],[1257,583],[1282,620],[1320,682],[1311,714],[1264,734],[1279,762],[1242,787],[1144,824],[1094,863],[1027,873],[964,857],[915,887],[858,890],[820,867],[765,860],[735,827],[683,797],[652,787],[642,758]],
 [[75,605],[113,567],[144,529],[195,483],[215,433],[270,395],[342,375],[476,353],[551,383],[616,427],[650,456],[658,500],[686,528],[673,556],[623,571],[597,609],[565,620],[525,656],[505,660],[470,686],[430,689],[371,684],[333,670],[263,685],[203,693],[161,679],[127,677],[88,654],[93,630],[72,625]],
 [[1232,478],[1261,437],[1310,412],[1357,386],[1428,364],[1513,339],[1575,367],[1633,409],[1695,438],[1739,491],[1727,530],[1714,559],[1688,602],[1647,628],[1616,633],[1581,663],[1520,665],[1497,637],[1443,639],[1416,625],[1373,631],[1350,600],[1302,579],[1271,554],[1257,508]],
 [[163,984],[176,940],[207,901],[239,872],[298,828],[345,814],[393,819],[447,797],[484,810],[529,803],[579,832],[625,835],[657,857],[703,875],[731,914],[755,933],[742,974],[721,1006],[668,1037],[638,1072],[571,1073],[535,1088],[489,1081],[452,1101],[394,1091],[348,1092],[309,1070],[260,1063],[213,1032],[179,1021]]
]
const shoreN=512,shores=new Uint8Array(shoreN*4)
traces.forEach((pts,id)=>{
 const [x,z,w,d]=isles[id],points=pts.map(([u,v])=>[((u-960)/50-x)/w,((v-665)/33-z)/d])
 const samples=[]
 for(let j=0;j<shoreN;j++){
  const a=j*tau/shoreN,dx=cos(a),dz=sin(a)
  let radius=0
  points.forEach(([X,Z],i)=>{
   let [u,v]=points[(i+1)%points.length],den=dx*(v-Z)-dz*(u-X)
   if(abs(den)<1e-8)return
   const t=(X*dz-Z*dx)/den
   if(t>=0&&t<=1)radius=max(radius,(X*v-Z*u)/den)
  })
  samples.push(radius)
 }
 for(let j=0;j<shoreN;j++){
  let a=j*tau/shoreN,r=0
  for(let k=-6;k<=6;k++)r+=samples[(j+shoreN+k)%shoreN]*(7-abs(k))/49
  shores[id*shoreN+j]=Math.round((r+.009*sin(22*a+2*id)+.005*sin(38*a+id)-.34)*195)
 }
})
// The surf reaches past the widest shelves.
const surf=shores.map((v,j)=>Math.floor(j/shoreN)===1?min(255,v+9*exp(-((((j%shoreN)*tau/shoreN-2.25)/.72)**2))):v)
const profileTexture=new T.DataTexture(surf,shoreN,4,T.RedFormat)
profileTexture.wrapS=T.RepeatWrapping;profileTexture.minFilter=profileTexture.magFilter=T.LinearFilter;profileTexture.needsUpdate=true
function coast(a,id){
 if(id>=4)return 1+.065*sin(3*a+id)+.048*cos(5*a-id)+.033*sin(9*a+2*id)+.017*sin(16*a+id)
 const j=(a/tau%1+1)%1*shoreN,i=Math.floor(j),f=j-i
 return .34+(shores[id*shoreN+i]*(1-f)+shores[id*shoreN+(i+1)%shoreN]*f)/195
}
function insideLand(id,x,z){
 const [u,v,w,d]=isles[id],s=(x-u)/w,t=(z-v)/d
 return hypot(s,t)/coast(Math.atan2(t,s),id)
}

const coastLoop=` float dist=30.,nearest=-1.;
 for(int i=0;i<9;i++){
 vec4 b=isles[i];vec2 q=(p-b.xy)/b.zw;float r=length(q);
 if(r<1.+7./b.z){
 float a=atan(q.y,q.x),k=float(i);
 float edge=1.+.065*sin(3.*a+k)+.048*cos(5.*a-k)+.033*sin(9.*a+2.*k)+.017*sin(16.*a+k);
 if(i<4)edge=.34+texture2D(outline,vec2(a/6.2831853+.5/512.,(k+.5)*.25)).r*(255./195.); float gap=(r-edge)*b.w;if(gap<dist){dist=gap;nearest=k;}}}
`
const uniforms={coastMap:{value:null},sea:{value:new T.Vector4(0,0,20,15)},outline:{value:profileTexture},paperWash:palette.paperWash,t:{value:0},dark:{value:0},isles:{value:isles.map(i=>new T.Vector4(...i))}}
const ocean=new T.Mesh(new T.PlaneGeometry(280,280),new T.ShaderMaterial({uniforms,
vertexShader:`varying vec2 p;
void main(){vec4 pos=modelMatrix*vec4(position,1.);p=pos.xz;gl_Position=projectionMatrix*viewMatrix*pos;}`,
fragmentShader:`varying vec2 p;
uniform sampler2D paperWash,outline,coastMap;uniform vec4 isles[9],sea;uniform float t,dark;
float hash(vec2 q){vec3 p3=fract(vec3(q.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
float noise(vec2 q){vec2 i=floor(q),f=fract(q); f=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
void main(){
 #ifdef SAVED
 vec4 shore=texture2D(coastMap,(p-sea.xy)/sea.zw*.5+.5);
 float dist=shore.r*4.-1.,nearest=shore.g>.5?0.:-1.;
 if(abs(p.x-sea.x)>sea.z||abs(p.y-sea.y)>sea.w)dist=30.;
 #else
 ${coastLoop} #endif
 float u=t*.258;
 float n=noise(p*.68+u*.1), h=noise(p*1.44-u*.17);
 float w=noise(p*vec2(1.8,5.)+vec2(.3,u));
 float a=dist+.272*(n-.5)+.106*(h-.5)+.037*(w-.5);
 float pigment=texture2D(paperWash,p*vec2(.08,.14)).r-.5;
 // Broad lake-blue wash, interrupted by painted turquoise tidal shelves.
 vec3 c=vec3(.217,.52,.686);
 c+=.011*(noise(p*.218-u*.043)-.5)+.007*(n-.5)+.023*pigment;
 float lip=.359+.131*sin(7.*n+1.35*u)+.185*(h-.5);
 float shelf=1.-smoothstep(lip,lip+.038,a);
 c=mix(c,vec3(.47,.72,.785)+.024*(h-.5),shelf*.96);
 float foam=.108+.048*sin(6.*h+t*1.51)+.077*(n-.5);
 c=mix(c,vec3(.869,.953,.997),.975*(1.-smoothstep(foam,foam+.027,a)));
 // Lacy surf slides up and down the bathing beach. Its width tapers at both ends.
 vec2 home=(p-isles[0].xy)/isles[0].zw;float bearing=atan(home.y,home.x);bearing+=bearing<0.?6.2831853:0.;
 // White foam breaks against the cells on the south shore.
 float south=smoothstep(1.62,1.72,bearing)*(1.-smoothstep(1.97,2.08,bearing));
 if(south>.001&&nearest==0.){
  float froth=a+.1*(h-.5)+.05*sin(t*1.1+bearing*30.);
  c=mix(c,vec3(.47,.74,.81),1.-smoothstep(.86*south,.86*south+.03,froth));
  c=mix(c,vec3(.9,.965,1.),1.-smoothstep(.6*south,.6*south+.025,froth));
 }
 float bay=smoothstep(2.93,3.2,bearing)*(1.-smoothstep(3.95,4.3,bearing));
 if(bay>.001&&nearest==0.){
  // The raised beach hides the first stretch of water on its far side, so reach further there.
  float wash=bay*(.5+.62*smoothstep(.1,.75,-home.y/length(home))+.13*sin(t*.55+bearing*9.)+.05*sin(t*.9+bearing*21.));
  vec2 net=mat2(.65,.76,-.76,.65)*p*3.3+vec2(.35*sin(t*.4+p.x*2.),.3*cos(t*.33+p.y*2.));
  vec2 cellAt=floor(net);float hole=9.;
  for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
   vec2 g=cellAt+vec2(i,j),q=net-g-vec2(hash(g),hash(g+17.));hole=min(hole,length(q*vec2(1.,1.7))+.18*hash(g+5.));
  }
  float edge=a+.16*(h-.5),reach=edge+.16*hole-.05;
  c=mix(c,vec3(.44,.72,.8),1.-smoothstep(wash+.09*bay,wash+.09*bay+.03,edge));
  c=mix(c,vec3(.92,.975,1.),(1.-smoothstep(wash,wash+.03,reach))*max(smoothstep(.27,.33,hole),1.-smoothstep(.05,.12,edge)));
 }
 // Small isolated strokes drift out from the shoreline, thinning on the return.
 vec2 grid=p*vec2(.895,1.007),tile=floor(grid);
 float id=hash(tile),cycle=sin(u*2.52+id*31.);
 vec2 v=fract(grid)-.5+.07*vec2(cycle,cos(u+id*41.));
 mat2 m=mat2(.887,.463,-.463,.887);
 if(id>.49)v=m*v;else v=v*m;
 float halo=length(v*vec2(1.08,1.42))+.021*(w-.5);
 float fleck=1.-smoothstep(.14+.189*id,.164+.189*id,halo+.052*cycle);
 float gate=smoothstep(.188,.29,a)*(1.-smoothstep(.833,1.01,a))*smoothstep(.535,.673,id);
 c=mix(c,vec3(.472,.724,.792),fleck*gate*.93);
 float dab=length((v+vec2(.032,.058))*vec2(1.1,1.62));
 c=mix(c,vec3(.908,.964,1.),(1.-smoothstep(.112,.131,dab+.061*cycle))*smoothstep(.02,.188,a)*(1.-smoothstep(.24,.5,a))*smoothstep(.372,.64,id));
 float flash=smoothstep(.76,.934,noise(p*vec2(1.52,9.2)-vec2(.07*u,.34*u))*.73+w*.27);
 c+=vec3(.49,.62,.62)*flash*(.048+.081*dark);
 c*=mix(vec3(1.),vec3(.133,.295,.51),dark);

 gl_FragColor=sRGBTransferEOTF(vec4(c,1.));}`}))
ocean.rotation.x=-PI/2;ocean.renderOrder=1;scene.add(ocean) // after the islands, so water behind them is never painted
// Mottled sand, volcanic rock and the blue cellular tissue on the west coast.
const groundTools=`  float randAt(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
  float brush(vec2 p){
    vec2 g=floor(p),uv=fract(p);uv=uv*uv*(3.-2.*uv);
    return mix(mix(randAt(g),randAt(g+vec2(1,0)),uv.x),mix(randAt(g+vec2(0,1)),randAt(g+1.),uv.x),uv.y);
  }
  float bank(vec2 p,vec2 a,vec2 b){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.));}
  float lawnAt(vec2 p,vec4 e){return (length((p-e.xy)/e.zw)-1.)*min(e.z,e.w);}
  // The infected west meets healthy sand along this line, read off the drawing.
  float frontier(vec2 p){
   float z=p.y,x=-8.75;
   x=mix(x,-8.95,smoothstep(4.5,5.5,z));x=mix(x,-9.5,smoothstep(5.5,6.8,z));x=mix(x,-10.35,smoothstep(6.6,7.6,z));
   x=mix(x,-10.9,smoothstep(7.5,8.8,z));x=mix(x,-10.2,smoothstep(9.2,11.,z));x=mix(x,-8.6,smoothstep(10.9,13.,z));
   return p.x-x;
  }
  // Whole cells overlap along that line. x: slate, y: in-between grey, z: nucleus, w: ring highlight.
  vec4 border(vec2 p){
   vec4 res=vec4(1.-smoothstep(-.012,.012,frontier(p)),0.,0.,0.);
   vec2 q=p*vec2(1.65,1.85),id=floor(q);
   for(int layer=0;layer<3;layer++)for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
    vec2 g=id+vec2(i,j);float own=randAt(g+21.7);
    if(int(own*3.)!=layer)continue;
    vec2 c=g+.5+.5*(vec2(randAt(g+3.1),randAt(g+8.6))-.5),d=q-c;
    float at=frontier(c/vec2(1.65,1.85)),lot=randAt(g+33.3),r=(.5+.16*randAt(g+5.5))*(1.+.05*sin(atan(d.y,d.x)*3.+own*30.)),k=length(d)/r;
    if(abs(at)>1.5)continue;
    bool stray=lot>.8,mid=abs(at)<.5&&lot<.3;
    if(abs(at)>.55&&!stray)continue;
    float body=1.-smoothstep(.965,1.035,k),slate=at<0.?1.:0.;
    if(stray&&at>0.)slate=1.;
    if(stray&&at<0.)mid=true;
    res=mix(res,vec4(slate,mid?1.:0.,0.,stray?1.:.35),body);
    res.z=mix(res.z,1.,(1.-smoothstep(.36,.42,k))*(stray||lot>.45?1.:0.));
   }
   return res;
  }
  // Rounded tissue cells: x is the body, y its nucleus, z a shaded lower edge.
  vec3 tissue(vec2 p,float fill){
   vec2 id=floor(p);vec3 best=vec3(0.);float near=9.;
   for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
    vec2 g=id+vec2(i,j);float own=randAt(g+7.3);
    if(own>fill)continue;
    vec2 c=g+.5+.56*(vec2(randAt(g+1.7),randAt(g+4.1))-.5);
    vec2 d=(p-c)*vec2(1.,1.13);
    float wobble=1.+.07*sin(atan(d.y,d.x)*3.+own*40.),r=(.36+.2*randAt(g+9.2))*wobble,k=length(d)/r;
    if(k<near){
     near=k;float w=.045;
     best.x=1.-smoothstep(1.-w,1.+w,k);
     best.y=1.-smoothstep(.36-w,.36+w,length(d-vec2(.02,.0)*r)/r);
     best.z=smoothstep(.76,.8,k)*(1.-smoothstep(.9,.94,k))*smoothstep(.15,.4,d.y/r-.35*d.x/r);
    }
   }
   return best;
  }
`
// The colour of the ground at xz. It never changes, so lighter modes paint it once.
const groundPaint=island=>`   float ink=brush(xz*2.4)+.27*brush(xz*6.5);
   float wet=brush(xz*1.28);
   vec2 place=xz+.087*vec2(wet,ink);
   vec3 sandTone=texture2D(beachSand,place*.181).rgb;
   vec3 grassTone=texture2D(meadow,place*.169).rgb;
   vec3 stoneTone=texture2D(slate,place*.171).rgb;
   vec3 tone=sandTone;vec4 edge=vec4(0.);
   if(${island}==0){
     float beach=length((xz+vec2(4.09,1.87))*vec2(.424,.567))-.31*ink;
     float coast=smoothstep(.68,.736,beach);
     vec2 washPoint=(xz-vec2(-.23,2.48))*vec2(.264,.412);
     float patchDist=length(washPoint)-.424*wet-.21*ink;
     float lawn=1.-smoothstep(.789,.865,patchDist);
     float path=smoothstep(.6,.68,wet+.16*ink);
     vec3 field=mix(grassTone,vec3(.878,.823,.702),.38*path);
     field=mix(field,vec3(.756,.753,.422),.61*lawn);
     field=mix(field,vec3(.921,.87,.803),.808*smoothstep(.644,.735,ink+.083*wet)*(1.-lawn));
     tone=mix(sandTone,field,coast);
     // Bare earth shows between the snow and the trees.
     float bankAt=min(bank(xz,vec2(3.1,-4.3),vec2(2.55,-3.2)),min(bank(xz,vec2(2.55,-3.2),vec2(1.55,-1.95)),min(bank(xz,vec2(2.55,-3.2),vec2(3.2,-2.9)),min(bank(xz,vec2(3.2,-2.9),vec2(3.75,-2.3)),min(bank(xz,vec2(3.75,-2.3),vec2(3.72,-1.5)),min(bank(xz,vec2(3.72,-1.5),vec2(3.3,-.98)),bank(xz,vec2(1.55,-1.95),vec2(1.3,-1.55))))))));
     bankAt+=.14*(ink-.6)+.1*(wet-.5);
     tone=mix(tone,vec3(.768,.56,.432),1.-smoothstep(.27,.285,bankAt));
     tone=mix(tone,vec3(.675,.445,.345),(1.-smoothstep(.12,.135,bankAt+.05*sin(xz.x*9.+xz.y*5.)))*.85);
     // Clear green lawns lie on pale sand around the campus, each with a fine darker edge.
     vec2 yard=(xz-vec2(-.35,2.95))/vec2(4.1,3.05);
     float campus=1.-smoothstep(.86,1.02,length(yard)+.16*(ink-.6)+.1*(wet-.5));
     vec2 q=xz+.09*vec2(sin(xz.y*3.1),sin(xz.x*2.7));
     float turf=min(min(min(lawnAt(q,vec4(-2.35,1.75,.98,.78)),lawnAt(q,vec4(-2.6,3.05,.6,.72))),min(lawnAt(q,vec4(-1.55,4.1,.98,.6)),lawnAt(q,vec4(-1.15,.98,.85,.4)))),
      min(min(lawnAt(q,vec4(1.1,1.35,1.12,.6)),lawnAt(q,vec4(-.35,2.72,.58,.5))),min(lawnAt(q,vec4(1.75,2.95,1.,.75)),lawnAt(q,vec4(.75,4.55,1.12,.62)))));
     vec3 pale=mix(sandTone,vec3(.905,.79,.69),.85);
     pale=mix(pale,vec3(.85,.83,.7),.6*smoothstep(.78,.82,ink));
     tone=mix(tone,pale,campus*.92);
     vec3 grass=mix(vec3(.7,.725,.37),grassTone,.12);
     tone=mix(tone,vec3(.6,.6,.33),1.-smoothstep(.035,.05,turf));
     tone=mix(tone,grass,1.-smoothstep(.0,.015,turf));
   }
   if(${island}==2){
     tone=mix(stoneTone,vec3(.267,.389,.434),.23);
   }
   if(${island}==3){
     edge=border(xz);float east=1.-edge.x;
     tone=mix(stoneTone+vec3(.042,.056,.037),sandTone,east);
   }
   if(${island}==1||${island}==3)tone*=vec3(.994,.998,1.016);
   // Two sizes of cell overlap, as they do in the drawing.
   float slab=0.;
   if(${island}==2)slab=1.;
   if(${island}==3)slab=edge.x;
   // Settle the brushwork underneath so the cells read first.
   if(${island}!=0)tone=mix(tone,mix(vec3(.872,.772,.668),${island}==3?vec3(.335,.482,.54):vec3(.292,.405,.452),slab),mix(.5,${island}==3?.72:.36,slab));
   vec3 big=tissue(xz*vec2(1.25,1.42)+3.7,.62),small=tissue(xz*vec2(2.1,2.4)+11.,.36);
   vec3 cellSand=tone*mix(vec3(1.),vec3(1.045,1.035,1.03),big.x);
   cellSand*=1.-vec3(.05,.075,.09)*big.z-vec3(.075,.115,.14)*big.y;
   cellSand*=mix(vec3(1.),vec3(1.03,1.02,1.01),small.x)-vec3(.04,.06,.07)*small.z-vec3(.06,.1,.125)*small.y;
   vec3 cellSlate=tone*mix(vec3(1.),vec3(1.1,1.13,1.13),big.x)*(1.-.17*big.z)*(1.-vec3(.27,.23,.18)*big.y);
   cellSlate*=mix(vec3(1.),vec3(.9,.925,.95),small.x)*(1.-.12*small.z)*(1.-vec3(.2,.17,.13)*small.y);
   float strength=${island}==0?.55*(1.-smoothstep(.02,.09,tone.g-tone.r)):1.;
   tone=mix(tone,mix(cellSand,cellSlate,slab),strength);
   if(${island}==3){
    tone=mix(tone,mix(vec3(.765,.705,.64),vec3(.585,.63,.625),edge.x),.8*edge.y);
    tone*=1.+.1*edge.w*edge.x*(1.-edge.y);
    tone=mix(tone,edge.x>.5&&edge.y<.5?vec3(.255,.39,.45):vec3(.73,.58,.49),.75*edge.z);
   }
`
const groundNear={value:true}
const landMats=Array.from({length:4},(_,island)=>{
 const mat=new T.MeshLambertMaterial({vertexColors:true})
 mat.customProgramCacheKey=()=> 'atoll'+island+(mat.defines?.SAVED?'s':'')+(mat.defines?.FINE?'f':'')
 mat.onBeforeCompile=shader=>{
  Object.assign(shader.uniforms,palette,mat.userData.saved)
  shader.fragmentShader=pigmentGL+shader.fragmentShader
  shader.vertexShader='varying vec3 atollPos;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n atollPos=position;')
  shader.fragmentShader=`varying vec3 atollPos;
  uniform sampler2D footprint;
  #ifdef SAVED
  uniform sampler2D ground;uniform vec4 plot;
  #endif
  #ifdef FINE
  uniform bool freshGround;
  #endif
  #if defined(FINE)||!defined(SAVED)
  ${groundTools}
  #endif
  `+shader.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   vec2 xz=atollPos.xz;
   if(${island}==0&&atollPos.y>.3){
    vec2 basin=(xz-vec2(3.42,.06))/vec2(1.02,.86);float turn=atan(basin.y,basin.x);
    if(length(basin)<1.+.06*sin(3.*turn)+.04*cos(5.*turn))discard;
   }
   vec3 inkBase=paintRGB(diffuseColor.rgb);
   float grain=texture2D(paperWash,xz*.695).r-.5;
   float shelf=smoothstep(.28,.412,atollPos.y);
   // The best quality keeps both: the saved picture for the whole map, fresh paint up close.
   vec3 inkTone;float slateSide;
   #ifdef SAVED
    vec4 saved=texture2D(ground,(xz-plot.xy)/plot.zw*.5+.5);inkTone=saved.rgb;slateSide=saved.a;
   #endif
   #ifdef FINE
   if(freshGround)
   #endif
   #if defined(FINE)||!defined(SAVED)
   {
    ${groundPaint(island)}
    inkTone=tone;slateSide=edge.x;
   }
   #endif
   if(${island}==0)shelf*=smoothstep(.32,.456,atollPos.y);
   if(${island}==2)inkBase=mix(vec3(.19,.181,.298),texture2D(slate,xz*.171).rgb,.24);
   if(${island}==3)inkBase=mix(inkBase,vec3(.174,.205,.334),slateSide);
   vec3 dry=mix(inkBase,inkTone,shelf*.984);
   dry*=1.+grain*.118;
   diffuseColor.rgb=srgbInk(dry);


   `)
  shadowSample(shader)
  shader.fragmentShader=shader.fragmentShader.replace('#include <opaque_fragment>',`
   float exposure=smoothstep(.28,.79,inverseTransformDirection(normal,viewMatrix).y);
   float cover=1.-smoothstep(.035,.896,paintVisibility+.137*grain);
   vec3 paint=dry*mix(vec3(.753,.714,.739),vec3(.997,1.006,1.012),exposure);
   vec3 cool=mix(paint*vec3(.772,.763,.854),vec3(.242,.215,.351),.095);
   paint=mix(paint,cool,.449*cover);
   float contact=texture2D(footprint,xz*vec2(1./38.4,1./28.8)+.5).r;
   vec3 stain=mix(paint*vec3(.716,.667,.69),vec3(.251,.164,.337),.097);
   paint=mix(stain,paint,.064+.936*contact);
   outgoingLight=mix(srgbInk(paint),outgoingLight,.036+.964*dusk);
   #include <opaque_fragment>`)
 }
 return mat
})
function groundBand(geo,i,c){
 const col=new Float32Array(geo.attributes.position.count*3)
 for(let j=0;j<col.length;j+=3)C(c).toArray(col,j)
 geo.setAttribute('color',new T.BufferAttribute(col,3))
 const mesh=new T.Mesh(geo,landMats[i]);mesh.receiveShadow=true;scene.add(mesh)
}

function strip(f,n,c,island=-1){
 const v=[],ix=[]
 for(let i=0;i<=n;i++)v.push(...f(i*tau/n,0),...f(i*tau/n,1))
 for(let i=0;i<n*2;i+=2)ix.push(i,i+1,i+2,i+2,i+1,i+3)
 const geo=new T.BufferGeometry;geo.setAttribute('position',new T.Float32BufferAttribute(v,3));geo.setIndex(ix);geo.computeVertexNormals();if(island>=0&&island<4)groundBand(geo,island,c);else obj(geo,c,0,0,0,1,1,1,island>=4?clay:c===0xff5608||c===0x794230?clay:rockWash)
}
function rim(id,a,s,y){
 const [x,z,w,d]=isles[id],r=coast(a,id)*s
 return [x+w*r*cos(a),y,z+d*r*sin(a)]
}
const green=0xb6bf77
isles.forEach(([x,z,w,d],i)=>{
 let top=[green,0xd3b699,0x435565,0xdfbda5][i]||green
 let profile=[[1.005,-.13],[1,.14],[.987,.24],[.962,.34],[.928,.46],[.889,.49],[0,.49]]
 const colors=[0xae826b,0xdbab90,sand,i===2?0x566074:i?0xd5a48b:0x99ad60,top,top]
 if(i===4||i===5||i===6)colors.splice(3,3,0xc59277,0xf2d1b3,0xf2d1b3);if(i>=7)colors.splice(0,6,0x37425b,0x26354c,0x435462,0x435365,0x496571,0x496571);if(i===2)colors.splice(0,3,0x302d45,0x75606c,0x64566a)
 for(let j=0;j<6;j++)strip((a,k)=>{let [s,y]=profile[j+k];const depth=(j+k);return rim(i,a,s+(depth>0&&depth<5?.014*sin(a*18+depth)+.012*cos(25*a+i):0),y+(depth<5?.04*sin(13*a+depth*.3)+.025*cos(21*a):0))},i<4?256:52,colors[j],i)
 for(let j=0;j<(i<4?44:0);j++){
  let a=R(0,tau),[px,,pz]=rim(i,a,R(.959,1.028),0),r=R(.035,.148)*(i<4?1:.59)
  if(j%3===0)r*=1.163
  obj(forms.Dune,i===2?pick([0x524962,0x433854]):pick([0xbf9376,0xd2a483,0xf1c8a6,0xcf9777]),px,.03,pz,r*1.18,r*R(.41,.878),r,i===2?rockWash:shadeWash).rotation.y=a
 }
})

// Rounded shelves step down to the water. Their tops share the ground's paint,
// so only the scalloped edges show. The west shore of the cancer island is widest.
const westShore=a=>exp(-(((a-2.25)/.72)**2))
{
 const shelf=[[0,0],[.88,0],[.95,-.1],[.985,-.3],[1,-.62],[.97,-1]]
 const tones=[[0xdcb795,0xc99b7c,0xb08066],[0xe3c2a5,0xcfa288,0xb38770],[0x55536c,0x43415c,0x322f4b],[0xe0bd9f,0xcb9d82,0xaf826b]].map(t=>t.map(C))
 const spin=[0,0,0,0].map((_,id)=>j=>{const v=sin(j*127.1+id*311.7)*43758.5453;return v-Math.floor(v)})
 for(let id=0;id<4;id++){
  const pos=[],col=[],ix=[],[cx,cz,w,d]=isles[id],h=spin[id]
  const pad=(a,r,out,top,drop,color,k)=>{
   const [x,,z]=rim(id,a,1),R0=hypot(x-cx,z-cz),s=1-(r-out)/R0,X=cx+(x-cx)*s,Z=cz+(z-cz)*s,n=22,o=pos.length/3
   shelf.forEach(([q,y],ring)=>{
    for(let j=0;j<n;j++){
     const b=j*tau/n,e=q*r*(1+.06*sin(b*3+k)+.035*sin(b*5+k*2))
     pos.push(X+e*cos(b),top+y*drop,Z+e*sin(b)*.9)
     C(0xffffff).copy(color).multiplyScalar(1-.3*max(0,-y-.2)).toArray(col,col.length)
     if(ring){const i=o+ring*n+j,i2=o+ring*n+(j+1)%n;ix.push(i-n,i2-n,i,i2-n,i2,i)}
    }
   })
  }
  const count=[58,54,46,54][id]
  for(let tier=2;tier>=0;tier--)for(let j=0;j<count;j++){
   const k=j+tier*200,a=(j+.5*(tier%2)+.7*(h(k)-.5))/count*tau,west=id===1?westShore(a):0
   if(h(k+900)>[.94,.8,.62][tier]+west)continue
   pad(a,.2+.24*h(k+300)+.12*west,[-.1,.0,.05][tier]+.05*h(k+600)+[.06,.17,.27][tier]*west,[.474,.31,.16][tier]+.03*h(k+500),[.3,.3,.3][tier],tones[id][tier],k)
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(col,3))
  geo.setIndex(ix);geo.computeVertexNormals()
  const mesh=new T.Mesh(geo,landMats[id]);mesh.receiveShadow=mesh.castShadow=true;scene.add(mesh)
 }
}

// Red circulation routes and moving cells
// Red and golden blood cells: smooth round discs with a dimple on each side.
const routes=[],corpuscles=[]
const discShape=(around,steps)=>{
 const side=Array.from({length:steps+1},(_,i)=>{const r=sin(i/steps*PI/2);return [r,.78*sqrt(max(0,1-r*r))*(.24+1.9*r*r-1.06*r**4)]})
 return new T.LatheGeometry([...side.map(([r,y])=>new T.Vector2(r,-y)),...side.slice(0,-1).reverse().map(([r,y])=>new T.Vector2(r,y))],around)
}
function road(xz,loop=true,count=5,shown=null){
 routes.push(curve(xz.map(([x,z])=>[x,.492,z]),loop).getPoints(110)) // keeps plants off the route
 if(shown)xz=shown
 const path=curve(xz.map(([x,z])=>[x,.492,z]),loop)
 tube(path,.084,0x963634);tube(curve(xz.map(([x,z])=>[x,.513,z]),loop),.071,0xb13e39)
 const len=path.getLength()
 for(let j=0;j<count;j++){
  const ph=rand(),r=R(.168,.225)
  corpuscles.push({r:r*1.2,color:[0xef9f25,0xd5301f,0xf0b63a,0xe2401f][j%4],at:t=>path.getPointAt((q=>loop?q:.5-.5*cos(q*tau))((ph+t*.48/len)%1),pt),ph})
 }
}

const onMap=p=>p.map(([x,y])=>[(x-960)/50,(y-655.6)/33]),trail=(p,count,loop=true,shown=null)=>road(onMap(p),loop,count,shown&&onMap(shown))
trail([[649,739],[684,684],[730,679],[798,695],[844,669],[864,641],[830,614],[867,570],[891,514],[970,482],[1069,475],[1112,534],[1192,579],[1234,629],[1291,615],[1299,693],[1229,719],[1177,753],[1128,815],[1053,846],[951,846],[890,856],[826,858],[748,829],[677,795]],13)
trail([[864,641],[916,635],[977,648],[1052,708],[1111,725],[1177,753]],4,false)
trail([[798,695],[787,765],[812,809],[868,825],[902,852]],1,false)
trail([[844,669],[916,674],[976,704],[1008,762],[970,795],[937,790],[893,776],[848,753],[844,717],[882,697],[917,706],[956,737],[934,752],[882,721]],2,false,[[844,669],[868,661],[900,663],[928,675],[945,692],[958,698],[945,701],[935,708],[924,711],[912,709],[903,703],[888,699]])
trail([[917,706],[948,698],[976,704]],1,false,[[882,713],[898,721],[925,718],[943,722],[952,728],[946,736],[962,744],[975,748],[986,761],[998,770],[1002,777],[993,790],[972,799]])
// Smaller paths join every building and the sign, traced from the drawing.
for(const p of [[[958,698],[972,698]],[[911,697],[908,706]],[[970,718],[961,724],[952,728]],[[946,736],[938,740],[931,748],[929,755],[922,760],[900,766]],
 [[877,718],[879,728],[892,734],[906,743],[913,754],[920,761]],[[878,726],[868,733],[852,730]],[[929,755],[940,757],[955,751],[967,754],[972,764],[968,780]],[[962,744],[960,751]],
 [[986,708],[996,715],[1000,724],[996,734],[994,746]],[[1002,777],[1012,770],[1034,769]],[[1018,770],[1021,758]],[[904,783],[920,791],[932,791],[942,797],[955,805],[972,806]],[[842,760],[857,767],[872,767]],[[832,736],[832,750]]]){
 const line=onMap(p),n=p.length*6
 tube(curve(line.map(([x,z])=>[x,.489,z]),false),.066,0x963634,clay,n);tube(curve(line.map(([x,z])=>[x,.506,z]),false),.055,0xb13e39,clay,n)
}
trail([[179,531],[207,455],[324,412],[542,397],[602,444],[653,502],[618,542],[596,575],[534,597],[468,582],[411,568],[361,593],[290,614],[248,628],[191,626],[145,595],[140,561]],13)
trail([[146,597],[214,643],[279,652],[405,675],[490,658],[534,597]],3,false)
trail([[217,965],[201,926],[228,886],[318,850],[382,817],[434,814],[495,844],[551,817],[637,844],[705,898],[733,939],[701,992],[655,1041],[559,1051],[486,1066],[398,1050],[341,990],[262,984]],11)
trail([[559,1051],[493,1035],[451,982],[485,941],[577,931],[634,922],[679,941],[687,981],[665,1030],[634,1047]],3,false)
trail([[1300,464],[1360,414],[1520,407],[1625,421],[1698,469],[1710,524],[1667,568],[1575,588],[1447,581],[1379,536],[1328,510]],9)
function arrange(x,z,X,Z,angle,scale,fn,vertical=scale){
 const anchor=group(X,.49,Z),inner=group(-x,-.49,-z)
 anchor.add(inner);anchor.rotation.y=angle;anchor.scale.set(scale,vertical,scale)
 batch(inner,fn);pack(inner);return anchor
}
function free(x,z,r){return !routes.some(path=>path.some(v=>(v.x-x)**2+(v.z-z)**2<r*r))}
function tree(x,z,h,y=.47){
 if(!parent&&y<.6)poolAt(x,z,.424*h,.391*h,x,.32)
 const a=h*.33
 cyl(x,y+h*.32,z,h*.056,h*.67,0x6c4737)
 const pine=rand()<.17
 if(pine){
  for(let j=0;j<3;j++){
   let r=h*(.316-.051*j)
   obj(forms.Fir,[0x27543b,0x39692e,0x69903c][j],x,y+h*(.525+j*.19),z,r,h*.27,r,leafWash).rotation.y=x+1.6*j
  }
 }else{
  let color=pick([0x365b32,0x7e992e,0x254734,0xa0b733,0x2f6034,0x557d2c,0x77972e])
  // Deep blue-green crowns gather beside the slope and shade the other groves.
  const own=sin(x*12.99+z*78.23)*43758.5453,teal=own-Math.floor(own)<(x>.9&&z<.2?.6:.3)
  if(teal)color=[0x1d5a50,0x276558,0x1f4f4d][Math.floor(abs(own*7))%3]
  obj(forms.Canopy,color,x,y+h*.681,z,a,h*.393,a,leafWash).rotation.y=x*5
  for(let j=0;j<3;j++){
   let q=x*3+j*2.4
   obj(forms.Canopy,C(color).multiplyScalar(teal?.92+.16*j:1.07+.26*j),x+a*.53*cos(q),y+h*(.68+j*.094),z+a*.53*sin(q),a*.65,a*.69,a*.64,leafWash).rotation.y=q
  }
  for(let j=0;j<5;j++){
   let q=j*2.4+z
   obj(leaf,0xb5c954,x+.66*a*cos(q),y+h*(.94+.052*sin(2*q)),z+.7*a*sin(q),a*.248,a*.103,a*.146,leafWash).rotation.y=-q
  }
 }
}

for(let i=0;i<650;i++){
 let a=R(0,tau),s=R(.54,.897),[x,,z]=rim(0,a,s)
 if((x<-1.6&&z<.49&&z>-3.52)||(x>2.6&&x<5.37&&z>-1.38&&z<1.48)||(x>-3.32&&x<1&&z>3.34)||(x>-.4&&x<3.12&&z< -2.9)||(z>3.75&&z<4.94&&x>-2.45&&x<1.42)||(z<-.98&&x<.9&&x>-5.1)||(z>-.5&&z<4.02&&x>-3.4&&x<3.12)||(x>3&&z>1.79)||(z<-.42&&x>1&&x<4.3&&z>-3.47)||!free(x,z,.32))continue
 tree(x,z,R(.21,.598))
}
// Two dense groves fill the ground on either side of the earth bank by the slope.
{
 const keep=seed,edge=[[3.1,-4.3],[2.55,-3.2],[1.55,-1.95]],spur=[[2.55,-3.2],[3.2,-2.9],[3.75,-2.3],[3.72,-1.5],[3.3,-.98]],planted=[]
 const near=(x,z,line)=>line.slice(1).reduce((d,[c,e],i)=>{const [a,b]=line[i],u=c-a,v=e-b,t=min(1,max(0,((x-a)*u+(z-b)*v)/(u*u+v*v)));return min(d,hypot(x-a-u*t,z-b-v*t))},9)
 for(let i=0;i<420;i++){
  const x=1.7+3.7*((i*.7549)%1),z=-4.5+3.5*((i*.5698)%1)
  if(near(x,z,edge)<.42||near(x,z,spur)<.36||!free(x,z,.27)||toRiver(x,z)<.5||inPool(x,z)<1.4||insideLand(0,x,z)>.86)continue
  if(x<3.15-(z+4.3)*.62||hypot(x-1.8,(z+.75)*.9)<.95||planted.some(([a,b])=>hypot(a-x,(b-z)*1.2)<.24))continue
  planted.push([x,z])
  const k=.46+.24*((i*.381)%1),c=[0x1d5a50,0x29573e,0x276558,0x385f32,0x1f4f4d,0x54732e][i%6]
  poolAt(x,z,.3*k,.28*k,x,.3)
  obj(forms.Canopy,c,x,.478+k*.301,z,k*.424,k*.488,k*.43,leafWash).rotation.y=i
 }
 seed=keep // keeps the scenery that follows in place
}
for(let i=0;i<290;i++){
 let [x,,z]=rim(0,R(0,tau),R(.52,.83))
 if(!free(x,z,.19)||hypot(x-3.59,z-.128)<1.082)continue
 const r=R(.04,.154),c=pick([0xfff9ab,0xf98030,0x6ca932,0x437b29,0xb4db2f])
 // Low shrubs only; the open beach stays clear.
 if(c===0xfff9ab||c===0xf98030||(x<-1.9&&z<.35&&z>-3.7))continue
 obj(forms.Canopy,c,x,.49+r*.3,z,r*1.15,r*.95,r*1.15,leafWash)
}
for(let i of [4,5,6,7,8]){let [x,z]=isles[i];R();R();R();if(i===4)tree(x+.49,z-.27,.598)}
// One smooth sinuous slope instead of a stack of boulders.
function drift(){
 const positions=[],indices=[],nx=46,nz=66
 const pos=(u,t)=>{
  const centerX=-2.04+2.49*t+.114*sin(5*t)
  const x=centerX+u*(1.39+.21*cos(7*t))
  const z=-1.24-3.56*t+.393*u
  const lateral=max(0,1-u*u)
  const front=min(1,max(0,5*t)),back=min(1,max(0,9*(1-t)))
  const altitude=(.31+1.11*t+.06*sin(t*7))*(lateral**.51)*front*back
  return [x,.44+altitude+.066*lateral*sin(u*14+8*t)*cos(t*13),z]
 }
 for(let j=0;j<=nz;j++)for(let i=0;i<=nx;i++){
  let k=j*(nx+1)+i
  positions.push(...pos(i/nx*2-1,j/nz))
  if(i&&j)indices.push(k-nx-2,k-nx-1,k,k-nx-2,k,k-1)
 }
 const geo=new T.BufferGeometry()
 geo.setAttribute('position',new T.Float32BufferAttribute(positions,3));geo.setIndex(indices);geo.computeVertexNormals()
 obj(geo,0xf9f5f1)
 // Soft overlapping banks round off the slope instead of a line of boulders.
 const bank=new T.SphereGeometry(1,16,10),h=j=>{const v=sin(j*91.7)*43758.5453;return v-Math.floor(v)}
 const heap=(u,t,w,d,lift)=>{const [x,y,z]=pos(u,t);obj(bank,h(u*9+t*31)<.3?0xefe6e0:0xf9f4ef,x,.4,z,w,y-.4+lift,d).rotation.y=u*2+t}
 for(let j=0;j<44;j++){
  const t=.03+.94*(j>>1)/21,edge=j%2?1:-1
  heap(edge*(.8+.1*h(j)),t,.32+.2*h(j+50),.34+.2*h(j+90),.02+.05*h(j+7))
 }
 for(let j=0;j<9;j++){heap(-.7+.175*j,.035+.02*h(j+3),.34,.3,.0);heap(-.7+.175*j,.95,.34,.32,.03)}
 for(let j=0;j<16;j++)heap(1.45*(h(j+20)-.5),.1+.8*h(j+40),.3+.2*h(j),.24+.16*h(j+9),.02)
 // Pines stand in groups with snow resting on their boughs.
 const flake=new T.SphereGeometry(1,6,4),snow=(x,y,z,w,h,d)=>obj(flake,0xfbf6ee,x,y,z,w,h,d)
 const fir=(x,y,z,k)=>{
  cyl(x,y+.05*k,z,.022*k,.2*k,0x6a4a3a)
  for(let n=0;n<4;n++){
   const r=(.165-.035*n)*k,Y=y+(.15+.12*n)*k
   obj(forms.Fir,[0x2f5b3c,0x3c6d3c,0x4b7d40,0x5b8b46][n],x,Y,z,r,.13*k,r,leafWash).rotation.y=n+x*7
   for(let m=0;m<4-(n>2);m++){const a=m*1.75+n*1.1+x*5;snow(x+.66*r*cos(a),Y+.035*k,z+.66*r*sin(a),.042*k,.026*k,.036*k)}
  }
  snow(x,y+.62*k,z,.03*k,.045*k,.03*k)
 }
 // Grass shows through where the pines and the top station stand.
 for(const [cu,ct,ru,rt] of [[-.68,.55,.36,.25],[.68,.22,.36,.16],[.62,.84,.36,.11]])for(const [k,c,up] of [[1,0xd9dbb8,.1],[.74,0xc0cb94,.112]]){
  const P=[],I=[],m=32,rings=6
  for(let r=0;r<=rings;r++)for(let j=0;j<m;j++){
   const a=j*tau/m,e=k*r/rings*(1+.12*sin(a*3+cu*9)+.07*sin(a*5+ct*7)),[x,y,z]=pos(max(-.98,min(.98,cu+ru*e*cos(a))),ct+rt*e*sin(a))
   P.push(x,y+up*(1-.35*(r/rings)**4),z);if(r){const o=r*m+j,o2=r*m+(j+1)%m;I.push(o-m,o2-m,o,o2-m,o2,o)}
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(P,3));geo.setIndex(I);geo.computeVertexNormals()
  if(geo.attributes.normal.getY(m*3)<0){for(let i=0;i<I.length;i+=3)[I[i],I[i+1]]=[I[i+1],I[i]];geo.setIndex(I);geo.computeVertexNormals()}
  obj(geo,c)
 }
 for(const [u,t,n,du,dt] of [[-.74,.6,13,.42,.3],[-.62,.93,4,.3,.05],[.7,.2,8,.36,.2]])for(let j=0;j<n;j++){
  const [x,y,z]=pos(u+du*(h(j+n)-.5),t+dt*(((j*.618)%1)-.5));fir(x,y+.02,z,.8+.45*h(j*3+n))
 }
 for(let d of [-1,1]){
  const tracks=curve(Array.from({length:29},(_,i)=>{const [x,y,z]=pos(.16*sin(i*.42)+.23+d*.037,.13+i*.025);return [x,y+.012,z]}))
  tube(tracks,.011,0xc7cbd1)
 }
}
arrange(-2.04,-1.24,-.79,-1.26,0,1,drift,.85)
seed=814058652 // keeps the scenery that follows in place


// Cable cars: a low concrete station at one end, a T-shaped mast at the other.
const steel=0x5b5054,concrete=0x7d7074,cabin=(()=>{
 const q=new T.Shape(),r=.05,w=.115;q.moveTo(-w+r,-w);q.lineTo(w-r,-w);q.quadraticCurveTo(w,-w,w,-w+r);q.lineTo(w,w-r);q.quadraticCurveTo(w,w,w-r,w);q.lineTo(-w+r,w);q.quadraticCurveTo(-w,w,-w,w-r);q.lineTo(-w,-w+r);q.quadraticCurveTo(-w,-w,-w+r,-w)
 const geo=new T.ExtrudeGeometry(q,{depth:.15,bevelEnabled:true,bevelSize:.028,bevelThickness:.035,bevelSegments:2,curveSegments:3});geo.translate(0,0,-.075);geo.computeVertexNormals();return geo
})()
function station([x,y,z],turn,k=1){
 const g=group(x,y,z);g.rotation.y=turn;g.scale.setScalar(k)
 batch(g,()=>{
  box(0,-.27,0,.6,.1,.36,0x5d5256);box(0,-.02,-.02,.62,.42,.34,concrete);box(0,.2,0,.66,.05,.4,0x9a8e92)
  box(.312,-.03,0,.012,.27,.24,0x2f282d);box(.33,.16,0,.05,.04,.38,0xaca1a4)
 });pack(g)
}
function mast([x,y,z],turn,block){
 const g=group(x,0,z);g.rotation.y=turn
 batch(g,()=>{
  const foot=block?1.02:.46
  if(block){
   box(0,.74,0,.34,.56,.32,concrete);box(0,.47,0,.42,.06,.4,0x5d5256);box(0,1.03,0,.37,.04,.35,0x9a8e92)
   for(const h of [.62,.85]){box(-.172,h,0,.01,.15,.2,0xd9ccc4);box(-.176,h,0,.01,.09,.14,0x3b3237)}
  }
  cyl(0,(foot+y)/2,0,.04,y-foot,steel);box(0,y+.01,0,.07,.05,.46,steel)
 });pack(g)
}
function cableway(low,high,sag,block=false){
 const turn=Math.atan2(-(high[2]-low[2]),high[0]-low[0]);station(low,turn);mast(high,turn,block)
 const path=curve([low,low.map((k,i)=>(k+high[i])/2-(i===1?sag:0)),high],false);tube(path,.015,steel)
 for(let i=0;i<5;i++){
  const g=group()
  batch(g,()=>{
   rod([0,0,0],[0,-.12,0],.012,steel);obj(cabin,0x40303b,0,-.25,0)
   // Two pale windows wrap the corner nearest the reader.
   box(0,-.235,.112,.13,.12,.008,0xc9c0c9);box(.146,-.235,0,.008,.12,.1,0xaaa0ac);box(-.146,-.235,0,.008,.12,.1,0xc9c0c9)
  });pack(g);g.rotation.y=-.62
  update.push(t=>{g.position.copy(path.getPointAt(.07+.86*(.5-.5*cos(PI*((i/5+t*.034)%1)))));g.rotation.z=.05*sin(t*1.3+i*2)})
 }
}
cableway([-5.91,.86,-3.94],[-3.17,1.78,-3.55],.2,true)
cableway([6.77,.86,-2.98],[4.27,1.72,-3.54],.2)
cableway([-7.16,.86,6.21],[-5.39,1.66,4],.2)
// Ski tow between two hillside stations
const towA=[-.98,.99,-1.4],towB=[1.72,1.94,-4.28],towAt=t=>[towA[0]+(towB[0]-towA[0])*t,towA[1]+(towB[1]-towA[1])*t-.07*sin(t*PI),towA[2]+(towB[2]-towA[2])*t]
{
 const turn=Math.atan2(-(towB[2]-towA[2]),towB[0]-towA[0])
 // Long, low shelters with rounded shoulders; the open side faces the slope.
 const lodge=([x,y,z],snow)=>{
  const q=new T.Shape(),w=.17,h=.36,r=.09;q.moveTo(-w,0);q.lineTo(w,0);q.lineTo(w,h-r);q.quadraticCurveTo(w,h,w-r,h);q.lineTo(-w+r,h);q.quadraticCurveTo(-w,h,-w,h-r);q.lineTo(-w,0)
  const geo=new T.ExtrudeGeometry(q,{depth:.66,bevelEnabled:true,bevelSize:.02,bevelThickness:.03,bevelSegments:2,curveSegments:5});geo.translate(0,0,-.33);geo.rotateY(PI/2)
  const g=group(x,y-.33,z);g.rotation.y=-.62
  batch(g,()=>{
   obj(geo,concrete);box(0,.375,0,.56,.02,.2,0x9a8e92)
   box(.02,.17,.186,.5,.19,.014,0x352d32);box(.02,.08,.2,.54,.03,.05,0x9a8e92)
  });pack(g)
  orb(x,snow,z,.52,y-.3-snow,.36,0xf9f4ef).rotation.y=-.62
 }
 lodge(towA,.42);lodge(towB,1.3)
 tube(curve([0,.25,.5,.75,1].map(towAt),false),.02,steel)
 // T-bars ride up the line and vanish into the top station.
 for(let i=0;i<11;i++){
  const g=group();batch(g,()=>{rod([0,0,0],[0,-.19,0],.012,steel);rod([-.075,-.19,-.07],[.075,-.19,.07],.015,steel)});pack(g)
  update.push(t=>{const u=(i/11+t*.02)%1;g.position.set(...towAt(.06+.88*u));g.scale.setScalar(min(1,u*14,(1-u)*14))})
 }
}
for(const [x,z,w,d,rot] of pads)poolAt(x,z,w,d,rot,.49,true)
campus(scene,{clay,windows,cellWash,dusk})
// The lab's own mark on a square sign that turns to stay readable.
{
 const x=-.78,z=3.18
 cyl(x,.77,z,.024,.56,iron);obj(cone,0xdfe6f2,x,.525,z,.05,.07,.05)
 const cn=document.createElement('canvas');cn.width=cn.height=256
 const c=cn.getContext('2d');c.fillStyle='#1d2c9c';c.fillRect(0,0,256,256)
 const map=new T.CanvasTexture(cn);map.colorSpace=T.SRGBColorSpace;map.anisotropy=8
 const mark=new Image();mark.onload=()=>{c.drawImage(mark,238,0,357,403,32,20,192,216);map.needsUpdate=true;dirty=true};mark.src=document.querySelector('#logo img').src
 const face=new T.MeshLambertMaterial({map}),edge=new T.MeshLambertMaterial({color:0x14206f})
 const sign=new T.Mesh(new T.BoxGeometry(.5,.5,.045),[edge,edge,edge,edge,face,face])
 sign.position.set(x,1.25,z+.02);sign.castShadow=true;scene.add(sign)
 update.push(t=>{sign.rotation.set(-.62*pitch,yaw,.012*sin(t*1.3),'YXZ')})
}
seed=2044319724 // keeps the scenery that follows in place
water=true
{
 const edge=(a,k)=>{const r=(1+.06*sin(3*a)+.04*cos(5*a))*k;return [pool.x+pool.w*r*cos(a),pool.z+pool.d*r*sin(a)]}
 const ringAt=(k0,y0,k1,y1,c)=>strip((a,k)=>{const [x,z]=edge(a,k?k1:k0);return [x,k?y1:y0,z]},72,c)
 // Cut bank, brown cliff and a pale tide line around the water.
 ringAt(1.09,.4925,.995,.497,0xc79a76);ringAt(.995,.497,.965,.3,0xb27f5e);ringAt(.965,.3,.955,.06,0x93654c)
 const waterMat=(vertexShader,fragmentShader)=>new T.ShaderMaterial({uniforms,side:T.DoubleSide,vertexShader,fragmentShader})
 const flow=curve(river.map(([x,z])=>[x,.5,z]),false)
 const mouth=flow.getPointAt(0),out=flow.getTangentAt(0),lip=flow.getPointAt(1),n=flow.getTangentAt(1),side=V(n.z,0,-n.x)
 // Extend upstream until the water spills over the shore.
 let reach=0;while(insideLand(0,mouth.x-out.x*reach,mouth.z-out.z*reach)<1.015&&reach<2)reach+=.04
 const centre=s=>s<0?mouth.clone().addScaledVector(out,s):flow.getPointAt(min(1,s/flow.getLength()))
 const total=flow.getLength()+reach
 const ribbon=(half,y,wobble)=>{
  const pos=[],uv=[],ix=[],m=64
  for(let j=0;j<=m;j++){
   const s=j/m*total-reach,p=centre(s),d=s<0?out:flow.getTangentAt(min(1,s/flow.getLength())),drop=max(0,-s-reach+.2)*2.2
   for(let i=0;i<=4;i++){
    const u=i/2-1,w=half*(1+wobble*sin(s*7+u*4)+wobble*.6*sin(s*17))
    pos.push(p.x+d.z*u*w,y-drop,p.z-d.x*u*w);uv.push(u,s)
    if(i&&j){const k=j*5+i;ix.push(k-6,k-1,k,k-6,k,k-5)}
   }
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(ix);geo.computeVertexNormals();return geo
 }
 const bank=new T.Mesh(ribbon(.235,.4965,.09),clay.clone());bank.material.color.set(0xb98462);bank.material.side=T.DoubleSide;bank.receiveShadow=true;scene.add(bank)
 const pass=`varying vec2 st;varying vec3 at;void main(){st=uv;at=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`
 const nightTint=`base*mix(vec3(1.),vec3(.33,.57,.79),dark)`
 scene.add(new T.Mesh(ribbon(.165,.503,.05),waterMat(pass,`uniform float t,dark;uniform sampler2D paperWash;varying vec2 st;varying vec3 at;
 void main(){
  float a=texture2D(paperWash,vec2(st.x*.16,st.y*.34-t*.11)).r,b=texture2D(paperWash,vec2(st.x*.3+.4,st.y*.21-t*.17)).r;
  vec3 base=mix(vec3(.36,.72,.8),vec3(.56,.86,.89),smoothstep(.42,.58,a));
  base=mix(base,vec3(.24,.58,.69),smoothstep(.62,.9,abs(st.x)+.3*(a-.5)));
  base=mix(base,vec3(.95,1.,1.),smoothstep(.63,.68,b+.12*smoothstep(1.6,2.7,st.y)));
  gl_FragColor=sRGBTransferEOTF(vec4(${nightTint},1.));
 }`)))
 // Falling sheet
 const fallPos=(u,v)=>lip.clone().addScaledVector(side,u*(.165+.08*v)+.02*sin(v*6)).addScaledVector(n,-.02+.05*sqrt(v)+.2*v+.012*sin(u*9)).setY(.505-.42*pow(v,1.7))
 {
  const pos=[],uv=[],ix=[]
  for(let j=0;j<=20;j++)for(let i=0;i<=20;i++){
   pos.push(...fallPos(i/10-1,j/20));uv.push(i/10-1,j/20);const k=j*21+i;if(i&&j)ix.push(k-22,k-1,k,k-22,k,k-21)
  }
  const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('uv',new T.Float32BufferAttribute(uv,2));geo.setIndex(ix)
  scene.add(new T.Mesh(geo,waterMat(pass,`uniform float t,dark;uniform sampler2D paperWash;varying vec2 st;varying vec3 at;
  void main(){
   vec2 q=st+vec2(.02*sin(9.*st.y+t*3.),-t*.9);
   float c=texture2D(paperWash,q*vec2(.62,.16)).r,b=texture2D(paperWash,q*vec2(.3,.1)+.5).r;
   vec3 base=mix(vec3(.27,.66,.77),vec3(.62,.92,.93),smoothstep(.36,.6,b));
   base=mix(base,vec3(.98,1.,1.),smoothstep(.56,.66,c+.2*st.y+.08*pow(abs(st.x),6.)));
   gl_FragColor=sRGBTransferEOTF(vec4(${nightTint},1.));
  }`)))
 }
 // Pool: scalloped ripples spread out from the foot of the fall.
 const foot=fallPos(0,1),pond=new T.BufferGeometry()
 {
  const pos=[pool.x,pool.y,pool.z],ix=[]
  for(let i=0;i<72;i++){const [x,z]=edge(i*tau/72,.985);pos.push(x,pool.y,z);ix.push(0,1+(i+1)%72,1+i)}
  pond.setAttribute('position',new T.Float32BufferAttribute(pos,3));pond.setAttribute('uv',new T.Float32BufferAttribute(new Float32Array(146),2));pond.setIndex(ix)
 }
 const num=v=>v.toFixed(4)
 scene.add(new T.Mesh(pond,waterMat(pass,`uniform float t,dark;uniform sampler2D paperWash;varying vec2 st;varying vec3 at;
 float scallop(vec2 g){
  float row=floor(g.y);g.x+=.5*mod(row,2.);
  vec2 f=fract(g)-vec2(.5,.12);float keep=fract(sin(dot(floor(g),vec2(12.9,78.2)))*43758.5);
  return (1.-smoothstep(.045,.085,abs(length(f*vec2(1.,1.12))-.42)))*step(.05,f.y)*step(.24,keep);
 }
 void main(){
  vec2 p=at.xz-vec2(${num(foot.x)},${num(foot.z)}),along=vec2(${num(n.x)},${num(n.z)});
  vec2 q=(at.xz-vec2(3.42,.06))/vec2(1.02,.86);float turn=atan(q.y,q.x),r=length(q)/(1.+.06*sin(3.*turn)+.04*cos(5.*turn));
  float far=length(p),wash=texture2D(paperWash,at.xz*.32+vec2(t*.012,0.)).r-.5;
  vec3 base=mix(vec3(.44,.79,.83),vec3(.58,.87,.88),smoothstep(-.05,.07,wash+.12*sin(at.x*2.+t*.3)));
  base=mix(base,vec3(.29,.64,.72),smoothstep(.86,.89,r+.18*wash));
  vec2 g=vec2(dot(p,vec2(-along.y,along.x)),dot(p,along));
  float crest=scallop(vec2(g.x*5.4+.5*wash,far*5.2-t*.42));
  base=mix(base,vec3(.93,.99,1.),crest*(1.-smoothstep(.45,1.15,far+.5*wash))*.92);
  float froth=far+.34*wash+.03*sin(t*5.+turn*9.);
  base=mix(base,vec3(.96,1.,1.),1.-smoothstep(.2,.235,froth));
  gl_FragColor=sRGBTransferEOTF(vec4(${nightTint},1.));
 }`)))
 // Spray, and stones that hold the lip
 for(let i=0;i<14;i++){
  const o=group(),a=i*2.4;batch(o,()=>orb(0,0,0,.042,.036,.042,i%3?0xf4ffff:0xc7f0f2));pack(o)
  update.push(t=>{const f=(i*.239+t*.9)%1;o.position.set(foot.x+.24*cos(a)*(.5+f*.7),pool.y+.05+.55*f*(1-f),foot.z+.18*sin(a)*(.5+f*.7));o.scale.setScalar(.35+sin(f*PI)*.9)})
 }
 for(const [u,b,r] of [[.34,-.02,.15],[-.33,.0,.16],[.52,.1,.11],[-.5,.12,.12],[.3,-.3,.09]]){
  const q=lip.clone().addScaledVector(side,u).addScaledVector(n,b);obj(forms.Basalt,u>0?0xc39a7c:0xb58a6c,q.x,.44,q.z,r,r*.8,r)
 }
}
water=false
seed=373915511 // keeps the scenery that follows in place
function turbine(x,z,h){
 rod([x,.45,z],[x,h+.49,z],.106,white,clay,new T.CylinderGeometry(.5,1,1,9))
 const g=group(x,h+.47,z+.072)
 batch(g,()=>{
 for(let i=0;i<3;i++){let a=i*tau/3;rock(.55*cos(a),.55*sin(a),0,.57,.083,.047,white).rotation.z=a}
 orb(0,0,.04,.14,.14,.145,red)
 });pack(g);update.push(t=>g.rotation.z=-t*1.16+x)
}

// Seaplane terminal
arrange(5.39,4.54,5.37,5.38,.684,.787,()=>{
for(let i=0;i<36;i++)box(3.44+i*.115,.405,4.54,.105,.17,.85,0xb88671)
for(let i=0;i<11;i++)for(let s of [-1,1])cyl(3.44+i*.4,.27,4.54+.395*s,.053,.63,wood)
for(let i=0;i<2;i++)box(5.8+i*1.24,.33,5.36,.31,.16,1.36,wood)
})
function plane(x,z,c){
 let g=group(x,.33,z);g.rotation.y=-.69;g.scale.setScalar(.535)
 batch(g,()=>{
  orb(0,.15,0,.156,.171,.78,c)
  orb(0,.251,-.08,.16,.144,.34,iron)
  box(0,.179,.15,1.89,.072,.34,c);box(0,.23,-.62,.68,.051,.22,c)
  box(0,.319,-.61,.052,.34,.18,c)
  for(let s of [-1,1]){
   box(s*.68,.182,.15,.123,.076,.35,white)
   cyl(s*.23,-.044,0,.026,.26,iron)
   orb(s*.23,-.186,0,.088,.096,.57,white)
  }
 });pack(g);update.push(t=>g.position.y=.27+.022*sin(2*t+x))
}
plane(7.15,5.36,red);plane(3.83,5.92,gold)

// Proliferating blue cell clusters with exposed cross-section
orb(-12.75,.95,-4.55,1.93,1.97,1.02,0x6f5268)
const tissue=landmark.cells(scene,{cellWash,hotWash,stromaWash,clay})
for(const [x,y,z,r] of tissue.nuclei)orb(x,y,z,r*1.25,r,r*.8,0x9c2f14)
for(const [x,y,z,r] of tissue.germs)germ(x,y,z,r,0x3f8bff,0x9fd0ff)
for(const [x,y,z,c] of tissue.riders)orb(x,y,z,.2,.2,.2,c?0xe0391f:0xf5791f,cellWash)
seed=2382798027 // keeps the scenery that follows in place
function crane(x,z){
 cyl(x,.72,z,.5,.5,0xcdbcb6);cyl(x,.475,z,.55,.05,0x6d5347);cyl(x,.985,z,.52,.04,0xe6dad5)
 // Dark control-room window wrapping the front of the drum
 obj(new T.CylinderGeometry(.508,.508,.3,14,1,true,.05,1.5),0x7a6965,x,.71,z);obj(new T.CylinderGeometry(.44,.44,.02,14,1,false,2.4,2.6),0x8a7873,x,1.005,z)
 for(const y of [.55,.87])obj(new T.CylinderGeometry(.512,.512,.022,14,1,true,.02,1.56),0xf3e9e4,x,y,z)
 for(let i of [-1,1])for(let k of [-1,1])rod([x+.116*i,1,z+.116*k],[x+.116*i,3.19,z+.116*k],.032,red)
 for(let j=0;j<9;j++){
  let a=.12*(j%2?1:-1)
  rod([x+a,1+j*.24,z+.12],[x-a,1.24+j*.24,z+.12],.028,red)
  rod([x+.12,1+j*.24,z+a],[x+.12,1.24+j*.24,z-a],.028,red)
 }
 box(x+.58,3.19,z,2.86,.115,.2,red);box(x-.66,3.06,z,.37,.24,.32,iron)
 box(x,3.32,z,.38,.32,.3,gold);box(x,3.34,z+.03,.39,.184,.32,iron)
 rod([x,3.36,z],[x,3.91,z],.042,red)
 for(let d of [-.8,1.26,1.98])rod([x+d,3.23,z],[x,3.89,z],.023,iron)
 const carriage=group(x+1.8,3.147,z),line=group(),sample=group()
 carriage.add(line,sample)
 batch(line,()=>cyl(0,-.5,0,.012,1,iron));pack(line)
 batch(sample,()=>{
  obj(forms.Cell,0x3855ae,0,0,0,.174,.184,.182,gloss)
  orb(-.042,.031,.134,.066,.071,.066,0x88aeef)
  for(let side of [-1,1])tube(curve([[0,.247,0],[.149*side,.102,0],[.166*side,-.069,0],[.063*side,-.16,0]]),.019,red,clay,14)
 });pack(sample)
 update.push(t=>{let d=.314+.256*(1+sin(t*.746));line.scale.y=d;sample.position.y=-d-.239;carriage.rotation.z=.065*sin(t*1.76)})
}
arrange(-12.52,-2.51,-12.47,-2.52,.739,.93,()=>crane(-12.52,-2.51),1.05)
const bubble=new T.SphereGeometry(1,20,14)
// Loose tumour cells beside the culture dish
for(const [x,z,r] of [[-9.36,-3.42,.2],[-8.74,-2.5,.17]])for(const [a,b,c,k] of [[0,0,0,1],[.8,-.25,.3,.72],[-.35,.1,.7,.66]])obj(bubble,0x2f55d8,x+r*a,.47+r*(.8+b),z+r*c,r*k,r*k,r*k,cellWash)
function antibody(x,y,z,c,scale=1){
 let g=group(x,y,z);g.rotation.z=R(-.56,.56);g.rotation.y=R(-.46,.46);g.scale.setScalar(scale)
 batch(g,()=>{
 rod([0,0,0],[0,.51,0],.083,c)
 for(let i of [-1,1]){
 rod([0,.45,0],[i*.29,.79,0],.093,c)
 rod([i*.29,.79,0],[i*.385,.9,0],.096,white)
 }
 });pack(g)
}
for(let j=0;j<8;j++)rand() // keeps the scenery that follows in place
seed=1293479181
// Basalt cone, rim and flowing lava
function slope(a,t){
 const r=(1.36+2.34*pow(t,1.5))*(1+(.5+.6*t)*(.079*sin(7*a+.5)+.054*cos(12*a)+.026*sin(19*a+t*7)))
 return [10.715+.028*t+r*cos(a)*(.968-.094*cos(a)),.5+5.337*(1-t)+(.152*sin(5*a)+.104*sin(13*a))*(1-t),-5.118-.166*t+(.49-.086*t)*r*sin(a)]
}
{
 // One continuous skin keeps the light smooth across the ridges.
 const m=168,n=30,pos=[],col=[],ix=[],bands=[0x794230,0x3d3b57,0x41415e,0x436f79].map(C)
 for(let j=0;j<=n;j++)for(let i=0;i<m;i++){
  const t=j/n;pos.push(...slope(i*tau/m,t));bands[t<.06?0:t<.16?1:t<.28?2:3].toArray(col,col.length)
  if(j){const a=(j-1)*m+i,b=(j-1)*m+(i+1)%m;ix.push(a,b,a+m,b,b+m,a+m)}
 }
 const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setAttribute('color',new T.Float32BufferAttribute(col,3))
 geo.setIndex(ix);geo.computeVertexNormals()
 const skin=rockWash.clone();skin.vertexColors=true;skin.side=T.DoubleSide
 const cone3d=new T.Mesh(geo,skin);cone3d.name='cone';cone3d.castShadow=cone3d.receiveShadow=true;scene.add(cone3d)
}
strip((a,k)=>k?[10.715+.9*cos(a),5.516,-5.118+.42*sin(a)]:slope(a,0),96,0xff5608)
cyl(10.715,5.524,-5.118,1.02,.043,0xffdc34,lit).scale.z=.46
const channels=landmark.lava(scene,dryPaint,uniforms.t),channelPoints=channels.flatMap(c=>c.getPoints(40))
for(let i=0;i<80;i++){
 let a=R(0,tau),p=slope(a,R(.76,1)),r=R(.091,.31)
 p[1]=.47+min(.58*r,p[1]-.48)
 if(hypot(p[0]-12.54,p[2]+1.43)<1.17||channelPoints.some(q=>hypot(p[0]-q.x,p[2]-q.z)<r+.16))r*=.18
 obj(forms.Basalt,pick([0x584c60,0x443d50,0x342f44]),...p,r,r*R(.48,1.53),r,rockWash).rotation.y=a
}
// Remeshed lava, with a bright cell riding each main channel.
channels.forEach((path,i)=>{
 const g=group()
 batch(g,()=>orb(0,0,0,.115,.115,.115,i%2?0xffc63c:0xff8a24,hotWash));pack(g)
 update.push(t=>{const u=(t*.075+i*.41)%1;g.position.copy(path.getPointAt(u));g.position.y+=.13;g.scale.setScalar(.55+.65*sin(PI*u))})
})


// Activated cells and antibody complexes thrown up with the lava.
for(const [x,y,z,r] of [[9.72,6.42,-4.62,.17],[11.72,6.3,-4.6,.2],[10.52,6.02,-4.42,.16]])germ(x,y,z,r,0xf59a2c,0xffc65a)
{
 const g=group();batch(g,()=>germ(0,0,0,.21,0xe5531d,0xff9a3c));pack(g)
 update.push(t=>{g.position.set(10.38+.12*sin(t*.9),8.05+.2*sin(t*1.4),-5);g.rotation.set(t*.5,t*.7,0)})
}
for(let i=0;i<6;i++){
 const g=group(),a=i*1.05+.4
 batch(g,()=>{for(let j=0;j<4;j++)orb(.06*cos(j*2.4),.05*sin(j*2.1),.05*sin(j*2.4),.058,.055,.055,j%2?0x9468dc:0x7a4cc4,gloss)});pack(g)
 update.push(t=>g.position.set(10.72+(.35+.22*(i%3))*2*cos(a)*.8,6.75+.32*(i%3)+.09*sin(t*1.7+i),-4.75+.3*sin(a)))
}
const fire=new T.PointLight(0xff5109,11,7);fire.position.set(10.715,6.42,-5.118);scene.add(fire)
update.push(t=>fire.intensity=13+3*sin(7*t))
function halo(){
 let cn=document.createElement('canvas');cn.width=cn.height=128
 let c=cn.getContext('2d'),grad=c.createRadialGradient(64,64,0,64,64,64)
 for(let [s,o] of [[0,1],[.24,.5],[.57,.15],[1,0]])grad.addColorStop(s,'rgba(255,255,255,'+o+')')
 c.fillStyle=grad;c.fillRect(0,0,128,128)
 return new T.CanvasTexture(cn)
}
const dot=halo()
function glow(x,y,z,r,color,o){
 const s=new T.Sprite(new T.SpriteMaterial({map:dot,color,opacity:o,depthWrite:false,blending:T.AdditiveBlending}))
 s.position.set(x,y,z);s.scale.setScalar(r);scene.add(s);return s
}
const ventGlow=glow(10.715,6.3,-5.118,5.6,0xff5c0b,.38);update.push(()=>ventGlow.material.opacity=.219+.658*light)
for(let i=0;i<63;i++){
 let g=group(),r=R(.041,.198),a=R(0,tau),ph=rand(),v=R(.38,1.37),h=R(.66,2.42)
 batch(g,()=>{const col=pick([0xffdf31,0xff6824,0xffb20a]);orb(0,0,0,r,r*(i%4?1.05:.62),r,col,hotWash)});pack(g)
 update.push(t=>{
  const clock=ph+t*.44,p=clock%1,round=Math.floor(clock),kick=.75+.5*abs(sin(round*12.9+i*4.1))
  const spin=a+round*2.4,out=v*1.25*(1-(1-p)**1.6)
  g.position.set(10.715+out*cos(spin),5.95+h*3.6*kick*p*(1-p)-1.15*p*p,-5.118+.8*out*sin(spin))
  const climb=max(0,1-2*p)
  g.scale.set(1-.18*climb,1+.32*climb,1-.18*climb).multiplyScalar(min(1,p*9)*min(1,(1-p)*3.4))
 })
}
for(let i=0;i<12;i++){
 let s=glow(0,0,0,1,0xffb285,.21)
 update.push(t=>{let p=(i/12+t*.23)%1;s.position.set(10.715+2.6*p*p,6.346+3.4*p,-5.14-.45*p);s.scale.setScalar(.87+2.25*p);s.material.opacity=(.079+.22*light)*(1-p)})
}
for(let [x,z] of [[6.43,-4.91],[7.14,-5.34],[7.93,-4.834],[9.64,-1.329],[11.71,-3.03],[15.05,-4.394],[14.58,-4.082]]){
 obj(forms.Dune,0xcdb3a0,x,.483,z,.468,.077,.381,shadeWash)
 antibody(x,.55,z,0xcb86e2,.781)
}
for(const [x,z,r,color] of [[2.36,-1.42,.3,0xd5301f],[2.3,-.12,.3,0xe8641f],[.98,-.62,.27,0xd5301f]])corpuscles.push({r,color,ph:x*.37,still:true,at:()=>pt.set(x,0,z)})
// Microbial colonies
for(let j=0;j<130;j++){
 let a=R(0,tau),s=R(.07,.95),[x,,z]=rim(3,a,s)
 if(x>-10.26-.31*(z-7.5)||s>.89)continue
 rand();rand() // these cells are painted into the ground; the draw keeps later scenery in place
}
germ(1.72,.68,.36,.17,0xf0702a)
function germ(x,y,z,r,c,tip=0xffae45){
 obj(forms.Cell,c,x,y,z,r,r,r,gloss)
 for(let i=0;i<22;i++){
 let a=2.4*i,b=Math.acos(i/11-1),d=V(cos(a)*sin(b),cos(b),sin(a)*sin(b)),p=V(x,y,z).addScaledVector(d,r*1.32)
 rod([x,y,z],p.toArray(),r*.089,c)
 orb(...p,r*.163,r*.156,r*.164,tip)
 }
}
for(let [x,z,r] of [[-14.11,7.36,.162],[-9.75,5.02,.188],[-13.77,6.16,.119],[-9.62,4.62,.116]])germ(x,.54+r,z,r,0xe66526)
for(let [x,z,a,k] of [[-12.01,5.81,.623,.947],[-11.42,6.07,.96,.33],[-10.56,4.98,-1.12,.6],[-9.11,5.49,1.04,.391],[-11.54,9.95,2.09,.388],[-11.21,10.704,-1.24,.374],[-11.61,10.52,-1.15,.32],[-11.81,9.37,.55,.208],[-11.29,9.57,1.96,.467],[-11.971,9.94,1.916,.31],[-10.76,11.13,.887,.293]]){
 let g=group(x,.489+.291*k,z);g.rotation.y=a;g.scale.setScalar(k)
 for(let j=0;j<18;j++)rand() // keeps the scenery that follows in place
 batch(g,()=>{
 // Glossy bent rods: deep green flanks and a broken yellow-green highlight.
 const big=k>.9,pts=big?[[-.78,0,.02],[-.3,.05,.1],[.3,.05,.05],[1.12,0,-.2]]:[[-.82,0,-.12],[-.34,.03,.12],[.3,.03,.12],[.82,0,-.14]],path=curve(pts)
 const tailed=k===.6,girth=u=>(tailed?1.12-.62*max(0,(u-.6)/.4)**1.5:1)*(big?.335*pow(sin(PI*pow(u,.74)),.8)+.035:.2)*pow(max(0,1-pow(abs(2*u-1),big?9:7)),.5)
 const body=new T.TubeGeometry(path,30,1,14,false),q=body.attributes.position,v=V()
 for(let j=0;j<=30;j++){
  const u=j/30,c=path.getPointAt(u),r=girth(u)
  for(let m=0;m<=14;m++){const x=j*15+m;v.fromBufferAttribute(q,x).sub(c).multiplyScalar(r).add(c);q.setXYZ(x,v.x,v.y,v.z)}
 }
 body.computeVertexNormals();obj(body,big?0x4c8f38:0x5a9430,0,0,0,1,1,1,gloss)
 for(let j=0;j<(big?44:5);j++){
  // On the big cell, uneven patches cover the back and thin out toward the flanks.
  const u=big?.09+.8*((.5+j*.7549)%1):.14+j*.18
  const p=path.getPointAt(u),r=girth(u),lean=big?-.75+2.05*((.5+j*.5698)%1):.18*sin(j*3)
  const s1=big?(.035+.2*r*(.35+.85*((j*.271)%1))):.07-.012*abs(j-2)
  const dab=orb(p.x,p.y+(big?1.005:.985)*r*cos(lean),p.z+(big?1.005:.985)*r*sin(lean),s1*(big?1.5:1.7),s1*(big?.4:.42),s1,big&&j%5===3?0x2f6a35:j%3?0xb9cf45:0xe9e36f,gloss);dab.rotation.x=lean
  if(big)dab.rotation.z=Math.atan2((girth(u+.03)-girth(u-.03))*cos(lean),.114)
 }
 // One microbe trails three soft tails.
 if(tailed)for(const [x1,z1,x2,z2] of [[1.12,-.36,1.5,-.42],[1.25,-.16,1.85,-.1],[1.1,.06,1.55,.34]]){
  tube(curve([[.68,-.02,-.08],[x1,-.05,z1],[x2,-.16,z2]],false),.068,0x5a9430,gloss,16);orb(x2,-.16,z2,.075,.068,.075,0x5a9430,gloss)
  tube(curve([[x1,.02,z1],[(x1+x2)/2,-.03,(z1+z2)/2],[x2,-.1,z2]],false),.024,0xcfd951,gloss,10)
 }
 if(big)tube(curve([[-.68,0,.03],[-.95,-.06,.16],[-1.12,-.1,.5],[-1.42,-.14,.52],[-1.62,-.18,.74],[-1.5,-.18,.9]],false),.065,0x5f9a3a,gloss,30);if(big)orb(-1.5,-.18,.9,.075,.066,.075,0x5f9a3a,gloss)
 });pack(g);update.push(t=>g.rotation.z=.106*sin(2*t+x))
}
// Clumped red cells piled along the path
for(const [u,v,n,k] of [[230,940,46,1],[364,918,38,.86]]){
 const cx=(u-960)/50,cz=(v-655)/33
 for(let i=0;i<n;i++){
  const t=(i+.5)/n-.5,a=i*2.4,w=.25*k*sqrt(max(0,1-(2*t)**2))*sqrt(((i*.618)%1))
  const r=(.135+.045*sin(i*2.9))*k,lift=.17*k*(1-w/(.25*k))*sqrt(max(0,1-(2*t)**2))
  obj(bubble,[0xa84a39,0x943a2d,0xb75a46,0x9f4334][i%4],cx+.8*k*t+w*cos(a),.5+r*.62+lift,cz-1.15*k*t+w*sin(a),r*1.12,r*.86,r,cellWash)
 }
 for(const [a,b] of [[.55,-.72],[-.46,.8]])obj(bubble,0xb5533f,cx+a*k,.57,cz+b*k,.1*k,.075*k,.085*k,cellWash)
}

// Path lights and small figures bring the campus down to human scale.
const nightLights=[]
for(let path of routes){
 let prev=V(-100,0,0)
 for(let i=1;i<path.length-1;i++){
  let p=path[i]
  if(prev.distanceTo(p)<1.85)continue
  let d=path[i+1].clone().sub(p).normalize()
  let x=p.x-d.z*.23,z=p.z+d.x*.23
  prev=p
  cyl(x,.626,z,.022,.266,iron)
  orb(x,.788,z,.054,.073,.054,0xffe5a3,lit)
  nightLights.push(glow(x,.81,z,.96,0xffad33,.1))
 }
}
update.push(()=>{for(let s of nightLights){s.visible=light>.01;s.material.opacity=.98*light}})
// Preserve the seed used for subsequent terrain features.
for(let j=0;j<14;j++)rand()

// The ocean is also a transport network
function wander(g,points,speed,phase,bob=.036){
 const path=curve(points,true),len=path.getLength()
 update.push(t=>{
  let u=(phase+t*speed/len)%1,p=path.getPointAt(u),v=path.getTangentAt(u)
  g.position.copy(p);g.position.y+=bob*sin(t*1.88+phase*16)
  g.rotation.order='YXZ';g.rotation.y=Math.atan2(v.x,v.z)
  g.rotation.x=.044*sin(t*1.42+phase*34)
  g.rotation.z=.046*sin(t*1.26+phase*36)
 })
}
function sailboat(color,points,phase,scale){
 let g=group();g.scale.setScalar(scale)
 batch(g,()=>{
  orb(0,.051,0,.258,.194,.694,0x20324b)
  orb(0,.142,0,.266,.137,.69,white)
  orb(0,.237,0,.195,.051,.49,wood)
  cyl(0,.961,0,.024,1.58,wood)
  const tri=(a,b,c,col)=>{
   let geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.Float32BufferAttribute([...a,...b,...c,...c,...b,...a],3))
   geo.computeVertexNormals();obj(geo,col)
  }
  tri([0,1.78,-.04],[0,.39,-.04],[.29,.39,-.72],color)
  tri([0,1.56,.036],[0,.39,.036],[.14,.39,.64],white)
  tri([0,1.78,0],[0,1.63,0],[0,1.71,-.37],red)
  for(let d of [-1,1]){
   for(let j=0;j<14;j++){
    const s=R(.02,.056)
    orb(d*(.245+.03*j+R(-.06,.06)),.009,.06-j*.1,s,.018,s*2.13,0xb6faff)
   }
  }
 });pack(g);wander(g,points,.57,phase,.014)
}
sailboat(0xff4a29,[[-7.43,.04,1.31],[-9,.04,2.19],[-11.4,.04,1.67],[-9,.04,1.26]],.012,.59)
sailboat(0xffb51a,[[ -16.9,.04,1.56],[-16.2,.04,3.53],[-14.82,.04,4.69],[-17.3,.04,5.22],[-17.9,.04,2.73]],.88,.53)
sailboat(0xff5132,[[-2.46,.04,-8.84],[.3,.04,-8.1],[4,.04,-11],[1,.04,-13],[-1.14,.04,-12]],.13,.54)
// A single draw call for the wake of each animal. Each bead samples the
// swimmer's previous position, so the water is left behind during a turn.
function seaTrail(at, scale, beam, splash){
 const n=splash?22:11, foam=new T.InstancedMesh(leaf,lit,n*2)
 const dot=new T.Object3D()
 foam.frustumCulled=false
 foam.instanceMatrix.setUsage(T.DynamicDrawUsage)
 for(let i=0;i<n*2;i++)foam.setColorAt(i,C(i%4<2?0x91d1df:0xe1faff))
 scene.add(foam)
 update.push(t=>{
  const span=splash?1.48:1.17

  for(let j=0;j<n;j++){
   let u=(j/n+t/span)%1
   // Emit at fixed time intervals, then expand and fade on the surface.
   const born=t-u*span, p=at(born), v=at(born+.057)
   const yaw=Math.atan2(v.x-p.x,v.z-p.z)
   const radius=scale*beam, dy=abs(p.y)/radius
   const contact=max(0,1-dy*dy)
   const impact=min(1,abs(v.y-p.y)/(.071*scale))
   const fade=sin(PI*u)**.59*contact
   for(let k=0;k<2;k++){
    let side=k?1:-1
    let offset=side*(radius*(.806+.21*sin(j*7.23+k)+u*1.65)+.133*impact*u)
    let size=fade*(.023+.041*impact)*scale*(.88+.19*cos(j*3.29))
    const spray=splash?max(0,sin(PI*min(1,u*2.84)))*impact*impact*.31*scale*(.72+.28*cos(j*35)):0
    dot.position.set(p.x+offset*cos(yaw),.012+spray,p.z-offset*sin(yaw))
    dot.rotation.y=yaw+side*.296
    dot.scale.set(size*1.11+.0001,size*(spray>.02?1.72:.31)+.0001,size*2.961+.0001)
    dot.updateMatrix();foam.setMatrixAt(2*j+k,dot.matrix)
   }
  }
  foam.instanceMatrix.needsUpdate=true
 })
}
function swim(g,p,pitch,roll){
 g.position.set(p.x,p.y,p.z)
 g.rotation.set(pitch,p.yaw,p.bank+roll,'YXZ')
}
// Project the articulated silhouette onto the sea. The stencil keeps overlapping
// fins and flukes from darkening the water twice. Fade with depth on a dive.
function marineShadow(body){
 const material=new T.MeshBasicMaterial({
  color:0x103c5d,transparent:true,depthWrite:false,side:T.DoubleSide,
  stencilWrite:true,stencilFunc:T.NotEqualStencilFunc,stencilRef:1,stencilZPass:T.ReplaceStencilOp
 })
 const projection=new T.Matrix4().set(1,.112,0,0, 0,0,0,.008, 0,.168,1,0, 0,0,0,1)
 const parts=[]
 body.traverse(o=>{
  if(!o.isMesh)return
  const shade=new T.Mesh(o.geometry,material)
  shade.matrixAutoUpdate=false
  scene.add(shade)
  parts.push([o,shade])
 })
 update.push(()=>{
  body.updateMatrixWorld(true)
  material.opacity=.23-.15*T.MathUtils.smoothstep(-body.position.y,.12,.67)
  for(const [o,shade] of parts){
   shade.matrix.multiplyMatrices(projection,o.matrixWorld)
   shade.matrixWorldNeedsUpdate=true
  }
 })
}
function cetaceanPair(orca){
 for(let i=0;i<2;i++){
  const {at,scale}=cetacean(orca,i),g=group(),fins=[]
  g.scale.setScalar(scale)
  const skin=orca?0x14233d:0x315872,belly=orca?0xfff9ec:0x8ba9b3
  const r=orca?.408:.234
  let tail,flukes
  batch(g,()=>{
   orb(0,0,.06,r,r*.954,orca?1.052:.648,skin)
   orb(0,-r*.46,.316,r*.928,r*.571,orca?.827:.507,belly)
   if(orca){
    orb(0,-.025,.658,.387,.32,.538,skin)
    orb(0,-.201,.741,.325,.166,.465,belly)
    orb(0,.279,-.398,.245,.109,.238,0x6d859a)
   }else{
    taper([0,.009,.421],[0,-.026,.929],.148,.047,skin)
    orb(0,-.029,.909,.053,.052,.088,skin)
   }
   taper([0,r*.59,.016],[0,orca?.836:.418,orca?-.272:-.207],r*.44,.02,skin)
   tail=group(0,0,orca?-.554:-.334)
   batch(tail,()=>{
    const length=orca?.913:.479
    taper([0,0,.114],[0,0,-length],r*.789,r*.168,skin)
    flukes=group(0,0,-length)
    batch(flukes,()=>{
     for(const d of [-1,1]){
      const f=orb(d*r*.677,0,-r*.13,r*.861,r*.14,r*.385,skin)
      f.rotation.y=d*.484
     }
    });pack(flukes)
   });pack(tail)
   for(const d of [-1,1]){
    if(orca){
     orb(d*.341,.124,.692,.052,.091,.196,white).rotation.x=-.35
     orb(d*.335,.026,.915,.031,.029,.048,0x050f24)
     orb(d*.294,-.128,-.411,.065,.104,.293,white).rotation.x=.351
    }else orb(d*.157,.044,.505,.033,.031,.039,0x0e2641)
    let fin=group(d*r*.773,-r*.226,.137);fins.push(fin)
    batch(fin,()=>orb(d*r*.494,0,-r*.341,r*.496,r*.168,r*1.11,skin).rotation.y=-d*.822)
    pack(fin)
   }
  });pack(g)
  update.push(t=>{
   const p=swimPose(at,t),beat=t*(orca?3.93:5.31)+i*1.48
   swim(g,p,p.pitch*.879+.052*sin(beat),.098*sin(t*1.41+i))
   tail.rotation.x=.321*sin(beat-.701)-.57*p.pitch
   tail.rotation.y=.092*sin(beat*.5)-p.bank
   flukes.rotation.x=.297*sin(beat-1.83)
   fins.forEach((f,k)=>f.rotation.z=(k?1:-1)*(-.157+.209*sin(beat*.5)+p.pitch*.178))
  })
  marineShadow(g)
  seaTrail(at,scale,r,true)
 }
}
cetaceanPair(true)
cetaceanPair(false)

// Retain the original landscape's deterministic planting pattern.
for(let j=0;j<100;j++)rand()



function bird(center,r,h,ph,s){
 let g=group();g.scale.setScalar(s)
 let wings=[]
 batch(g,()=>{
  orb(0,0,0,.062,.063,.211,white);orb(0,.036,.186,.067,.071,.079,white)
  rod([0,.036,.23],[0,.025,.33],.037,gold,clay,cone)
  for(let k of [-1,1]){
   let wing=group();wings.push(wing)
   batch(wing,()=>{
    rock(.212*k,0,0,.256,.04,.125,white)
    rock(.54*k,-.027,-.054,.213,.034,.079,white).rotation.y=k*.38
    rock(.718*k,-.068,-.154,.079,.03,.06,iron)
   });pack(wing)
  }
 });pack(g)
 update.push(t=>{
  let a=t*.26+ph
  g.position.set(center[0]+r*cos(a),h+.21*sin(3*a),center[1]+.72*r*sin(a))
  g.rotation.y=Math.atan2(-sin(a),.72*cos(a));g.rotation.z=.23
  wings.forEach((o,i)=>o.rotation.z=(i?1:-1)*(.22+.45*sin(7.1*t+ph*6)*max(.09,sin(t+ph))))
 })
}
for(let i=0;i<4;i++)bird([5.4,9.25],3+i*.51,2.66+.32*i,.6+i*.226,.57+.05*i)
for(let i=0;i<3;i++)bird([-7.24,-6.81],2.9+.35*i,3.34+i*.42,4.89+.29*i,.67)
// A small rescue helicopter on a circuit between the bases
{
 let g=group(),rotor;g.scale.setScalar(.68)
 batch(g,()=>{
  orb(0,0,.02,.32,.346,.61,0xff6714,gloss)
  orb(0,.034,.251,.309,.313,.412,iron,gloss)
  box(0,-.107,.01,.67,.078,.44,red)
  rod([0,0,-.14],[0,.19,-1.23],.104,red)
  box(0,.3,-1.18,.05,.39,.22,0xff7120).rotation.x=-.22
  cyl(0,.35,0,.044,.28,iron)
  rotor=group(0,.49,0)
  batch(rotor,()=>{for(let a of [0,PI/2])box(0,0,0,.068,.028,2.15,0x36485b).rotation.y=a})
  for(let i of [-1,1]){
   rod([i*.243,-.403,-.475],[i*.243,-.403,.461],.03,iron)
   for(let j of [-1,1])rod([i*.243,-.403,j*.22],[i*.19,-.126,j*.22],.026,iron)
  }
 });pack(g);pack(rotor)
 wander(g,[[5.32,2.12,-6.34],[6.25,4,-3.86],[8,4.89,4.27],[2,4.36,10.7],[-6,4.2,7.1],[-6.2,4,-3.26]],1.12,.012,.11)
 update.push(t=>rotor.rotation.y=t*22)
}


// Two wyverns. The wing spars pivot at the shoulder and wrist. Each membrane
// is sampled between adjacent fingers with a scalloped trailing edge.
const dragons=[]
function taper(a,b,r,s,color){
 return rod(a,b,1,color,clay,new T.CylinderGeometry(s,r,1,10))
}
function dragon(id,route,scale){
 const dragon=group(),torso=group()
 dragon.add(torso);dragon.scale.setScalar(scale);dragons.push(dragon)
 const skin=id?0xcf7824:0xc44723,spine=id?0x8f4016:0x8b2217,edge=id?0xffba4e:0xff7743,ivory=0xffdfa1
 const web=id?[0xcd3325,0xba3027,0xe14b2d,0xb53225,0xd44927]:[0x8fb53c,0xaac950,0x91b53a,0xb9cb54,0x8eb342]
 const joints=[],arms=[],digits=[]
 let head
 batch(torso,()=>{
  orb(0,.025,0,.224,.205,.564,skin)
  orb(0,-.064,.109,.177,.165,.436,ivory);for(let side of [-1,1])for(let j=0;j<8;j++){let p=j/7;orb(side*(.138+.067*sin(PI*p)),.062,.36-p*.676,.023,.044,.052,edge)}
  orb(0,.066,.265,.2,.195,.32,skin)
  // Interlocking scutes, following the taper and tilt of the dragon's back.
  for(let side of [-1,1]){
   for(let j=0;j<11;j++)for(let k=0;k<3;k++){
    let v=j/10,z=.34-.736*v+.029*(k%2),angle=.38+k*.436
    let r=sqrt(max(.04,1-z*z/.314))
    let x=.219*sin(angle)*r,y=.03+.206*cos(angle)*r+.028*(1-v)
    let o=obj(forms.Scute,j%3?skin:edge,x*side,y,z,.057,.085,.039,scaleWash)
    o.rotation.order='ZXY';o.rotation.z=-side*angle;o.rotation.x=-PI/2+.151*sin(v*PI*2)
   }
   for(let i=0;i<7;i++){
    const t=i/6
    const x=side*(.116-.037*t)
    obj(forms.Spindle,edge,x,.181+.17*t,.315+.541*t,.046,.032,.069,scaleWash).rotation.x=-.45
   }
  }
  for(let j=0;j<8;j++){
   const z=.416-j*.088,r=sqrt(max(.03,1-(z-.109)**2/.19))
   obj(forms.Dune,j%2?0xffd48b:0xeab875,0,-.068-.154*r,z,.123*r,.028,.055)
  }

  const neck=[[0,.102,.29],[0,.146,.52],[0,.264,.715],[0,.33,.89]]
  for(let j=0;j<3;j++){
   taper(neck[j],neck[j+1],.161-.02*j,.145-.02*j,skin)
   orb(...neck[j+1],.143-j*.017,.143-j*.017,.146-j*.018,skin)
  }
  head=group(0,.34,.926);head.scale.setScalar(1.13)
  batch(head,()=>{
   orb(0,0,.043,.17,.154,.229,skin)
   orb(0,-.058,.238,.141,.091,.199,skin)
   orb(0,-.112,.218,.129,.053,.194,spine)
   orb(0,-.135,.206,.127,.05,.186,ivory)
   for(let s of [-1,1]){
    orb(.116*s,.016,.147,.06,.058,.072,0xfecc4e)
    orb(.147*s,.023,.17,.033,.047,.041,0x211823)
    orb(.161*s,.048,.193,.011,.013,.011,white,lit)
    orb(.079*s,-.004,.343,.023,.014,.029,spine)
    for(let n=0;n<5;n++){
     const a=.1+n*.061
     orb((.139+.02*cos(n))*s,.032-.016*n,.035+.03*n,.015,.014,.016,n%2?edge:ivory)
     if(n<3)taper([.091*s,-.096,a+.121],[.1*s,-.131,a+.13],.016,.001,ivory)
    }
    tube(curve([[.084*s,.084,.19],[.141*s,.103,.119],[.157*s,.081,.011]]),.011,edge,clay,9)
    taper([.092*s,.085,-.036],[.195*s,.243,-.29],.067,.003,ivory)
    taper([.11*s,.023,-.04],[.263*s,.055,-.195],.078,.005,edge)
    taper([.087*s,.107,.007],[.163*s,.072,.21],.052,.016,skin)
    taper([.112*s,-.086,.28],[.112*s,-.155,.28],.019,.003,white)
   }
  });pack(head)
  for(let j=0;j<9;j++){
   let t=j/8,z=-.43+t*1.25,y=.185+.26*pow(t,3)
   taper([0,y-.043,z],[0,y+.116+.023*sin(j),z-.113],.063,0,spine)
  }
  for(let s of [-1,1]){
   orb(.164*s,-.065,-.279,.096,.128,.219,skin)
   taper([.16*s,-.053,-.32],[.284*s,-.163,-.5],.084,.055,skin)
   taper([.284*s,-.163,-.5],[.21*s,-.19,-.83],.065,.039,skin)
   for(let j=-1;j<=1;j++)taper([.21*s,-.19,-.804],[.22*s+j*.049,-.233,-.948],.025,.003,ivory)
   const arm=group(.145*s,.108,.21);arms.push(arm)
   batch(arm,()=>{
    const elbow=[.422*s,.105,-.098],wrist=[.85*s,.178,.226]
    taper([0,0,0],elbow,.095,.068,skin)
    taper(elbow,wrist,.073,.055,skin)
    orb(...wrist,.082,.078,.079,skin)
    taper(wrist,[.91*s,.23,.386],.043,.001,ivory)
    const fan=group(...wrist);digits.push(fan)
    batch(fan,()=>{
     const fingers=[[1.17,-.12,.081],[1.141,-.173,-.557],[.846,-.201,-.984],[.373,-.227,-1.243],[-.134,-.199,-1.215],[-.805,-.206,-.807]].map(([x,y,z])=>V(x*s,y,z))
     for(let [i,p] of fingers.entries()){
      taper([0,0,0],p.toArray(),i?.039:.058,.012,skin)
      taper([0,.036,0],[p.x*.96,p.y*.96+.017,p.z*.96],.015,.006,edge)
      if(i===0)continue
      const pos=[],ix=[],N=9
      for(let j=0;j<=N;j++)for(let k=0;k<=N;k++){
       const u=j/N,v=k/N
       const q=fingers[i-1].clone().lerp(p,v).multiplyScalar(u*(1-.21*sin(PI*v)*u**3))
       q.y+=.017*sin(PI*u)-.063*sin(PI*v)*u
       pos.push(...q)
       if(k&&j){const a=j*(N+1)+k;ix.push(a,a-1,a-N-1,a-1,a-N-2,a-N-1)}
      }
      for(let line=1;line<4;line++){
       const pts=[],v=line/4
       for(let l=0;l<=12;l++){
        let u=.22+.776*l/12,ratio=v+.019*sin(l*1.8+line)
        const q=fingers[i-1].clone().lerp(p,ratio).multiplyScalar(u*(1-.21*sin(PI*ratio)*u**3))
        q.y+=.017*sin(PI*u)-.063*sin(PI*ratio)*u+.005
        pts.push(q.toArray())
       }
       tube(curve(pts),line===2?.0058:.0039,id?0xff7943:0xc2c853,clay,16)
      }
      let geo=new T.BufferGeometry()
      geo.setAttribute('position',new T.Float32BufferAttribute(pos,3));geo.setIndex(ix);geo.computeVertexNormals()
      obj(geo,web[i-1],0,0,0,1,1,1,scaleWash)
     }
    });pack(fan);fan.children.forEach(m=>{m.material=m.material.clone();m.material.side=T.DoubleSide})
    const v=[0,0,0,...elbow,...wrist,.04,-.07,-.58]
    const geo=new T.BufferGeometry();geo.setAttribute('position',new T.Float32BufferAttribute(v,3))
    geo.setIndex([0,1,2,0,3,1,1,3,2]);geo.computeVertexNormals();obj(geo,web[4],0,0,0,1,1,1,scaleWash)
   });pack(arm);arm.children.filter(m=>m.isMesh).forEach(m=>{m.material=m.material.clone();m.material.side=T.DoubleSide})
  }
 })
 pack(torso)
 let base=torso
 for(let i=0;i<12;i++){
  const link=group(0,0,i?-.143:-.36);base.add(link);base=link;joints.push(link)
  batch(link,()=>{
   let r=.135*(1-i/13)
   taper([0,0,.019],[0,0,-.16],r,r-.009,skin)
   taper([0,r*.74,0],[0,r*1.7,-.09],r*.4,0,spine)
   if(i===11){rock(0,0,-.185,.095,.039,.162,spine);taper([0,0,-.19],[0,0,-.39],.077,0,edge)}
  });pack(link)
 }
 const path=curve(route,true),len=path.getLength()
 const shadow=group()
 const shadowMat=new T.MeshBasicMaterial({color:0x153e63,transparent:true,opacity:.246,depthWrite:false,side:T.DoubleSide,stencilWrite:true,stencilFunc:T.NotEqualStencilFunc,stencilRef:1,stencilZPass:T.ReplaceStencilOp})
 const projection=new T.Matrix4().set(1,.112,0,0,0,0,0,.011,0,.168,1,0,0,0,0,1)
 const cast=[],pigments=[],skins=new Map
 dragon.traverse(o=>{
  if(!o.isMesh)return
  const kind=materials.indexOf(o.userData.packed)+'/'+o.material.side // each dragon glows on its own at night
  if(!skins.has(kind)){skins.set(kind,o.material.clone());if(o.material.emissive)pigments.push(skins.get(kind))}
  o.material=skins.get(kind)
  const silhouette=new T.Mesh(o.geometry,shadowMat);silhouette.userData.silhouette=true
  silhouette.matrixAutoUpdate=false;shadow.add(silhouette)
  cast.push([o,silhouette])
 })
 update.push(t=>{
  const u=(t*(id?1.58:1.43)/len)%1,p=path.getPointAt(u),v=path.getTangentAt(u),next=path.getTangentAt((u+.016)%1)
  const beat=t*4.42+id*.79,thrust=.4+.6*(.5+.5*sin(t*1.15+id))
  dragon.position.copy(p);dragon.position.y+=.078*cos(beat)*thrust+.08*sin(t*1.51)
  dragon.rotation.order='YXZ';dragon.rotation.y=Math.atan2(v.x,v.z)
  dragon.rotation.x=-Math.asin(v.y)+.052*cos(beat)
  dragon.rotation.z=T.MathUtils.clamp((v.x*next.z-v.z*next.x)*1.65,-.57,.57)
  arms.forEach((wing,i)=>{
   const s=i?1:-1
   wing.rotation.z=s*(.04+.52*thrust*sin(beat))
   digits[i].rotation.z=s*(-.12+.42*thrust*sin(beat-.93))
   digits[i].rotation.y=s*(.046+.175*thrust*cos(beat))
  })
  head.rotation.y=.16*sin(1.51*t);head.rotation.x=.06*cos(beat-.43)
  joints.forEach((joint,j)=>{joint.rotation.y=.074*sin(2.6*t-.43*j+id);joint.rotation.x=-.037*cos(beat-.31*j)-.02})
  for(let mat of pigments)mat.emissive.set(id?0xfa7321:0xf96024).multiplyScalar(.068*light);dragon.updateMatrixWorld(true)
  for(const [o,shape] of cast){
   shape.matrix.multiplyMatrices(projection,o.matrixWorld);shape.matrixWorldNeedsUpdate=true
  }
 })
}
dragon(0,[[-16.3,3.21,-8.1],[-13.45,3.62,-10.41],[-8.6,4.32,-10.43],[-6.47,4.83,-6.22],[-9.4,5.84,-2.74],[-15.92,3.42,-1.25],[-17.92,2.94,-4.27]],.93)
dragon(1,[[1.6,2.14,13.82],[-3.51,2.42,11.72],[-3.7,3.44,7.7],[1.35,4.21,6.72],[7.46,3.58,8.74],[8.12,2.45,12.65],[5.12,2.2,14.03]],.91)


// Beach amenities, observation tower and airfield
{
 const x=6.24,z=1.11
 // Eight flat sides catch the light, with slit windows climbing two of them.
 const oct=(y0,y1,r0,r1,c)=>{const geo=new T.CylinderGeometry(r1,r0,y1-y0,8,1,false,PI/8).toNonIndexed();geo.computeVertexNormals();return obj(geo,c,x,(y0+y1)/2,z)}
 oct(.43,2.02,.245,.165,0x86aee2);oct(2.0,2.07,.18,.225,0x9cc0ee);oct(2.07,2.24,.225,.215,0x7da5da);oct(2.24,2.28,.235,.235,0xa9caf2)
 oct(2.28,2.4,.15,.125,0x7da5da);oct(2.4,2.44,.15,.15,0xa9caf2);oct(2.44,2.56,.09,.07,0x7da5da);oct(2.56,3.12,.034,.006,0x5f87bf)
 for(let i=0;i<9;i++)for(const a of [.0,.785,-.785,1.57]){
  const y=.72+i*.142,r=.245-.08*(y-.43)/1.59;if((i+(a?1:0))%2&&a!==0)continue
  box(x+r*.925*sin(a),y,z+r*.925*cos(a),.032,.072,.012,0x2f4f86).rotation.y=a
 }
 for(let i=0;i<8;i++){const a=i*PI/4;box(x+.207*sin(a),2.155,z+.207*cos(a),.07,.075,.012,0xffe9b0,windows).rotation.y=a}
}
box(-2.32,.522,-1.19,.91,.034,.55,0x739bb8)
box(-2.32,.584,-1.19,.024,.122,.62,white)
for(let d of [-1,1])box(-2.32,.548,-1.19+.244*d,.91,.016,.017,white)
plane(3.94,6.88,0xff7c16);plane(7.06,3.64,0x91b52a)
// Spotted tissue beds, coastal dunes and drifts of foliage
for(let i=0;i<630;i++){
 const id=pick([0,0,0,1,2,3]),[x,,z]=rim(id,R(0,tau),R(.17,.787)),r=R(.06,.35)
 if(id===3&&x< -10.03-.36*(z-7.5))continue
 const c=pick([[0x99b558,0xd9c994,0xb2c473],[0xe0b496,0xcf9e86,0xffd9b9],[0x55576a,0x35475e,0x536377],[0xf7d4a5,0xe2ad92,0xddaa8e]][id])
 const squash=R(.53,1.16)
 // Sand and slate carry their own painted cells; only the meadow keeps loose dabs.
 // The campus lawns are painted into the ground, so nothing loose lands there.
 if(id===0&&c!==0xd9c994&&hypot((x+.35)/4.1,(z-2.95)/3.05)>.98)obj(forms.Dune,c,x,.479,z,r,.015,r*squash,shadeWash)
}
for(let j=0;j<520;j++){
 let [x,,z]=rim(0,R(0,tau),R(.58,.85))
 if((x<-1.6&&z<.49&&z>-3.52)||(x>2.6&&x<5.37&&z>-1.38&&z<1.48)||(x>-3.32&&x<1&&z>3.34)||(x>-.4&&x<3.12&&z< -2.9)||(x< -1&&z<-1)||(x>3&&z>1.9)||(z>3.2&&abs(x)<1.6)||!free(x,z,.22))continue
 let r=R(.087,.202)
 obj(forms.Canopy,pick([0x255539,0x709332,0x4e722d,0x92b83c,0x92a33a]),x,.54,z,r,r*R(1.03,2.21),r,leafWash)
}
seed=2612664881
// Pink mitotic spindles and microscope plates
for(let [x,z] of [[-8.11,-2.45],[3.6,2.66],[-1.296,8.12],[-11.39,7.16],[-6.91,6.91],[-13.46,7.934],[9.111,-2.716],[4.98,-.74]]){
 let angle=R(-1,1),a=cos(angle),b=sin(angle)
 obj(forms.Spindle,0xd78eb8,x,.641,z,.41,.096,.152).rotation.y=-angle
 orb(x,.724,z,.114,.066,.087,0x8b568e)
 for(let d of [-1,1])for(let k of [-1,1])taper([x+.22*a*d,.63,z+.22*b*d],[x+.55*a*d+k*.13*b,.69,z+.55*b*d-k*.13*a],.065,.007,0xe8aac5)
}
for(let j=0;j<512;j++)rand()
seed=2925317704
// Switchback ladder ascending the volcano
{
 const side=t=>slope(.766,t)
 for(let d of [-1,1]){
  tube(curve(Array.from({length:23},(_,i)=>{let [x,y,z]=side(.29+.62*i/22);return [x+.09+d*.089,y+.08,z+.096-d*.13]})),.024,iron)
 }
 for(let i=0;i<=13;i++){
  let [x,y,z]=side(.29+.62*i/13)
  rod([x+.001,y+.08,z+.226],[x+.179,y+.08,z-.034],.019,iron)
 }
 {const [x,y,z]=side(.25);const o=box(x+.12,y+.14,z+.12,.42,.36,.36,0x8d8478);o.rotation.y=.8;const lid=box(x+.12,y+.33,z+.12,.47,.05,.41,0xb0a696);lid.rotation.y=.8}
 const cart=group()
 batch(cart,()=>{
  box(0,0,0,.298,.284,.383,0xb29948);box(0,.043,0,.316,.126,.393,0x4d503f)
  box(0,.184,0,.343,.076,.413,0xe0c263)
  for(let d of [-1,1])box(d*.11,0,.198,.024,.317,.026,0xd2a43a)
 });pack(cart)
 cart.rotation.y=.92;cart.rotation.z=-.44
 update.push(t=>{const [x,y,z]=side(.604+.243*sin(.55*t));cart.position.set(x+.145,y+.179,z+.166)})
}


// A sea serpent, a kraken and the small schools around the reef
function ripple(x,z,r){
 for(let i=0;i<17;i++){
  const a=R(0,tau),d=R(.75,1.18)*r
  orb(x+d*cos(a),.018,z+d*sin(a),.036*r,.018,.146*r,0xb7eef6).rotation.y=-a
 }
}
{
 const g=group(6.82,0,-10.57)
 batch(g,()=>{
  const path=curve([[0,-.22,.24],[0,.56,.27],[.05,1.11,.26],[.28,1.31,.28],[.51,1.176,.36]])
  tube(path,.223,0x128576)
  tube(curve([[.132,.02,.368],[.153,.56,.401],[.244,1.07,.405],[.386,1.122,.422]]),.092,0x83d5a1)
  orb(.488,1.205,.33,.282,.229,.267,0x0c786f)
  orb(.633,1.076,.49,.217,.144,.216,0x189387)
  for(let j=0;j<6;j++)taper([-.09,.28+j*.177,.14],[-.302,.506+j*.177,.084],.088,.01,0x184b51)
  for(let d of [-1,1]){
   taper([.375+d*.092,1.361,.267],[.341+d*.16,1.694,.106],.074,0,0xaaeab5)
   orb(.49+d*.154,1.241,.519,.053,.063,.042,0xffed94)
   orb(.49+d*.154,1.248,.541,.028,.04,.042,iron)
  }
 });pack(g);update.push(t=>{g.position.y=.073*sin(t*2);g.rotation.y=.26*cos(1.4*t)})
 ripple(6.82,-10.3,.42)
 for(let j=0;j<3;j++){
  let x=6.39-j*.33,z=-11.12-.673*j
  orb(x,0,z,.205,.424-.06*j,.373,0x0a8277);ripple(x,z,.358)
  obj(cone,0x1c615a,x,.386-.059*j,z,.102,.37,.113)
 }
}
{
 const x=17.31,z=-8.28
 const g=group(x,.39,z)
 batch(g,()=>{
  orb(0,.303,-.06,.54,.632,.504,0xaf4930)
  orb(0,-.046,.08,.478,.36,.491,0xcb5834)
  orb(0,-.031,.567,.152,.141,.224,0xb2472c)
  for(let d of [-1,1]){
   orb(d*.249,.066,.472,.113,.126,.107,0xffdc94)
   orb(d*.253,.057,.513,.092,.099,.094,0x2e1a29)
   orb(d*.244-.018,.091,.595,.027,.026,.022,white)
  }
  for(let j=0;j<8;j++){let a=j*2.4;orb(.283*cos(a),.814,.255*sin(a)-.037,.075,.059,.079,0xef955b)}
 });pack(g);update.push(t=>g.position.y=.39+.082*sin(t*1.84))
 for(let j=0;j<8;j++){
  const a=tau*j/8,arm=group(x,.04,z)
  arm.rotation.order='YXZ';arm.rotation.y=-a
  batch(arm,()=>{
   let h=j%3===1?.57:1.12
   const path=curve([[.16,.042,0],[.52,-.157,0],[.81,.081,.01],[1.07,h*.54,.11],[.98,h,.19],[.748,h*.87,.266],[.811,h*.75,.294]])
   for(let i=0;i<23;i++){
    let p=path.getPointAt(i/23),q=path.getPointAt((i+1)/23),r=.126-i*.0044
    taper(p.toArray(),q.toArray(),r,r-.003,0xb84a2b)
    orb(...p,r,r,r,0xb84a2b)
    if(i>8&&i%2===0)orb(p.x-r*.66,p.y,p.z+.54*r,r*.46,r*.46,r*.43,0xff9d69)
   }
  });pack(arm);ripple(x+.84*cos(a),z+.84*sin(a),.206)
  update.push(t=>arm.rotation.z=.097*sin(j+t*2.1))
 }
}
for(let i=0;i<5;i++){
 const at=turtleRoute(i),g=group(),fins=[]
 batch(g,()=>{
  orb(0,.038,0,.269,.169,.332,0x487752)
  for(let j=0;j<6;j++)rock(.143*cos(j*tau/6),.131,.174*sin(j*tau/6),.105,.054,.108,0x91aa58)
  rock(0,.174,0,.119,.063,.134,0x7a9e45)
  orb(0,.033,.393,.118,.114,.173,0x62a574)
  for(let k of [-1,1])for(let d of [-1,1]){
   let fin=group(k*.187,.03,d*.137);fins.push(fin)
   batch(fin,()=>rock(k*(d>0?.142:.088),0,d>0?-.012:-.05,d>0?.232:.142,.04,d>0?.081:.074,0x63a376));pack(fin)
  }
 });pack(g)
 // The front flippers row back together, then lift forward for the next stroke. The back pair trails and steers.
 update.push(t=>{
  const p=swimPose(at,t),beat=turtleBeat(i,t),pull=sin(beat),reach=cos(beat)
  swim(g,p,.4*p.pitch-.035*reach,0)
  fins.forEach((f,j)=>{
   const side=j<2?-1:1,front=j%2
   f.rotation.set(0,side*(front?.3+.52*pull:.62+.11*reach)+(front?0:p.bank),side*(front?.06-.3*reach:-.05))
  })
 })
}
// Rays undulate as a loose group behind the northern islands.
for(let i=0;i<4;i++){
 const at=rayRoute(i),g=group(),wings=[]
 let tail
 batch(g,()=>{
  orb(0,.059,0,.274,.097,.397,0x315c8e)
  for(const d of [-1,1]){
   const f=group(d*.162,.051,-.028);wings.push(f)
   batch(f,()=>rock(.163*d,0,0,.288,.063,.232,0x315f8f).rotation.y=.36*d);pack(f)
   orb(.107*d,.127,.16,.029,.032,.034,iron)
  }
  tail=group(0,.065,-.225)
  batch(tail,()=>tube(curve([[0,0,0],[0,-.014,-.45],[.129,-.015,-.852]]),.022,0x294766));pack(tail)
 });pack(g);g.scale.setScalar(i===0?1.055:.732)
 update.push(t=>{
  const p=swimPose(at,t),beat=t*2.418-i*.741
  swim(g,p,p.pitch,.041*cos(beat))
  wings.forEach((f,k)=>f.rotation.z=(k?1:-1)*.45*sin(beat))
  tail.rotation.y=.233*sin(beat-.876)
 })
}

// Each fish follows the same bend with a small delay and its own tail stroke.
for(let i=0;i<13;i++){
 const at=fishRoute(i),g=group()
 let tail
 const color=[0x164c76,0x1d557c,0x185785,0x215e86][i%4]
 batch(g,()=>{
  orb(0,.012,.039,.083,.084,.211,color)
  orb(-.022,.076,.081,.034,.019,.132,0x468daa)
  for(const d of [-1,1]){
   orb(d*.049,.04,.172,.014,.016,.016,0x142c4a)
   rock(.082*d,.022,-.02,.044,.016,.088,color).rotation.y=-d*.83
  }
  tail=group(0,.012,-.119)
  batch(tail,()=>{
   taper([0,0,.024],[0,0,-.137],.063,.019,color)
   for(const d of [-1,1])rock(.042*d,0,-.167,.041,.039,.101,color).rotation.y=-d*.541
  });pack(tail)
 });pack(g);g.scale.setScalar(.884+.094*cos(i*4.1))
 update.push(t=>{
  const p=swimPose(at,t),stroke=sin((9.55+.19*(i%4))*t+i*1.741)
  swim(g,p,.36*p.pitch,.069*stroke)
  g.rotateY(stroke*.087);tail.rotation.y=-.596*stroke
 })
}

// Spotted harbor seals alternate between paddling low and lifting their noses.
for(let i=0;i<2;i++){
 const at=sealRoute(i),g=group(),front=[],hind=[]
 const fur=i?0x89796d:0x667485,spot=i?0x534b4b:0x39465f,s=i?.829:1
 let head
 batch(g,()=>{
  orb(0,0,-.045,.268,.246,.721,fur)
  orb(0,-.109,.109,.244,.149,.577,0xbab9ae)
  head=group(0,.074,.388)
  batch(head,()=>{
   orb(0,.031,.099,.213,.223,.326,fur)
   orb(0,.133,.309,.249,.242,.234,fur)
   for(const d of [-1,1]){
    orb(d*.066,.065,.529,.102,.084,.088,0xe2d4bb)
    orb(d*.114,.193,.495,.042,.043,.034,0x142335)
    orb(d*.111,.208,.526,.012,.012,.011,white)
    for(let j=0;j<3;j++)rod([d*.094,.041+j*.029,.589],[d*.284,.01+j*.052,.585-j*.033],.0057,0xffedd0)
   }
   orb(0,.116,.601,.048,.035,.037,0x201e30)
  });pack(head)
  for(const d of [-1,1]){
   let f=group(d*.213,-.026,.191);front.push(f)
   batch(f,()=>orb(d*.125,0,-.084,.112,.059,.247,spot).rotation.y=-d*.849);pack(f)
   let h=group(d*.051,.015,-.594);hind.push(h)
   batch(h,()=>orb(d*.073,0,-.139,.104,.055,.239,spot).rotation.y=d*.41);pack(h)
   for(let j=0;j<9;j++){
    let z=-.526+.104*j,a=.427+.683*(.5+.5*cos(j*3.631+d)),k=sqrt(1-((z+.045)/.721)**2)
    orb(d*.263*k*sin(a),.24*k*cos(a),z,.036,.026,.042,spot)
   }
  }
 });pack(g);g.scale.setScalar(s)
 update.push(t=>{
  const p=swimPose(at,t),a=t*3.34+i*.86,peek=.5+.5*cos(t*.99+i*1.74)
  swim(g,p,.529*p.pitch-.094*peek,.19*sin(a*.449))
  head.rotation.x=.113*sin(a)-.545*peek
  head.rotation.y=.239*sin(.84*t+i)
  front.forEach((f,k)=>{
   const d=k?1:-1
   f.rotation.z=d*(.387*cos(a)-.229)
   f.rotation.y=d*(.624*sin(a)-.223)
   hind[k].rotation.y=.548*sin(a-.847)+d*.115
   hind[k].rotation.x=.126*cos(a)
  })
 })
 marineShadow(g)
 seaTrail(at,s,.254,false)
}
// Preserve the downstream random sequence after retiring the fixed ripple rings.
for(let j=0;j<68;j++)rand()


// Small-scale architecture, plantings and working equipment
function lattice(x,z,w,d,y){
 for(let a of [-1,1]){
  for(let b of [-1,1])box(x+a*w/2,.5+y/2,z+b*d/2,.048,y,.048,wood)
  for(let j=0;j<3;j++){
   box(x,.5+y-j*.09,z+a*d/2,w,.029,.024,wood)
   box(x+a*w/2,.5+y-j*.09,z,.024,.029,d,wood)
  }
 }
}
seed=3790502708
arrange(5.39,4.54,5.37,5.38,.684,.787,()=>{
for(let k=0;k<4;k++){
 const g=group(5.03+k*.464,.386,4.982)
 batch(g,()=>{
  let hoop=new T.TorusGeometry(.103,.03,7,20)
  obj(hoop,0x243743)
  for(let i of [-1,1])rod([i*.075,.065,0],[i*.086,.172,-.03],.011,0x8d6138)
 });pack(g)
}
})
arrange(-12.52,-2.51,-12.47,-2.52,.739,.93,()=>{
for(let k=0;k<9;k++){
 const x=-13.15+k*.28,y=3.28,z=-2.51
 rod([x,y,z],[x+.14,y+.154,z],.016,0xa03320)
 rod([x+.14,y+.154,z],[x+.28,y,z],.016,0xa03320)
 box(x+.14,y+.154,z,.294,.027,.055,0xb94225)
}
},1.05)
// Garden paths pass between the academic buildings.
// Soft clumps of rounded pads, light on top and deep green underneath.
function agave(x,z,k){
 for(let i=0;i<5;i++){
  const a=i*2.4+x*3,out=i?k*.34:0,X=x+out*cos(a),Z=z+out*.8*sin(a),n=i%2?2:3,r=k*(i?.2:.25)
  for(let j=0;j<n;j++){
   const y=.47+r*(.7+1.12*j),s=r*(1-.17*j)
   orb(X+.12*r*sin(j*3+i),y,Z,s,s*.92,s*.95,[0x5f8d3c,0x8db548,0xabc957][min(2,j+(i?0:1)*(j>0))],leafWash)
  }
 }
}
for(let [x,z] of [[-15.42,-2.84],[-15.66,-2.34],[-13.45,-.49],[-7.41,-2.23],[-7.67,-4.17],[-8.53,-.81],[-9.38,8.16],[-7.94,5.481],[-8.03,11.726],[-10.32,6.35],[-.24,8.04],[.37,8.22],[8.56,-1.72],[12.88,-.87],[1.11,4.36],[-4.1,2.67],[2.48,.33]])agave(x,z,.477)
for(let i=0;i<120;i++){
 let a=2.4*i,s=.44+.387*(.5+.5*sin(i*2.47)),[x,,z]=rim(0,a,s)
 if(!free(x,z,.26)||z<-1.33||x>3)continue
 for(let d=0;d<3;d++){
  const q=a+2.09*d,X=x+.095*cos(q),Z=z+.084*sin(q)
  const h=.11+.049*sin(i)
  rod([x,.49,z],[X,.49+h,Z],.014,0x798532)
  orb(X,.49+h,Z,.038,.031,.039,d===0?0xf6cd58:0xfff4cd)
 }
}
// Reference-scale benches, cell culture flasks and suspended samples
function helix(x,z,s,c){
 const g=group(x,.497,z);g.scale.setScalar(s)
 batch(g,()=>{
  const at=(t,d)=>[d*.138*cos(t*8.9),t*.819,d*.138*sin(t*8.9)]
  for(let d of [-1,1])tube(curve(Array.from({length:25},(_,j)=>at(j/24,d))),.024,c,clay,30)
  for(let j=0;j<=10;j++)rod(at(j/10,-1),at(j/10,1),.014,j%2?white:0xe26f83)
  cyl(0,.056,0,.18,.105,iron)
 });pack(g)
 update.push(t=>g.rotation.y=t*.42+x)
}
helix(13.708,-1.698,.869,0xd98bff);helix(-11.41,-2.53,.92,0x41bdda);
for(let [x,z,s] of [[-14.72,7.32,.611],[-9.83,5.31,.53]]){
 const g=group(x,1.11,z);g.scale.setScalar(s);g.rotation.y=.804
 let wings=[]
 batch(g,()=>{
  orb(0,.12,0,.083,.085,.376,0x6d4433);orb(0,.092,.329,.119,.118,.114,0x4a392f)
  rod([0,.062,.383],[0,-.139,.721],.019,iron)
  for(let d of [-1,1]){
   let f=group(0,.158,.027);wings.push(f)
   batch(f,()=>obj(forms.Spindle,0xc1dbdd,.338*d,0,-.136,.372,.017,.123).rotation.y=.38*d);pack(f)
   for(let j=0;j<3;j++){
    let u=[d*.22,.143,.163-j*.165],v=[d*.426,-.21,.217-j*.25]
    rod([0,.109,u[2]],u,.017,iron);rod(u,v,.016,iron)
   }
  }
 });pack(g)
 update.push(t=>{g.position.y=1.31+.149*sin(2*t+x);wings.forEach((w,j)=>w.rotation.z=(j?1:-1)*sin(t*26)*.713)})
}
// Overlapping contour rings of foam at breaking waves and breaching animals
for(let [x,z,r] of [[17.31,-8.28,.891],[6.82,-10.28,.435]]){
 for(let i=0;i<2;i++){
  let o=group(x,.046,z)
  batch(o,()=>{
   for(let k=0;k<4;k++){
    const points=Array.from({length:12},(_,j)=>{const a=k*1.57+j*.09;return [cos(a)*r,.0,sin(a)*r]})
    tube(curve(points),.014,0xcaeef0,clay,12)
   }
  });pack(o)
  update.push(t=>{let a=(.492*t+i*.5)%1;o.position.y=.046-.048*a;o.scale.setScalar(.58+.81*a);o.rotation.y=.3*sin(t*.66)+i})
 }
}

// Woods grow in discrete groves, with the western canopy tracking the coastal artery.
for(const [u,v,w,d,count] of [[743,761,63,83,131],[708,729,41,46,36],[1060,823,83,29,69],[1134,796,44,39,37],[1271,680,43,50,54],[1134,638,59,34,50],[1091,671,25,41,17],[1154,532,64,37,45],[895,533,40,37,30],[951,496,48,27,32],[939,933,14,16,8]]){
 for(let i=0;i<count;i++){
  const a=i*2.4,r=sqrt(rand()),x=(u+w*r*cos(a)-960)/50,z=(v+d*r*sin(a)-655)/33
  if((v<900&&hypot(x-3.59,z-.128)<1.093)||(v<900&&insideLand(0,x,z)>.928)||!free(x,z,.157))continue
  let k=R(.248,.628)
  obj(forms.Canopy,pick([0x29573e,0x54732e,0x86a93a,0x385f32,0x668035]),x,.478+k*.301,z,k*.424,k*.488,k*.43,leafWash).rotation.y=a
  obj(forms.Dune,pick([0xa5bd51,0x85ad42,0x598632]),x-.08,.478+k*.72,z+.021,k*.176,.042,k*.19,leafWash)
 }
}
for(let i=0;i<19;i++)rand() // keeps the scenery that follows in place
// A small colony of blue-grey cells rests on the lawn beside the pool.
{
 const g=group(0,.486,.12)
 batch(g,()=>{
  const cell=(x,z,r,ring,turn,lift)=>{
   const squash=.8
   obj(forms.Dune,0x44606f,x+.012,lift,z+.03,r*1.03,.02,r*squash*1.05,shadeWash).rotation.y=turn
   obj(forms.Dune,ring?0x86908f:0x5f8294,x,lift+.008,z,r,.022,r*squash,shadeWash).rotation.y=turn
   if(ring)obj(forms.Dune,0x5f8294,x,lift+.014,z,r*.8,.022,r*squash*.78,shadeWash).rotation.y=turn
   orb(x,lift+.032,z,r*.42,.009,r*.3,0x46677a,shadeWash).rotation.y=turn
  }
  for(const c of [[2.08,-.9,.34,0,.2,0],[1.84,-.52,.33,0,.5,.004],[1.52,-.5,.27,0,.3,.008],[1.8,-1.24,.31,0,.4,.012],[1.36,-.68,.3,1,.5,.016],[1.79,-.86,.29,1,.6,.02]])cell(...c)
 });pack(g)
}
// Blue-grey cells overlap down the south shore, turning navy at the waterline.
{
 const g=group(),h=j=>{const v=sin(j*57.31)*43758.5453;return v-Math.floor(v)}
 batch(g,()=>{
  const cell=(x,y,z,r,tall,tone,core,turn=0)=>{
   obj(ball14,tone,x,y,z,r,tall,r*.8,shadeWash).rotation.y=turn
   orb(x+.02,y+tall*.93,z+r*.1,r*.4,tall*.16,r*.27,core,shadeWash).rotation.y=turn
  }
  // Loose cells on the sand, inland of the path
  for(const [x,z,r] of [[-2.95,5.36,.25],[-3.32,5.62,.2],[-2.36,5.36,.27],[-1.98,5.2,.3],[-1.56,5.3,.26]])cell(x,.478,z,r,.035,0x5c7f90,0x44657a,x)
  // [distance from the centre, height, count, size, dome, colours]
  const rows=[[.95,.46,6,.3,.07],[.98,.4,6,.3,.12],[1.003,.3,6,.29,.15],[1.018,.13,6,.24,.17],[1.026,-.02,5,.21,.15]]
  rows.forEach(([s,y,n,r,tall],row)=>{
   for(let i=0;i<n;i++){
    const a=(row>2?1.745:1.725)+(row>2?.19:.25)*(i+.5*(row%2)+.3*(h(i+row*20)-.5))/(n-.5),[x,,z]=rim(0,a,s),navy=row>2,k=h(i*3+row*11)
    cell(x,y,z,r*(.88+.26*h(i+row*31)),tall,navy?[0x2c4170,0x253862,0x365080][Math.floor(k*3)]:[0x5a7c8c,0x537485,0x64879a][Math.floor(k*3)],navy?0x192a50:0x416074,k-.5)
   }
  })
 });pack(g)
}
// Pale green shrubs line the path beside the western wood.
for(const [i,[x,z]] of [[-3.0,1.35],[-3.02,1.68],[-2.98,2.0],[-3.08,2.3],[-3.0,2.62],[-3.14,3.2],[-3.16,3.55],[-2.86,4.12],[-2.72,4.4],[-2.62,5.0],[-2.3,5.02],[-2.9,.95],[1.35,5.25],[2.95,2.2],[-.2,.42]].entries()){
 for(let j=0;j<4;j++){
  const a=j*2.2+i*1.7,r=(.17-.022*j)*(.9+.25*sin(i*2.9)),out=j?.13:0,X=x+out*cos(a),Z=z+out*sin(a)
  if(free(X,Z,r*.75+.08))obj(forms.Canopy,[0xa6c98a,0x98c07f,0xb5d49a][(i+j)%3],X,.49+r*.75+(j===3?.12:0),Z,r,r*.95,r,leafWash).rotation.y=a
 }
}
// Tyres hang along the quay on either side of the pier.
for(const a of [.36,.43,.5,.57,1.03,1.1,1.17,1.24]){
 const [x,,z]=rim(0,a,1.004),[x2,,z2]=rim(0,a+.02,1.004)
 const tyre=obj(new T.TorusGeometry(.105,.045,8,18),0x4a3526,x,.3,z);tyre.rotation.y=-Math.atan2(z2-z,x2-x)
}

// Pier access, sunlit deck and the gangway from the terminal.
arrange(0,0,5.37,5.38,.684,.787,()=>{
 for(let j=0;j<15;j++){
  const z=-.41-j*.113
  box(-.569,.411,z,.817,.149,.108,0xc09784)
  if(j%3===0)for(const d of [-1,1])cyl(-.569+d*.356,.368,z,.046,.808,wood)
 }
 // Handrails follow every open edge; white frames mark the three boarding points.
 const rail=(a,b,n)=>{
  rod([a[0],.8,a[1]],[b[0],.8,b[1]],.03,0x9b8a92)
  for(let j=0;j<=n;j++){const t=j/n;cyl(a[0]+(b[0]-a[0])*t,.64,a[1]+(b[1]-a[1])*t,.024,.32,iron)}
 }
 rail([-1.94,.4],[2.12,.4],10);rail([-.15,-.4],[2.12,-.4],6);rail([-1.94,-.4],[-.98,-.4],3)
 rail([-.98,-.4],[-.98,-1.98],4);rail([-.15,-.4],[-.15,-1.98],4)
 const gate=(a,b)=>{
  for(const [x,z] of [a,b])cyl(x,.97,z,.022,.98,white)
  const o=box((a[0]+b[0])/2,1.33,(a[1]+b[1])/2,hypot(b[0]-a[0],b[1]-a[1]),.24,.026,0xfbf8f0);o.rotation.y=-Math.atan2(b[1]-a[1],b[0]-a[0])
 }
 gate([-1.72,-.36],[-1.72,.36]);gate([1.93,-.36],[1.93,.36]);gate([-.94,-.62],[-.19,-.62])
})
// Exposed cells, inlaid samples and distinctively shaped assay platforms.
for(let j=0;j<56;j++){
 let a=2.4*j,r=R(.121,.396)
 let x=-15.47+.963*cos(a)*sin(j*1.42),z=-1.38+1.208*sin(a)
 if(insideLand(1,x,z)<.964)obj(forms.Dune,pick([0xcaaa94,0xe4c8ae,0xd3b6a1]),x,.473,z,r,free(x,z,r+.128)?.087:.028,r*.95,shadeWash)
}
for(let i=0;i<6;i++)germ(-14.49+.287*i,.687+.117*sin(i),-2.355+.348*cos(4*i),.149+.04*cos(i),0xe76629)
for(let i=0;i<6;i++){
 const x=-10.98+.155*i
 box(x,.674,-2.908,.158,.084,.287,white)
 orb(x,.741,-2.908,.069,.05,.072,i%2?0x324794:0x909ded)
}

seed=1213613972 // keeps the scenery that follows in place
arrange(0,0,11.87,-2.488,-.376,.845,()=>{
 box(0,.68,0,1.06,.398,.594,0x657652)
 for(let j=0;j<=6;j++)obj(new T.CylinderGeometry(.32,.32,.153,13,1,false,0,PI),j%2?0x687948:0x394535,-.454+j*.149,.877,0).rotation.z=PI/2
 box(.424,.678,.296,.184,.344,.038,iron)
})
for(let i=0;i<3;i++){
 const x=13.588+i*.266
 box(x,1.074,-3.716,.267,.51,.061,white)
 for(let j=0;j<8;j++)orb(x+.073*cos(j),1.085+.188*sin(j),-3.677,.034,.058,.018,j%2?0x5496a4:0x4fcacf)
 cyl(x,.56,-3.716,.021,.66,iron)
}


for(const [x,z,w,h] of [[5.12,3.79,.828,.419],[-12.47,-2.52,.579,.562],[-9.256,10.16,.831,1.028],[-11.34,-5.72,3.891,2.292],[10.72,-5.13,3.641,1.587],[6.24,1.11,.354,.338]]){
 poolAt(x,z,w,h,0,.63)
}
footprintTexture.needsUpdate=true
finish()
{
 const mesh=new T.InstancedMesh(discShape(26,9),discWash,corpuscles.length),o=new T.Object3D()
 mesh.castShadow=mesh.receiveShadow=true;mesh.frustumCulled=false;scene.add(mesh);movers.push(mesh)
 corpuscles.forEach((c,i)=>mesh.setColorAt(i,C(c.color)))
 lod.push([mesh,mesh.geometry,discShape(16,5)])
 o.rotation.order='YXZ'
 // They tumble gently as they drift, and keep a dimple turned toward the reader.
 update.push(t=>{
  corpuscles.forEach((c,i)=>{
   o.position.copy(c.at(t));o.position.y=c.still?.5+c.r*.72:.71+.035*sin(t*2.6+c.ph*40)
   o.rotation.set(.8+.24*sin(t*.9+c.ph*17),yaw+.42*sin(t*.63+c.ph*6),0);o.scale.setScalar(c.r);o.updateMatrix();mesh.setMatrixAt(i,o.matrix)
  });mesh.instanceMatrix.needsUpdate=true
 })
}
const bound=new Set
scene.traverse(o=>{
 const m=o.material
 if(o.isMesh&&m.isMeshLambertMaterial&&!landMats.includes(m)&&!bound.has(m)){bound.add(m);bindSurface(m)}
})
const team=makeTeam(scene,dryPaint)
for(const member of team.all)if(member.id!==37)poolAt(member.x,member.z,.111,.079,member.facing,.57)
footprintTexture.needsUpdate=true
// Two-pass real-time rendering. Use the current orthographic depth buffer
// for fine ink breaks at silhouettes and a narrow wash of contact shadow.
const page=new T.Scene(),view2D=new T.OrthographicCamera(-1,1,1,-1,0,1)
const depth=new T.DepthTexture(1,1,T.UnsignedInt248Type,undefined,undefined,undefined,T.NearestFilter,T.NearestFilter,undefined,T.DepthStencilFormat)
const sheet=new T.WebGLRenderTarget(1,1,{
  colorSpace:T.SRGBColorSpace,stencilBuffer:true,depthTexture:depth,
  resolveStencilBuffer:false, // nothing reads it afterwards, and copying it stalls Chrome on Windows for 8 ms a frame
  samples:software?0:Math.min(4,gfx.capabilities.maxSamples)
})
const press=new T.ShaderMaterial({
 uniforms:{pageColor:{value:sheet.texture},zbuf:{value:depth},pixel:{value:new T.Vector2},unit:{value:.03},night:uniforms.dark,soften:{value:0},depthSpan:{value:1},bleed:{value:.269}},
 depthTest:false,depthWrite:false,
 vertexShader:`varying vec2 uvPage;
 void main(){uvPage=uv;gl_Position=vec4(position.xy,0.,1.);}`,
 fragmentShader:`varying vec2 uvPage;
 uniform sampler2D pageColor,zbuf;
 uniform vec2 pixel;
 uniform float unit,night,soften,depthSpan,bleed;
 float bright(vec3 c){return dot(c,vec3(.3,.59,.11));}
 float fdepth(vec2 at){return texture2D(zbuf,at).x*depthSpan;}
 float paperNoise(vec2 p){vec3 h=fract(p.xyx*vec3(.1031,.11369,.13787));h+=dot(h,h.yzx+19.19);return fract((h.x+h.y)*h.z);}
 void main(){
   vec2 p=uvPage;
   // Subpixel color bleed softens dry joins without displacing silhouettes.
   vec4 center=texture2D(pageColor,p);
   if(soften>.5){
    // Find the direction of a stair-stepped edge and blend along it.
    float nw=bright(sqrt(texture2D(pageColor,p-pixel*.5).rgb)),se=bright(sqrt(texture2D(pageColor,p+pixel*.5).rgb));
    float ne=bright(sqrt(texture2D(pageColor,p+pixel*vec2(.5,-.5)).rgb)),sw=bright(sqrt(texture2D(pageColor,p+pixel*vec2(-.5,.5)).rgb));
    vec2 along=vec2((sw+se)-(nw+ne),(nw+sw)-(ne+se));
    along=clamp(along/(min(abs(along.x),abs(along.y))+.03),-3.,3.)*pixel;
    float edgy=smoothstep(.03,.12,max(max(nw,ne),max(sw,se))-min(min(nw,ne),min(sw,se)));
    vec4 blend=.5*(texture2D(pageColor,p-along*.2)+texture2D(pageColor,p+along*.2));
    center=mix(center,blend,edgy*.85);
   }
   vec2 nib=pixel*vec2(.62,.31);
   vec4 soak=texture2D(pageColor,p+nib)+texture2D(pageColor,p-nib);
   vec3 pigment=sRGBTransferOETF(mix(center,soak*.5,bleed)).rgb;
   float d=fdepth(p),stain=0.,stroke=0.,rim=0.;
   float fiber=paperNoise(floor(gl_FragCoord.xy));
   float coarse=paperNoise(floor(gl_FragCoord.xy*vec2(.42,.76)));
   for(int k=0;k<4;k++){
    vec2 offset=k==0?vec2(.89,.35):k==1?vec2(-.35,.89):k==2?vec2(-.89,-.35):vec2(.35,-.89);
    float delta=fdepth(p+offset*pixel)-d;
    stroke+=smoothstep(unit*2.5+.008,unit*6.5+.03,delta);
    rim+=smoothstep(unit*2.5+.012,unit*7.+.06,-delta);
    float gap=d-fdepth(p+offset*pixel*3.5);
    stain+=smoothstep(unit*7.,unit*18.,gap)*(1.-smoothstep(.5,1.7,gap));
   }
   float pressure=clamp(.174*stroke+.062*rim+.069*stain,0.,.635)*(.902+.145*coarse)*center.a;
   pigment=mix(pigment,pigment*vec3(.326,.301,.435)+vec3(.043,.037,.066),pressure*.674);
   pigment=mix(pigment,vec3(.99,.897,.79),.008*(1.-night));
   pigment+=((fiber-.5)*.011+(coarse-.5)*.006)*(1.-.55*night);
   gl_FragColor=vec4(pigment,1.);
 }`
})
page.add(new T.Mesh(new T.PlaneGeometry(2,2),press))
function renderPlate(viewWidth,world=scene,camera=cam){
 // Both cameras are orthographic. Convert adjacent depth differences to
 // world units before outlining details like glasses in the smaller studio.
 press.uniforms.depthSpan.value=camera.far-camera.near
 press.uniforms.bleed.value=camera===cam?.269:.05
 press.uniforms.soften.value=sheet.samples?0:1 // modes without hardware smoothing get it here
 const w=canvas.width,h=canvas.height
 if(sheet.width!==w||sheet.height!==h)sheet.setSize(w,h)
 press.uniforms.pixel.value.set(1/w,1/h)
 press.uniforms.unit.value=viewWidth/w
 gfx.setRenderTarget(sheet);gfx.render(world,camera)
 gfx.setRenderTarget(null);gfx.render(page,view2D)
 if(!warm){warm=true;dirty=!software;$('preview').classList.add('gone');setTimeout(()=>$('preview').remove(),700)}
}

const locations=[
 ['Lab Headquarters',-.61,1.52,3.05,'Meet the scientists, engineers and students who make up the Shalek Lab.','Meet the team','team/'],
 ['Communal Space',-3.38,1.48,-1.89,'Explore how the team shares ideas, mentors new members and spends time together.','Explore lab culture','culture/'],
 ['Collaboration Hub',5.22,1.17,4.06,'Meet the researchers and clinicians who work with the lab around the world.','Meet collaborators','team/?tab=collaborators'],
 ['Autoimmune & Inflammatory Disease Base',13.82,1.18,-3.091,'How does immune activity become excessive? Explore the lab’s research into inflammation and autoimmunity.','Explore the research','health/inflammation/'],
 ['Cancer Base',-10.66,1.36,-.699,'Explore how the lab studies individual cells to understand cancer and its treatment.','Explore the research','health/cancer/'],
 ['Infectious Disease Base',-8.46,1.26,8.154,'Explore how cells and tissues respond to infection and how those responses might be changed.','Explore the research','health/infectious-disease/']
]
let following=-1,heading=0
let W,H,span,yaw=0,pitch=.72,zoom=1,aim=V(0,1.94,0),az=0,el=.72,magnify=1,focus=aim.clone(),sel=-1,labels=true,night=false,light=0,paused=matchMedia('(prefers-reduced-motion: reduce)').matches
const icon=path=>'<svg viewBox="0 0 24 24"><path d="'+path+'"/></svg>'
function btn(id,name,path,fn){
 const b=$(id);b.ariaLabel=b.title=name;b.innerHTML=icon(path);b.onclick=fn
}
const pins=[],menu=$('menu'),info=$('info'),canvas=$('world')
function showMenu(v){menu.hidden=!v;$('explore').setAttribute('aria-expanded',v)}
$('explore').onclick=()=>showMenu(menu.hidden)
document.addEventListener('pointerdown',e=>{if(!e.target.closest('nav,#explore'))showMenu(false)})
locations.forEach(([label,x,y,z],i)=>{
 let pin=document.createElement('button'),b=document.createElement('button')
 pin.className='pin';pin.innerHTML=(i+1)+'<span>'+label+'</span>';pin.ariaLabel=label
 b.innerHTML='<b>'+(i+1)+'</b>'+label
 menu.append(b);$('pins').append(pin);pins.push(pin)
 b.onclick=pin.onclick=()=>visit(i)
 for(const o of [b,pin])for(const k of ['pointerenter','focus','pointerdown'])o.addEventListener(k,()=>early(areaFiles[i]),{once:true})
})
const toggle=document.createElement('button');toggle.className='rule';menu.append(toggle)
const report=document.createElement('a');report.href='https://cptnope.github.io/Shalek-Experiment/performance.html';report.innerHTML=icon('M4 20V11m8 9V4m8 16v-6')+'Performance report';menu.append(report)
const made=document.createElement('a');made.href='https://cptnope.github.io/Shalek-Experiment/history.html';made.innerHTML=icon('M6 3h9l4 4v14H6zM9.5 9h3m-3 4h6m-6 4h6')+'Development log';menu.append(made)
function markers(){toggle.innerHTML=icon('M2 12Q12 -3 22 12Q12 27 2 12ZM15 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0')+(labels?'Hide':'Show')+' map markers';$('pins').hidden=!labels||sel>=0||following>=0}
toggle.onclick=()=>{dirty=true;labels=!labels;markers();showMenu(false)};markers()
function followUI(){
 const flying=following!==-1
 const button=$('follow')
 button.classList.toggle('active',flying)
 button.ariaLabel=button.title=flying?'Return to map':'Follow dragon'
 button.innerHTML='<svg viewBox="0 0 36 30" style="fill:currentColor;stroke:none"><path d="M18 6L21 1L21 7L19 10L23 9L26 5L35 7L29 9L34 16Q29 13 27 18Q23 15 22 20L20 14Q19 20 14 23L15 27L10 28L12 23Q17 19 16 13L13 20Q11 15 7 18Q7 13 1 16L6 9L1 7L11 5L14 9L17 10Z"/></svg><span>'+button.title+'</span>'
 $('swap').hidden=!flying
 $('logo').hidden=flying
 $('pins').hidden=flying||sel>=0||!labels
}
function fly(id){
 if(id<0){reset();return}
 following=id;sel=-1;dirty=true;showMenu(false);info.hidden=true;followUI()
 az=.792;el=.71;heading=dragons[id].rotation.y
 magnify=span/max(5.97,4.92*W/H)
}
$('follow').onclick=()=>fly(following<0?0:-1)
$('swap').onclick=()=>fly(1-following)
followUI()
// Places drawn in detail on the lab's site. Each opens as its own scene after the map flies there.
const areaFiles=AREAFILES,crowdFiles=CROWDFILES
const fetchFile=async url=>inflate(url.startsWith('data:')?Uint8Array.from(atob(url.slice(url.indexOf(',')+1)),c=>c.charCodeAt(0)).buffer:await fetch(url).then(r=>{if(!r.ok)throw Error(r.status);return r.arrayBuffer()}))
let place=null,placeAt=-1,placeAsk=0
// The small files hold AVIF pictures. A browser that cannot read those gets the originals instead.
let originals=false
const link=navigator.connection,thrifty=link?.saveData||/2g/.test(link?.effectiveType),ahead=new Map
const source=url=>originals?url.replace('src/small/','src/').replace(/\?.*/,''):url
// Fetch something the visitor is likely to open next, while the line is quiet.
function early(url){
 if(!url||thrifty||url.startsWith('data:')||ahead.has(url))return
 const bytes=fetchFile(source(url));bytes.catch(()=>ahead.delete(url));ahead.set(url,bytes)
 if(ahead.size>6)ahead.delete(ahead.keys().next().value)
}
async function load(url,make){
 try{const bytes=ahead.get(url)||fetchFile(source(url));ahead.delete(url);return await make(await bytes)}
 catch(e){if(originals||!/InvalidState|Encoding/.test(e.name)||!url.includes('src/small/'))throw e;originals=true;return make(await fetchFile(source(url)))}
}
if(crowdFiles.map)load(crowdFiles.map,bytes=>team.arrive(bytes)).then(()=>{
 dirty=true
 // Prepare the portrait paint now, so the first portrait opens without a hitch.
 const warm=()=>{const f=team.likeness(0);if(!f)return;f.mesh.visible=true;team.studio.add(f.mesh);(gfx.compileAsync?.(team.studio,team.camera)||Promise.resolve()).catch(()=>{}).then(()=>{f.mesh.visible=false})}
 window.requestIdleCallback?requestIdleCallback(warm,{timeout:4000}):setTimeout(warm,1500)
},e=>{console.warn('The team on the map could not load, so simple figures stand in.',e);dirty=true})
const veil=(on,then)=>{const v=$('veil');v.classList.toggle('on',on);if(then)setTimeout(then,matchMedia('(prefers-reduced-motion: reduce)').matches?0:240)}
function leavePlace(){placeAsk++;if(place){place.dispose();place=null;gfx.renderLists.dispose()}placeAt=-1;veil(false);dirty=true;shadowTime=-1e9;document.body.classList.remove('inPlace');$('toMap').hidden=$('about').hidden=true}
async function openPlace(i){
 const url=areaFiles[i],ask=++placeAsk;if(!url)return
 const since=performance.now()
 try{
  const next=await load(url,bytes=>{early(crowdFiles[i]);return makeArea(bytes,i===4?1.4:.45)}) // the place first, then its people
  if(crowdFiles[i])load(crowdFiles[i],bytes=>next.join(bytes)).then(()=>{
   if(place!==next)return
   dirty=true;next.crowd?.greet(time);early(figures[team.groups[i][0].id])
  },e=>{console.warn('The team of this place could not load.',e)})
  await new Promise(done=>setTimeout(done,max(0,850-(performance.now()-since)))) // the map finishes flying in first
  if(ask!==placeAsk){next.dispose();return}
  veil(true,async()=>{
   if(ask!==placeAsk){next.dispose();return}
   if(gfx.compileAsync)await gfx.compileAsync(next.world,next.camera).catch(()=>{})
   if(ask!==placeAsk){next.dispose();return}
   next.surround(gfx,thrifty?512:1024)
   place?.dispose();place=next;placeAt=i;dirty=true;place.crowd?.greet(time);if(place.crowd)early(figures[team.groups[i][0].id]);document.body.classList.add('inPlace');$('toMap').hidden=false;requestAnimationFrame(()=>requestAnimationFrame(()=>veil(false)))
  })
 }catch(e){console.warn('The detailed view could not load, so the map stays.',e)}
}
// The part of the screen under the information card, so the place sits in what is left.
const cardRoom=()=>info.hidden?[0,0]:W>760?[info.offsetLeft+info.offsetWidth,0]:[0,H-info.offsetTop]
function reset(){
 if(place||placeAsk)leavePlace()
 following=-1;followUI();
 dirty=true;
 sel=-1;showMenu(false);markers();info.hidden=true
 az=tau*Math.round(yaw/tau)+(portrait?PI/2:0);el=portrait?1.015:.72;magnify=1;focus.set(portrait?-.9:0,portrait?1.08:1.94,portrait?1.95:0)
}
function visit(i){
 if(i===placeAt)return
 if(i!==sel){if(place)leavePlace();openPlace(i)}
 team.greet(i,time)
 following=-1;followUI();dirty=true;sel=i;showMenu(false);markers()
 const [label,x,y,z,desc,link,url]=locations[i]
 $('people').querySelector('em').textContent=team.groups[i].length
 info.hidden=false;info.querySelector('b').textContent='0'+(i+1)+'  /  06'
 $('about').innerHTML=icon('M12 11v6M12 7.2v.1M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0')+'<span>'+label+'</span>';$('about').hidden=true
 info.querySelector('h1').textContent=label;info.querySelector('p').textContent=desc
 const a=info.querySelector('a');a.innerHTML=link+icon('M6 18 18 6M7 6h11v11');a.href='https://shaleklab.com/'+url
 az=tau*Math.round(yaw/tau)+[-.42,.36,-.39,.36,-.26,.37][i];el=[.78,.77,.72,.7,.74,.76][i]
 magnify=span/(W>760?max([9,9,8,13.6,12,12][i],[5.9,5.8,5.1,8,7,7][i]*W/H):Math.max([8,7.2,7.5,11.5,11.5,11.5][i],(i===3?10.5:8)*W/H));focus.set(...[[-.63,.86,2.89],[-2.44,.83,-1.7],[4.93,.77,4.48],[11.65,1.94,-3.3],[-11.38,1.16,-2.09],[-9.38,.97,9.62]][i])
 $('close').focus({preventScroll:true})
}
let study=-1,savedNight=false;let dirty=true,portrait=false
function resize(){if(study>=0){framePair();return}
 const prior=portrait;portrait=innerWidth/innerHeight<.79
 W=innerWidth;H=innerHeight;span=portrait?max(25.8,51*W/H):max(43,25.35*W/H)
 if(prior!==portrait&&sel===-1&&following===-1){reset();yaw=az;pitch=el;aim.copy(focus)}
 gfx.setPixelRatio(density());gfx.setSize(W,H)
 if(sel>=0&&!place&&!document.body.classList.contains('inStudio'))visit(sel);if(following>=0)fly(following)
}
onresize=resize;resize()
$('logo').onclick=reset
$('toMap').innerHTML=icon('M15 5l-7 7 7 7')+'<span>Back to map</span>';$('toMap').onclick=reset
// Inside a place the cross only tucks the card away, so the whole scene is clear. A button brings it back.
function tuck(away){
 info.hidden=away;$('about').hidden=!away;dirty=true
 if(away)$('about').focus({preventScroll:true});else $('close').focus({preventScroll:true})
}
btn('about','About this place','',()=>tuck(false))
btn('close','Close','M6 6l12 12M6 18 18 6',()=>place?tuck(true):reset())
btn('reset','Reset view','M3 10a9 9 0 1 1 2 8M3 4v6h6',()=>{if(place){place.home();dirty=true}else reset()})
function changeZoom(f){if(place){place.goal.zoom=max(.8,min(6,place.goal.zoom*f));dirty=true;return}magnify=max(.72,min(max(7,span/2.15),magnify*f))}
btn('plus','Zoom in','M5 12h14M12 5v14',()=>changeZoom(1.28))
btn('minus','Zoom out','M5 12h14',()=>changeZoom(.78))
function full(){btn('full',document.fullscreenElement?'Exit fullscreen':'Fullscreen',document.fullscreenElement?'M9 3v6H3m12-6v6h6M3 15h6v6m6 0v-6h6':'M9 4H4v5m11-5h5v5M4 15v5h5m6 0h5v-5',()=>document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen())}
full();document.onfullscreenchange=full;$('full').hidden=!document.fullscreenEnabled
function day(){btn('light',night?'Switch to daylight':'Switch to night',night?'M21 14A9 9 0 0 1 10 3a9.2 9.2 0 1 0 11 11':'M17 12a5 5 0 1 1-10 0 5 5 0 0 1 10 0M12 1v2m0 18v2M1 12h2m18 0h2M4 4l1.6 1.6M18.4 18.4 20 20M4 20l1.6-1.6M18.4 5.6 20 4',()=>{night=!night;day()})}day()
function play(){btn('play',paused?'Resume animation':'Pause animation',paused?'M6 4v16l13-8Z':'M8 5h2v14H8zM15 5h2v14h-2z',()=>{paused=!paused;play()});$("studyPlay").innerHTML=$("play").innerHTML;$("studyPlay").ariaLabel=$("studyPlay").title=$("play").title}play()
let audio
function sound(){
 const on=audio?.state==='running'
 btn('sound',on?'Mute ocean sounds':'Play ocean sounds','M3 9h4l5-4v14l-5-4H3z'+(on?'M16 9q3 3 0 6m3-9q6 6 0 12':'M16 10l5 5m0-5-5 5'),async()=>{
 if(!audio){
  audio=new AudioContext()
  const buf=audio.createBuffer(1,audio.sampleRate*8,audio.sampleRate),d=buf.getChannelData(0)
  for(let j=0;j<d.length;j++)d[j]=Math.random()*2-1
  for(let [f,q,v] of [[370,.142,.135],[1290,.214,.042]]){
   const src=audio.createBufferSource(),low=audio.createBiquadFilter(),lfo=audio.createOscillator(),volume=audio.createGain(),wave=audio.createGain()
   src.buffer=buf;src.loop=true;low.frequency.value=f;lfo.frequency.value=q;volume.gain.value=v;wave.gain.value=v*.61
   lfo.connect(wave).connect(volume.gain);src.connect(low).connect(volume).connect(audio.destination);src.start();lfo.start()
  }
 }
 if(on)await audio.suspend();else await audio.resume();sound()
 })
}sound()
// The portrait camera uses the same joints and animation clock as the island.
// A comparison tour has one stop per drawing, including both snowboards
// and the runner. Repeated map placements share a single reference.
const drawings=JSON.parse($('teamSources').textContent)
const subjects=drawings.map((url,i)=>url&&team.all.find(a=>a.id===i)).filter(Boolean)
const roster=actor=>paired?subjects:team.groups[actor.zone]
let paired=false
let selectedPerson=null,spin=0,tilt=.087,pressAt=null,portraitZoom=0,portraitTarget=0
function setPortraitZoom(value){
 portraitTarget=max(0,min(1,value))
 const close=portraitTarget>=.5
 const button=$('faceZoom')
 button.title=button.ariaLabel=close?'Show full figure':'Show close-up'
 button.innerHTML=icon('M21 21l-5.5-5.5M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0M6.5 10h7'+(close?'':'M10 6.5v7'))
 button.setAttribute('aria-pressed',String(close))
 if(paused)portraitZoom=portraitTarget
 dirty=true
}
$('faceZoom').onclick=()=>setPortraitZoom(portraitTarget<.5?1:0)
// Figures made from the drawings, fetched the first time each person is opened.
const figures=FIGURES
const awaitFigure=()=>$('profiles').classList.toggle('waiting',!!selectedPerson?.loading&&!selectedPerson.figure)
// Full portraits are large in memory, so only the last few stay ready to show.
const recent=[]
function letGo(actor){actor.figure?.mesh.removeFromParent();actor.figure?.dispose();actor.figure=null}
async function fetchFigure(actor){
 const url=figures[actor.id];if(!url||actor.asked)return
 actor.asked=true;actor.loading=Infinity
 // The light model of the same person stands in, already moving, until the portrait arrives.
 letGo(actor);actor.figure=place?.crowd?.likeness(actor.id,team.figurePaint,team.viewOf(actor.id))||team.likeness(actor.id)||null
 try{
  const full=await load(url,bytes=>figure(bytes,team.figurePaint));gfx.initTexture(full.map)
  if(!actor.figure)actor.helloAt=time+.45
  letGo(actor);actor.figure=full;recent.push(actor)
  while(recent.length>6){const old=recent.findIndex(a=>a!==selectedPerson),[gone]=recent.splice(old,1);letGo(gone);gone.asked=false}
  if(actor===selectedPerson){const group=roster(actor),at=group.findIndex(a=>a.id===actor.id);for(const step of [1,-1]){const near=group[(at+step+group.length)%group.length];if(!near.asked)early(figures[near.id])}}
 }catch(e){console.warn('Portrait of '+actor.name+' could not load, so a simple figure stands in.',e);actor.asked=false}
 actor.loading=0;dirty=true;awaitFigure()
}
const level=actor=>actor.id===35?.42:.087
function portraitOf(actor){
 fetchFigure(actor)
 if(!selectedPerson){
  spin=0;portraitZoom=0;setPortraitZoom(0)
 }
 // Everyone is drawn near eye level except the snowboarder seen from above.
 if(!selectedPerson||(actor.id===35)!==(selectedPerson.id===35))tilt=level(actor)
 selectedPerson=actor;awaitFigure();actor.matched=paired;dirty=true;showMenu(false)
 actor.helloAt=time+.45
 const group=roster(actor)
 $('matchDrawing').hidden=!drawings[actor.id]
 $('matchDrawing').setAttribute('aria-pressed',String(paired))
 $('profiles').classList.toggle('paired',paired)
 $('drawingPane').hidden=$('pairLabels').hidden=!paired
 if(paired){
  $('drawing').alt='Original illustration of '+actor.name
  if(!$('drawing').src.endsWith(drawings[actor.id])){$('drawing').style.visibility='hidden';$('drawing').src=drawings[actor.id]}
 }
 $('profiles').hidden=false
 document.body.classList.add('inStudio')
 const extra=({35:'Snowboarding',36:'Snowboarding',37:'Running'})[actor.id]
 $('personName').textContent=actor.name+(extra?' · '+extra:'')
 $('personCount').textContent=String(group.findIndex(a=>a.id===actor.id)+1).padStart(2,'0')+' / '+group.length
 $('goBack').ariaLabel=$('goBack').querySelector('span').textContent=sel<0?'Back to map':locations[sel][0]
 $('posePlay').innerHTML=$('play').innerHTML
 $('posePlay').ariaLabel=$('play').ariaLabel
 if(!$('profiles').contains(document.activeElement))$('goBack').focus({preventScroll:true})
}
$('matchDrawing').onclick=()=>{
 paired=!paired
 spin=0;tilt=level(selectedPerson)
 portraitOf(selectedPerson)
}
// Horizontal position of the face within each original. A fixed anchor keeps
// printed artwork still as the 3D figure breathes, turns and shifts its weight.
const faceX=[.49,.46,.41,.38,.63,.46,.605,.51,.50,.46,.46,.42,.574,.54,.608,.46,.53,.573,.635,.42,.51,.662,.59,.58,.48,.726,.47,.54,.49,.483,.51,.44,.51,.575,.57,.522,.357,.519]
function frameDrawing(actor,zoom){
 const img=$('drawing'),i=actor.id
 if(!img.naturalWidth)return
 const pixels=actor.height*H/(2*team.camera.top)
 const ratio=img.naturalWidth/img.naturalHeight
 const head=i===35?1.17:i===36?1.59:1.66
 const crown=i===22?.251:i===35?.194:.185
 const height=(head+crown)*pixels
 const fit=Math.min(1,W*.466/(height*ratio))
 const h=height*(fit+(1-fit)*zoom)
 const start=H*.5-(head+crown-(i===35?.698:.805))*pixels+(height-h)*.5
 const close=H*.5-(.158+crown)*pixels
 img.style.height=h.toFixed(2)+'px'
 img.style.left=(W*.25+(.5-faceX[i])*h*ratio*zoom).toFixed(2)+'px'
 img.style.top=(start+(close-start)*zoom).toFixed(2)+'px'
}
$('drawing').onload=()=>{$('drawing').style.visibility='';dirty=true}
function closePortrait(){
 paired=false
 selectedPerson=null;dirty=true;shadowTime=-1e9
 $('profiles').hidden=true
 document.body.classList.remove('inStudio')
 if(sel>=0)$('people').focus({preventScroll:true})
}
function browse(step){
 const group=roster(selectedPerson)
 const index=group.findIndex(a=>a.id===selectedPerson.id)
 portraitOf(group[(index+step+group.length)%group.length])
}
$('people').onclick=()=>portraitOf(team.groups[sel][0])
$('goBack').onclick=closePortrait
$('prevPerson').onclick=()=>browse(-1)
$('nextPerson').onclick=()=>browse(1)
$('posePlay').onclick=()=>{
 $('play').click();dirty=true
 $('posePlay').innerHTML=$('play').innerHTML
 $('posePlay').ariaLabel=$('play').ariaLabel
}
function hitTest(x,y){
 if(place&&!selectedPerson&&place.crowd&&sel>=0){const a=place.crowd.at(x/W*2-1,1-y/H*2,place.camera,H/W);return a&&team.groups[sel].find(b=>b.id===a.id)}
 if(place||study>=0||selectedPerson||following>=0||zoom<1.36)return
 let best=1,hit
 for(const actor of team.all){
  const pos=actor.root.position.clone().add(V(0,actor.height*1.08,0)).project(cam)
  const dx=(pos.x+1)*W/2-x,dy=(1-pos.y)*H/2-y
  const h=W/span*zoom*actor.height
  const d=hypot(dx/max(9,h*.531),dy/max(10,h*1.02))
  if(d<best){best=d;hit=actor}
 }
 return hit
}
canvas.addEventListener('pointerup',e=>{
 if(pressAt&&hypot(e.clientX-pressAt.x,e.clientY-pressAt.y)<6){
  const actor=hitTest(e.clientX,e.clientY)
  if(actor)portraitOf(actor)
 }
 pressAt=null
})
if(location.hash==='#portraits'){paired=true;portraitOf(subjects[0])}
if(location.hash==='#team'){visit(0);portraitOf(team.groups[0][0])}
// A portrait can be linked by name, such as #alex, or by drawing number, such as #portrait-35.
const linked=team.all.find(a=>location.hash==='#portrait-'+a.id)||team.all.find(a=>location.hash.length>1&&location.hash==='#'+a.name.split(' ')[0].toLowerCase())
if(linked){visit(0);portraitOf(linked)}
let touches=new Map,dist=0
const gap=()=>{const [a,b]=touches.values();return hypot(a.clientX-b.clientX,a.clientY-b.clientY)}
function slidePlace(x,y){
 const g=place.goal,s=(place.camera.right-place.camera.left)/W,c=cos(g.yaw),n=sin(g.yaw),d=y*s/sin(g.pitch)
 g.x=max(-place.size[0]/2,min(place.size[0]/2,g.x-c*x*s-n*d));g.z=max(-place.size[1]/2,min(place.size[1]/2,g.z+n*x*s-c*d))
}
canvas.onpointerdown=e=>{pressAt=!touches.size&&e.button===0?{x:e.clientX,y:e.clientY}:null;canvas.setPointerCapture(e.pointerId);touches.set(e.pointerId,e);if(touches.size===2)dist=gap()}
canvas.onpointermove=e=>{
 const a=touches.get(e.pointerId)
 if(!a){const over=hitTest(e.clientX,e.clientY);canvas.style.cursor=over?'pointer':'grab';if(over&&!over.asked)early(figures[over.id]);return}
 if(pressAt&&hypot(pressAt.x-e.clientX,pressAt.y-e.clientY)>6)pressAt=null
 if(selectedPerson){
  if(touches.size===2){
   touches.set(e.pointerId,e)
   const next=gap()
   if(next&&dist)setPortraitZoom(portraitTarget+Math.log(next/dist)*1.9)
   dist=next;return
  }
  spin-=(e.clientX-a.clientX)*.012;tilt=max(.02,min(.79,tilt+.005*(e.clientY-a.clientY)))
  touches.set(e.pointerId,e);dirty=true;return
 }
 touches.set(e.pointerId,e)
 if(touches.size===2){let d=gap();if(d&&dist)changeZoom(d/dist);dist=d;if(place)slidePlace((e.clientX-a.clientX)/2,(e.clientY-a.clientY)/2);return}
 const x=e.clientX-a.clientX,y=e.clientY-a.clientY
 if(place){
  const g=place.goal;dirty=true
  if(e.shiftKey||e.buttons===2)slidePlace(x,y)
  else{g.yaw=max(-1.15,min(1.15,g.yaw-x*.006));g.pitch=max(.3,min(1.3,g.pitch+y*.005))}
  return
 }
 if(e.shiftKey||e.buttons===2){
 let s=span/W/zoom;focus.x-=s*(cos(az)*x+sin(az)*y/sin(el));focus.z+=s*(sin(az)*x-cos(az)*y/sin(el));focus.clamp(V(-17,-1,-12),V(17,4,12))
 }else{az-=x*.007;el=max(.29,min(1.37,el+y*.005))}
}
canvas.oncontextmenu=e=>e.preventDefault()
canvas.onpointerup=canvas.onpointercancel=canvas.onlostpointercapture=e=>touches.delete(e.pointerId)
canvas.onwheel=e=>{e.preventDefault();if(selectedPerson){setPortraitZoom(portraitTarget-e.deltaY*.003);return}changeZoom(exp(-max(-180,min(180,e.deltaY))*.0015))}
onkeydown=e=>{
 if(e.ctrlKey||e.metaKey||e.altKey)return
 if(selectedPerson){
  if(e.key==='Escape')closePortrait()
  if(e.key.toLowerCase()==='c'&&!$('matchDrawing').hidden)$('matchDrawing').click()
  if(e.key==='+'||e.key==='=')setPortraitZoom(1)
  if(e.key==='-')setPortraitZoom(0)
  if(e.key==='ArrowRight')browse(1)
  if(e.key==='ArrowLeft')browse(-1)
  if(e.key===' '){e.preventDefault();$('posePlay').click()}
  return
 }
 if(e.key.toLowerCase()==='f'&&!e.ctrlKey&&!e.metaKey)showSpeed()
 if(study<0&&e.key.toLowerCase()==='t')portraitOf(team.groups[sel<0?0:sel][0])
 if(study>=0){
   if(e.key==='Escape'||e.key.toLowerCase()==='c')leaveStudy()
   else if(e.key==='ArrowRight')selectStudy(study+1)
   else if(e.key==='ArrowLeft')selectStudy(study-1)
   else if(/^[1-5]$/.test(e.key))selectStudy(+e.key-1)
   else if(e.key===' '){e.preventDefault();$('play').click()}
   return
 }
 if(place&&/^[cdt]$/i.test(e.key))return
 if(e.key.toLowerCase()==='c'){ $('compare').click();return }
 if(e.key.toLowerCase()==='d')fly(following===1?-1:following+1)
 if(e.key==='Escape')menu.hidden?reset():showMenu(false)
 if(place&&e.key.startsWith('Arrow')){
  const g=place.goal,[a,b]={ArrowRight:[-.2,0],ArrowLeft:[.2,0],ArrowUp:[0,.1],ArrowDown:[0,-.1]}[e.key]
  g.yaw=max(-1.15,min(1.15,g.yaw+a));g.pitch=max(.3,min(1.3,g.pitch+b));dirty=true;return
 }
 if(e.key==='ArrowRight')az-=.24
 if(e.key==='ArrowLeft')az+=.24
 if(e.key==='ArrowUp')el=min(1.37,el+.11)
 if(e.key==='ArrowDown')el=max(.29,el-.11)
 if(/^[1-6]$/.test(e.key))visit(+e.key-1)
 if(e.key==='+'||e.key==='=')changeZoom(1.2)
 if(e.key==='-')changeZoom(1/1.2)
}
// The reference remains a separate DOM image. Both panels use the same pixels per metre.
const studies=[['Overview',953,652,1860,1050],['Homeostasis',982,691,748,578],['Cancer',375,466,707,520],['Inflammation',1504,430,630,561],['Infection',460,952,669,407]]

const labels3d=document.createElementNS('http://www.w3.org/2000/svg','svg')
labels3d.id='studyLabels';labels3d.setAttribute('aria-hidden','true')
labels3d.setAttribute('viewBox','0 0 1920 1176')
labels3d.innerHTML='<defs><path id="tCa" d="M60 636 Q125 462 222 411"/><path id="tHo" d="M846 449 Q925 396 1078 406"/><path id="tIn" d="M118 888 Q252 719 481 768"/><path id="tAu" d="M1320 660 Q1451 740 1612 693 Q1775 634 1816 471"/></defs>'+['Ca','Ho','In','Au'].map((a,i)=>'<text font-size="'+[51,47,47,43][i]+'"><textPath href="#t'+a+'" startOffset="50%">'+['Cancers','Homeostasis','Infectious Diseases','Autoimmune &amp; Inflammatory Diseases'][i]+'</textPath></text>').join('')
$('study').insertBefore(labels3d,$('captions'))
const choices=$('choices')
studies.forEach(([label],i)=>{
 const b=document.createElement('button')
 b.textContent=label;b.onclick=()=>selectStudy(i);choices.appendChild(b)
})
function selectStudy(i){
 if(study<0){
  savedNight=night;night=false;light=0;showMenu(false)
  $('study').hidden=false;document.body.classList.add('pair')
  touches.clear()
 }
 if(!$('mapDrawing').src)$('mapDrawing').src=$('mapDrawing').dataset.src
 study=(i+studies.length)%studies.length
 Array.from(choices.children).forEach((b,j)=>b.setAttribute('aria-pressed',j===study))
 framePair()
 choices.children[study].focus({preventScroll:true})
}
function leaveStudy(){
 study=-1;night=savedNight;light=+night
 document.body.classList.remove('pair');$('study').hidden=true
 canvas.style.inset='';canvas.style.left='';canvas.style.top=''
 resize();reset();pitch=el;yaw=az;zoom=magnify;aim.copy(focus)
 $('compare').focus({preventScroll:true})
}
function framePair(){
 const stack=matchMedia('(max-width:800px),(max-aspect-ratio:1/1)').matches&&!matchMedia('(max-height:460px) and (min-aspect-ratio:1/1)').matches
 const cap=stack?30:$('captions').offsetHeight,room=innerHeight-$('studyBar').offsetHeight
 W=stack?innerWidth:Math.ceil(innerWidth*.5);H=max(1,Math.floor(stack?room*.5-cap:room-cap))
 $('captions').lastElementChild.style.top=stack?(H+cap)+'px':''
 Object.assign($('sourceFrame').style,{top:cap+'px',width:W+'px',height:H+'px'})
 Object.assign(canvas.style,{inset:'auto',left:stack?'0px':W+'px',top:(stack?H+cap*2:cap)+'px'})
 const [label,cx,cy,w,h]=studies[study],scale=min(W/w,H/h)
 Object.assign(labels3d.style,{display:study===0?'block':'none',left:((stack?0:W)+W/2-cx*scale)+'px',top:((stack?H+cap*2:cap)+H/2-cy*scale)+'px',width:1920*scale+'px',height:1176*scale+'px',clipPath:'inset(0 0 0 '+max(0,cx*scale-W/2)+'px)'})
 Object.assign($('mapDrawing').style,{width:1920*scale+'px',left:(W/2-cx*scale)+'px',top:(H/2-cy*scale)+'px'})
 gfx.setPixelRatio(density());gfx.setSize(W,H)
 span=W/(50*scale);yaw=az=0;pitch=el=Math.asin(.66);zoom=magnify=1
 focus.set((cx-960)/50,.24,(cy-665)/33);aim.copy(focus);dirty=true
}
$('compare').onclick=()=>selectStudy(sel<0?0:[1,1,1,3,2,4][sel])
$('leave').onclick=leaveStudy
$('studyPlay').onclick=()=>$('play').click()
if(location.hash==='#compare')selectStudy(0)


const clock=makeClock(performance.now())
let time=0,shadowTime=-1e9,contextLost=false
document.addEventListener('visibilitychange',()=>{if(!document.hidden)clock.resume(performance.now())})
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();contextLost=true})
canvas.addEventListener('webglcontextrestored',()=>{
 contextLost=false;warm=false;dirty=true;shadowTime=-1e9
 sheet.dispose();sheet.samples=0;shadows.forget();sun.shadow.mapSize.set(1024,1024)
 gfx.shadowMap.enabled=true;gfx.shadowMap.type=T.PCFSoftShadowMap
})
addEventListener("resize",()=>dirty=true)
// Press F, or add #speed to the address, to see how the map is running.
const meter={on:false,frames:0,since:0,worst:0}
function showSpeed(on=!meter.on){
 Object.assign(meter,{on,frames:0,worst:0,since:performance.now()});$('speed').hidden=!on;$('speed').textContent='Measuring…'
 gfx.info.autoReset=!on
}
function readSpeed(now,ms){
 meter.frames++;meter.worst=max(meter.worst,ms);const span=now-meter.since
 if(span>=1000){
  const {triangles,calls}=gfx.info.render
  $('speed').innerHTML='<b>'+(meter.frames*1000/span).toFixed(span/meter.frames>100?1:0)+' fps</b> · slowest frame '+Math.round(meter.worst)+' ms<br>'+(steady?'full quality (held)':['full quality','high quality','medium quality','light quality','lightest quality'][pace.level])+' · '+canvas.width+'×'+canvas.height+' · '+(triangles/1e6).toFixed(1)+'M · '+calls+' draws'
  meter.frames=meter.worst=0;meter.since=now
 }
 gfx.info.reset()
}
if(location.hash.includes('speed'))showSpeed(true)
function frame(now){
 requestAnimationFrame(frame)
 if(contextLost||clock.early(now))return
 const ms=clock.tick(now,paused),dt=clock.step;time=clock.time
 if(!steady&&!paused&&warm){const moved=pace.look(selectedPerson?'portrait':place?'place':zoom>1.75?'close':'whole');if(pace.sample(ms,ms<940||document.hasFocus())||moved)applyPace()}
 if(meter.on)readSpeed(now,ms)
 if(posing!==!!selectedPerson){posing=!posing;gfx.setPixelRatio(density());gfx.setSize(W,H);dirty=true}
 if(selectedPerson){
  if(paused&&!dirty&&abs(portraitZoom-portraitTarget)<.001)return
  dirty=false
  team.draw(time,selectedPerson)
  portraitZoom=paused?portraitTarget:portraitZoom+(portraitTarget-portraitZoom)*ease(11,dt)
  const width=team.poseCamera(selectedPerson,W,H,selectedPerson.angle+spin,tilt,portraitZoom,paired)
  if(paired)frameDrawing(selectedPerson,portraitZoom)
  gfx.shadowMap.needsUpdate=true
  $('profiles').style.setProperty('--crop',Math.min(1,portraitZoom*2.5).toFixed(3))
  renderPlate(width,team.studio,team.camera)
  return
 }
 if(place){
  if(paused&&!dirty&&place.still()&&abs(Number(night)-light)<.002)return
  dirty=false;light+=(Number(night)-light)*ease(3,dt);uniforms.dark.value=light
  gfx.shadowMap.needsUpdate=false
  renderPlate(place.step(dt,time,ease(8.2,dt),W,H,cardRoom(),light,pace.level>=3?2:1),place.world,place.camera)
  return
 }
 // Nothing is moving: slower devices use the spare time for one sharp frame, then rest.
 const still=paused&&!dirty&&study>=0||paused&&!dirty&&abs(sin((az+(following<0?0:heading)-yaw)*.5))+abs(el-pitch)+abs(magnify-zoom)+aim.distanceTo(focus)+abs(Number(night)-light)<.0002
 if(still){
  if(crisp||steady||pace.level<2||now-stillAt<350)return
  crisp=true;gfx.setPixelRatio(density());gfx.setSize(W,H)
 }else{
  stillAt=now
  if(crisp){crisp=false;gfx.setPixelRatio(density());gfx.setSize(W,H)}
 }
 dirty=false
 for(const fn of update)fn(time)
 const k=ease(8.2,dt)
 let angle=az
 if(study<0&&following>=0){
  const target=dragons[following]
  focus.copy(target.position)
  const dif=target.rotation.y-heading
  heading+=Math.atan2(sin(dif),cos(dif))*ease(4,dt)
  angle+=heading
 }
 yaw+=Math.atan2(sin(angle-yaw),cos(angle-yaw))*k;pitch+=(el-pitch)*k;zoom+=(magnify-zoom)*k;aim.lerp(focus,k)
 light+=(Number(night)-light)*ease(3,dt)
 dusk.value=light;hemi.intensity=2.06-light*1.178;sun.intensity=1.73-light*.94
 hemi.color.set(0xfff7ec).lerp(C(0x648cfe),light);sun.color.set(0xffeed3).lerp(C(0x759dff),light)
 windows.emissive.set(0xffad31).multiplyScalar(light*1.21)
 uniforms.t.value=palette.tick.value=time;uniforms.dark.value=light
 const w=span*.5/zoom,h=w*H/W
 detail(zoom<1.75||pace.level>=3)
 // People keep moving every frame up close; from far away slower devices refresh them less often.
 // Lighter modes refresh a few people each frame instead of everyone at once,
 // so the work is even and no single frame is held up.
 const small=zoom<1.75&&min(W,H)<520&&(handheld||pace.level>0),every=crisp||steady?0:small?120:zoom>1.75?[handheld?30:0,30,33,50,60][pace.level]:[120,120,120,130,140][pace.level]
 team.draw(time,null,aim,w*2,max(1,H/W/.66),{tiny:(small||pace.level>=4)&&!crisp,shadows:pace.now.shadow<1e4,share:every?ms/every:1})
 scene.updateMatrixWorld()
 for(const {mesh,parts} of crews){
  mesh.perObjectFrustumCulled=zoom>1.75 // the whole map shows them all, so skip checking each one
  for(let i=0;i<parts.length;i++){
  let seen=true;for(let p=parts[i];p&&seen;p=p.parent)seen=p.visible
  mesh.setVisibleAt(i,seen);if(seen)mesh.setMatrixAt(i,parts[i].matrixWorld)
  }
 }
 Object.assign(cam,{left:-w,right:w,top:h,bottom:-h})
 const dest=aim.clone()
 if(study<0&&sel>=0){
 if(W<=760&&H>540)dest.y-=h*.145
 else dest.addScaledVector(V(cos(yaw),0,-sin(yaw)),-w*min(.35,245/W))
 }
 cam.position.copy(dest).addScaledVector(V(sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch)),65)
 cam.lookAt(dest);cam.updateProjectionMatrix();cam.updateMatrixWorld()
 const mapCenter=V(0,0,0).project(cam), art=$('art')
 const baseView=sel===-1&&following===-1;$('logo').hidden=!baseView
 const straight=abs(sin(yaw/2))<.05&&abs(pitch-.72)<.046&&!portrait
 art.hidden=!baseView||zoom>1.18||(!straight&&!portrait)
 if(!art.hidden){
   art.style.left=portrait?'50%':(1+mapCenter.x)*W/2+'px'
   art.style.top=portrait?(H>680?'12vh':'13.6vh'):(1-mapCenter.y)*H/2+'px'
   art.style.width=portrait?min(W*1.38,H*.761)+'px':40*zoom*W/span+'px'
   $('script').style.fill=light>.53?'#a5d7eb':'#093656'
   $('script').style.display=portrait?'none':''
   $('ribbon').style.top=portrait?'0%':''
 }

 if(!$('pins').hidden)pins.forEach((p,i)=>{
 let [_,x,y,z]=locations[i],pt=V(x,y,z).project(cam)
 let left=(pt.x+1)*W/2,top=(1-pt.y)*H/2-7
 p.style.left=left+'px';p.style.top=top+'px'
 p.hidden=top<42||left<18||left>W-18||top>H-15
 p.firstElementChild.style.translate=left<110?'70px':left>W-110?'-70px':'0'
 })

 gfx.shadowMap.autoUpdate=false;gfx.shadowMap.needsUpdate=shadowTime<-1e8||now-shadowTime>(steady&&software?128:pace.now.shadow);if(gfx.shadowMap.needsUpdate)shadowTime=now;groundNear.value=!pace.level&&canvas.width/(2*w)>75;renderPlate(2*w)
}
settle();thin();if(pace.level)applyPace()
const shadows=keepStillShadows(gfx,scene,sun,()=>pace.now.shadow<1e4&&!location.hash.includes('allshadows'))
scene.traverse(o=>{ // skip shadows a pixel or two wide, and small ones cast on open water
 if(!o.isMesh||o.isInstancedMesh||!o.castShadow)return
 o.geometry.computeBoundingSphere()
 const r=o.geometry.boundingSphere.radius*o.matrixWorld.getMaxScaleOnAxis(),x=o.matrixWorld.elements[12],z=o.matrixWorld.elements[14]
 if(r<.11||r<.6&&[0,1,2,3].every(id=>insideLand(id,x,z)>1.2))o.castShadow=false
})
// Still scenery, in a fixed order, so that shade baked in Blender finds its owner.
const stills=[]
scene.traverse(o=>{if(o.isMesh&&!o.isBatchedMesh&&!movers.includes(o)&&o.parent===scene&&o.material.isMeshLambertMaterial&&!o.material.transparent&&!o.userData.far)stills.push(o)})
stills.forEach((o,i)=>{
 const code=shade[i],ink=o.isInstancedMesh?o.instanceColor:o.geometry.attributes.color
 if(!code||!ink||code.length!==ink.count){if(code)console.warn('Baked shade is out of date. Run src/shade.py.',i);return}
 for(let k=0;k<code.length;k++)ink.setX(k,min(1,ink.getX(k))+2*parseInt(code[k],16))
 ink.needsUpdate=true
})
// Ground laid in several pieces is one draw per paint from here on.
{
 const sets=new Map
 for(const o of stills){
  if(!landMats.includes(o.material)||o.isInstancedMesh||o.children.length)continue
  o.updateMatrixWorld();const key=o.material.uuid+o.castShadow+o.receiveShadow+Object.keys(o.geometry.attributes).sort()+!!o.geometry.index
  if(!sets.has(key))sets.set(key,[]);sets.get(key).push(o)
 }
 for(const list of sets.values()){
  if(list.length<2)continue
  const geo=mergeGeometries(list.map(o=>o.geometry.clone().applyMatrix4(o.matrixWorld)));if(!geo)continue
  const mesh=new T.Mesh(geo,list[0].material);mesh.castShadow=list[0].castShadow;mesh.receiveShadow=list[0].receiveShadow
  for(const o of list){o.removeFromParent();o.geometry.dispose()}
  scene.add(mesh);mesh.updateMatrixWorld()
 }
}
// three.js remembers one buffer layout per shape and paint. Groups that share a shape would replace each
// other's layout on every draw, so each gets a shell of its own round the same shared data.
function shell(g){
 const s=new T.BufferGeometry(),of=g.userData.of||g;s.userData.of=of;s.index=of.index;Object.assign(s.attributes,of.attributes);s.groups=of.groups;s.drawRange=of.drawRange
 if(!of.boundingSphere)of.computeBoundingSphere();s.boundingSphere=of.boundingSphere;return s
}
for(const l of lod){l[1]=shell(l[1]);l[2]=shell(l[2]);if(l[3])l[3]=shell(l[3])}
{
 const swaps=new Map(lod.map(l=>[l[0],l]))
 scene.traverse(o=>{if(!o.isInstancedMesh||o.userData.near)return;const l=swaps.get(o);o.geometry=l?[l[1],l[2],l[3]||l[2]].find(s=>s.userData.of===(o.geometry.userData.of||o.geometry)):shell(o.geometry)})
}
// Flat see-through paint needs one pass. Drawing back then front would also
// make three.js check the material again twice in every frame.
scene.traverse(o=>{if(o.isMesh&&o.material.transparent&&o.material.side===T.DoubleSide)o.material.forceSinglePass=true})
enlist()
// Lighter modes paint the ground and the coastline once, then reuse the pictures.
let savedGround=false,savedCoast=false
function savePaint(){
 if(savedGround&&savedCoast)return
 const was=gfx.getRenderTarget(),quad=new T.Mesh(new T.PlaneGeometry(2,2)),stage=new T.Scene();quad.frustumCulled=false;stage.add(quad)
 const print=(w,h,fragmentShader,values,type=T.UnsignedByteType)=>{
  const target=new T.WebGLRenderTarget(w,h,{type,depthBuffer:false,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
  target.texture.wrapS=target.texture.wrapT=T.ClampToEdgeWrapping
  quad.material=new T.ShaderMaterial({uniforms:values,depthTest:false,depthWrite:false,blending:T.NoBlending,fragmentShader,
   vertexShader:'varying vec2 at;void main(){at=position.xy;gl_Position=vec4(position.xy,0.,1.);}'})
  gfx.setRenderTarget(target);gfx.render(stage,view2D);quad.material.dispose();return target.texture
 }
 if(!savedGround)landMats.forEach((mat,id)=>{
  const [x,z,w,d]=isles[id],plot={value:new T.Vector4(x,z,w*1.3,d*1.3)}
  const ground={value:print(pace.level>2?1024:2048,pace.level>2?1024:2048,pigmentGL+groundTools+`varying vec2 at;uniform vec4 plot;
   void main(){vec2 xz=plot.xy+at*plot.zw;${groundPaint(id)} gl_FragColor=vec4(tone,edge.x);}`,{...palette,plot})}
  mat.userData.saved={ground,plot,freshGround:groundNear};mat.defines={...mat.defines,SAVED:'',...(pace.level?{}:{FINE:''})};mat.needsUpdate=true
 })
 savedGround=true
 // How far every point is from the shore. In full precision the foam stays crisp up close.
 const fine=!pace.level&&gl.getExtension('EXT_color_buffer_float')
 if((pace.level||fine)&&!savedCoast){savedCoast=true;uniforms.coastMap.value=print(fine?2048:1024,fine?1536:768,`varying vec2 at;uniform sampler2D outline;uniform vec4 isles[9],sea;
  void main(){vec2 p=sea.xy+at*sea.zw;${coastLoop} gl_FragColor=vec4((dist+1.)*.25,nearest==0.?1.:0.,0.,1.);}`,uniforms,fine?T.HalfFloatType:T.UnsignedByteType)
 ocean.material.defines={SAVED:''};ocean.material.needsUpdate=true}
 gfx.setRenderTarget(was)
}
// Prepare the paint programs in the background while the preview picture shows.
{
 const begin=()=>{if(begin.done)return;begin.done=true;clock.resume(performance.now());requestAnimationFrame(frame)}
 detail(true)
 const ready=Promise.all(loading).then(()=>{
  savePaint()
  gfx.setRenderTarget(sheet);const done=gfx.compileAsync(scene,cam);gfx.setRenderTarget(null);return done
 })
 ready.then(begin,begin);setTimeout(begin,6000)
}
// Keep downloaded files for the next visit. Only on the published site, or with #keep when testing.
if('serviceWorker' in navigator&&(/\.github\.io$/.test(location.hostname)||location.hash==='#keep')&&!/\/(performance|history)\.html$/.test(location.pathname))
 addEventListener('load',()=>setTimeout(()=>navigator.serviceWorker.register('sw.js').catch(()=>{}),3000))
