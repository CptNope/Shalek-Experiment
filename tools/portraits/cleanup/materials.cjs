// Texture boundaries in the bind pose, measured in thousandths of a figure.
// Jacket, trousers, skin, hair, shoe, back hem, cuff height, shorts hem, shoe top.
// A zero cuff means the sleeve reaches the wrist.
const outfits=[
 '42596a 404554 f7c3af 907258 27282d -20 92 0 -429',
 '607795 414b5c 955e53 241f20 e3e6ea -65 0 0 -439',
 '404040 596577 f0c4b1 392a24 383739 -8 177 -166 -433',
 '797979 2a292a f89f77 1e191b 211f21 -42 90 0 -433',
 '76333c dba574 ffd9c0 362322 543c29 -3 101 0 -417',
 '416c91 535e6d ffc3a2 201d21 d7dde2 9 186 -141 -433',
 '668074 403c40 ffe0d7 74594c e3e6e7 -24 0 0 -436',
 '5a694f 29282a d89c81 212123 e5e4e0 -38 0 0 -434',
 '3f7757 82accc f5c6a6 995b38 e4e2d7 15 0 0 -428',
 '65775c 303032 f4ceb9 442f2a 282326 -25 0 0 -443',
 '929192 45636c d99c80 171619 363639 -8 187 0 -435',
 'dbdce0 555969 ffd3b5 2d221e 545558 7 178 -164 -434',
 'aaa4a1 303242 ffd9bc 5a3624 9d9fa0 0 183 0 -425',
 '30447a 212123 e2a685 502e24 edeeee -8 172 0 -436',
 'cfb89d 232223 f5c5ae 987958 d2c5b9 -16 0 0 -444',
 'bad2da e0c4a2 fddbd1 63493b 6b7473 -24 104 -170 -420',
 'faf7f3 a3c0d0 f9c3a8 2b2528 e7e8e6 -10 0 0 -436',
 '233951 2b2b2e f2c5ac 372629 393638 -21 0 0 -421',
 '25262b 566b8b 8c5131 241d1d e0e7ed 55 182 0 -445',
 '808378 2e2b2a f7c1a6 41231a 2a2527 64 186 0 -432',
 '201e22 bf1329 f0b086 4d281d af1b32 37 246 -76 -423',
 '59b6df 526885 ffcaac 543428 272729 41 214 -85 -434',
 '5095d5 212023 fbd6bf 16151a 422c23 -70 0 0 -458',
 'e5edf0 252425 ffd3bb 19161a eae9e7 64 0 0 -451',
 '303347 b8c4c9 fde1cf 382a22 3b414e -11 173 0 -428',
 '5b4028 4a7088 9e603e 251710 e6e0d7 20 0 0 -408',
 '303548 505765 ffbe92 242323 343851 -7 170 -145 -427',
 'b4b1b2 343433 ffe0ca 1c1a1a 353535 61 202 0 -454',
 '7dafe3 21262b ffd3ae 201c1b 2b292b 24 0 0 -453',
 'f5e8d9 445f72 eba879 191619 211f20 47 193 -62 -395',
 '515a70 7092a7 ffc7a6 1d1b1c 535c6a -28 0 0 -420',
 'eff2f4 80a4c4 ffceaa 241c19 e9e9e7 13 178 0 -440',
 '282525 465264 ffb89b 2a1b18 322926 54 0 0 -399',
 '577074 69859a ffb9a6 c69150 252324 -25 0 0 -435',
 '203747 608bb3 ffbfa8 281718 445462 -28 177 0 -435',
 '203855 2d2c30 f7c6af 352628 27252a -91 0 0 -403',
 'c56686 897477 ffc7ac 19161a 262429 20 0 0 -395',
 'eff2f4 80a4c4 ffceaa 241c19 e9e9e7 19 183 -128 -424'
]
const {min,max,sin,hypot,abs}=Math
const limit=t=>t<0?0:t>1?1:t
function ramp(a,b,x){const v=limit((x-a)/(b-a));return v*v*(3-2*v)}
function rgb(hex){const c=parseInt(hex,16);return [c>>16,(c>>8)&255,c&255]}
const diff=(a,b)=>max(abs(a[0]-b[0]),abs(a[1]-b[1]),abs(a[2]-b[2]))
const mix=(a,b,t)=>t<=0?a:t>=1?b:[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t,a[2]+(b[2]-a[2])*t]
function cloth(c,target,amount=1,keep=10){
 const t=amount*ramp(keep,keep+27,diff(c,target))
 return mix(c,target,t)
}
const white=[242,243,244],dark=[36,33,36]
const long=[8,9,14,16,19,20,21,23,25,27,28,29,32,33,34,36]
const shirtFront=[0,1,3,5,6,7,9,14,15,22,25,30,32,34]
const hasPet=[8,21,22,23,25,33]
function boundaries(model){
 const {id,head}=model
 const [top,pants,skin,hair,shoe,hem,cuff,short,boot]=outfits[id].split(' ').map((s,j)=>j<5?rgb(s):+s)
 const J=head.bones.map(b=>b.slice(2,8).map(v=>v*1000))
 const [hx,hy,hz]=J[4],hip=J[1]
 const tilt=(J[5][2]-J[11][2])/(J[5][0]-J[11][0])
 const longHair=long.includes(id),open=shirtFront.includes(id),pets=hasPet.includes(id)
 const sole=[0,1,2,5,6,7,8,10,12,13,14,18,20,23,24,26,30,31,33,34,37].includes(id)
 const sock=[2,20,26,37].includes(id)
 const under=id===0||id===22?dark:[248,248,248]
 function near(x,y,z,i){
  let [a,b,c,d,e,f]=J[i];d-=a;e-=b;f-=c
  const t=limit(((x-a)*d+(y-b)*e+(z-c)*f)/(d*d+e*e+f*f))
  return (x-a-t*d)**2+(y-b-t*e)**2+(z-c-t*f)**2
 }
 // Principal bone weights are used here in addition to spatial distance.
 // A hand and the adjacent hip can share triangles in a generated mesh.
 return function paint(x,y,z,c,nx,ny,nz,front,arm,leg,still){
  const v=ramp(hem,hy,y),cx=hip[0]+v*(hx-hip[0]),cz=hip[2]+v*(hz-hip[2])
  const u=x-cx,d=z-cz-u*tilt,side=abs(u),back=ramp(28,-24,d),hidden=1-front
  const r=c[0],g=c[1],b=c[2],warm=r-g>17&&r-b>26,blue=b-r>12
  const skinish=warm&&diff(c,skin)<60
  const ink=r+g+b<230
  const isHair=longHair&&diff(c,hair)<33&&y>70
  if(id===1&&y>236&&y<297&&side<97){
   if(y>263+.013*u*u&&side<42&&d>-17)return mix(skin,skinish?c:skin,ramp(263,297,y))
   if(d>0&&side>22&&side<62){
    const lapel=y-242-.92*abs(side-36)
    if(lapel>0&&lapel<3)return [76,98,125]
    if(lapel>=3&&y<286)return [98,122,153]
   }
   if(d>7&&y<264+.008*u*u&&abs(u+5)<27)return under
   return cloth(c,top,1,6)
  }
  if(id===19&&x<-108&&y<161&&y>-85){
   const extent=26-10*ramp(-34,-78,y)
   const e=max(abs(z+((y+40)*.23))-extent,x+146,-77-y)
   return mix(y<65?pants:top,skin,ramp(2,-1,e))
  }
  if(id===34&&x<-65&&z<-46&&y>290&&y<427)return [30,58,40]
  if(id===13&&x>32&&x<87&&y>12&&y<157&&z<78)return top
  if(id===13&&x>90&&x<172&&y>19&&y<169&&z>-16)return cloth(c,skin,1,11)
  if(id===13&&x<-82&&y<0&&z<-13)return pants
  if(id===4&&y>116&&y<221&&x<-119&&z<68&&z>-57){
   const cuff=z-(.84*(y-163)-32)
   return mix(top,skin,ramp(-1,2,cuff))
  }
  if(id===4&&x>94&&y>26&&y<122&&arm>.5)return mix(top,skin,ramp(105,101,y+.25*(x-139)))
  if(id===13&&u<-69&&y<13&&y>-85&&x>-105&&z<23)return pants
  // Treat the back of the skull separately from the cheeks and the neck.
  if(y>hy+6&&abs(x-hx)<(id===35?165:103)&&abs(z-hz)<(id===35?195:123)){
   if(id===35||id===36||id===29||id===17&&x<hx-68)return c
   const fx=x-hx,fz=z-hz,fore=fz-.14*fx
   const crown=ramp(408,467,y)
   const backHair=ramp(10,-19,fore)*ramp(longHair?hy:hy+42,longHair?hy+20:hy+62,y)
   const cap=max(backHair,crown*ramp(42,8,fore))
   if(cap>.01)return cloth(c,hair,hidden*cap,12)
   if(fx<-12&&fore>3&&y>hy+20&&y<429&&!longHair&&id!==11){
    const beard=[1,2,4,7,12,24].includes(id)&&y<352
    if(!beard&&r<skin[0]*.69&&y<375)return mix(c,skin,hidden*ramp(10,31,fore)*.94)
    if(!beard&&fore>32&&y>300)return mix(c,skin,hidden*.78)
   }
   return c
  }
  if(id===35)return y<-121&&y>-393&&blue&&d<-35?cloth(c,pants,.90*hidden):c
  if(id===36)return y>75&&y<235&&r>g+25&&b>g+7?cloth(c,top,.8*hidden):c
  // Companion animals and carried objects use independent palettes.
  if(pets&&(still>.46||y<(id===21?92:id===8?47:0)))return c
  if(id===37&&y<0&&d<0&&y>-134&&!skinish)return cloth(c,pants,hidden)
  if(id===29||id===37&&y<0||id===34&&x<-55&&y>200&&z>0)return c
  if((id===19||id===23||id===27)&&y<hem+3&&d<15&&side<110&&!skinish)return cloth(c,pants,hidden)
  if(y<hem-15&&arm<.7&&!skinish&&!short&&!pets&&y>-125)return cloth(c,pants,hidden)
  if(id===6&&z>9&&u<70&&y>35||id===17&&y>173&&x<hx-40||id===34&&y>105&&u<-103&&z>7||id===4&&x<-83&&y>183||id===22&&u<-70&&y>0||id===25&&u<0&&z>cz+35&&y>66||id===28&&r>92&&r>g*1.55&&y>-95&&u>65)return c
  if(id===30&&d<42&&y>0&&y<239&&!skinish&&r>120)return top
  if(id===15&&y>-22&&y<225&&d<20&&side<109&&!skinish)return cloth(c,top,1,4)
  if(id===4&&x<-70&&y>24&&y<180&&(d<28||y<135))return cloth(c,top,1,8)
  if([2,5,10,13,19,24,26,27].includes(id)&&y<cuff+6&&y>(id===19?-59:-61)){
   const j=u>0?5:11
   const upper=near(x,y,z,j),lower=near(x,y,z,j+1),hand=near(x,y,z,j+2)
   const radius=(id===19?24:30)+4*ramp(90,148,y)
   const gap=min(Math.sqrt(upper)-radius,Math.sqrt(lower)-radius+2,Math.sqrt(hand)-21)
   if(skinish&&arm>.33&&gap<15)return c
   if(y<cuff&&(id!==13||d<18||side>94)&&(arm>.72&&gap<4||gap<-2&&arm>.47)&&side>60)return cloth(c,skin,1,13)
   if(skinish&&gap>10&&d<35)return y<hem?pants:top
   if(arm>.45&&gap>=7&&y<hem&&d<33)return cloth(c,pants,hidden)
  }
  if(isHair||longHair&&y>hy-54&&ink&&d<0)return c
  if(id===8&&y>134&&abs(u)>83||id===14&&x<-70&&y>162||id===20&&u<-79&&y>164||id===23&&u<-104&&y>170||id===34&&side<105&&y>210||id===33&&y>233&&warm)return c
  if(y>hy-16&&side<60&&warm||y>hy-2&&side<56&&d>0)return c
  if(y>hy+3&&side<57)return c
  if(id===18&&y>28&&side<74&&d>0)return c
  if(id===22&&r>90&&r>g*1.5&&y<50)return c
  // An exposed arm follows the elbow/wrist line, including its occluded half.
  if(id===0&&x<-64&&x>-95&&y>50&&y<105&&skinish)return top
  if(id===0&&x>43&&x<83&&y>30&&y<130&&skinish)return top
  if(id===0&&y>87&&y<125&&u<0&&side>65&&skinish)return top
  if(id===0&&y<98&&y>-108){
   if(x<-75&&y<88){
    const fall=limit((86-y)/184),center=-1+fall*26,half=32-16*ramp(.81,1,fall)
    const edge=max(abs(z-center)-half,x+96,-97-y)
    const base=y<(-18+z*.33)?pants:top
    return mix(cloth(c,base,1,7),skinish?mix(c,skin,.62):skin,ramp(2,-1,edge))
   }
   if(z<-20&&y>-91)return cloth(c,y>-24?top:pants,1,9)
   if(u>0&&y>-45&&x>71&&z>-21&&skinish)return c
   if(skinish&&side>80&&z>=-21&&y>-86)return c
   if(y>-3&&d>33&&side<52)return c
   return cloth(c,y<-2?pants:top,hidden)
  }
  if(id===1&&x<-83&&z>-39&&z<38&&y>8&&y<86)return mix(cloth(c,top,1,6),top,ramp(42,23,hypot(z-1,y-39)))
  if(id===1&&u<-48&&y>0&&y<240&&r>132)return top
  if(id===1&&y>-64&&y<268&&d>(y>230?29:37)&&side<88){
   if(y>241&&warm)return c
   const width=36-14*ramp(-16,215,y)+6*ramp(210,253,y)
   const edge=abs(u+5)-width
   if(y< -33-.006*u*u)return pants
   if(edge<0&&y>264)return skin
   if(edge<0)return under
   if(edge<3)return [83,103,130]
   if(u>0&&abs(edge-8)<2&&y<221&&y>0&&abs((y%37)-18)<2)return [194,207,216]
   return cloth(c,top,1,9)
  }
  if(y>hem-125&&y<hy+67){
   const j=u>0?5:11
   const upper=near(x,y,z,j),lower=near(x,y,z,j+1),hand=near(x,y,z,j+2)
   const nearArm=min(upper,lower,hand)
   let sleeve=arm>.51||arm>.12&&nearArm<47**2||nearArm<35**2&&side>88
   if(sleeve&&nearArm<44**2){
    const end=J[j+2][1]
    const isHand=hand<lower&&hand<upper||y<end&&end<J[j+1][1]
    let bare=cuff?(y<cuff||lower<upper&&J[j+2][1]>J[j+1][1]&&lower<42**2||isHand):isHand
    if(id===0)bare=false
    if(id===1||id===7&&u>0||[9,17,30,32].includes(id))bare=false
    if(id===4&&u<0&&y>108)bare=true
    if(id===3&&y<0)bare=false
    if(id===27&&y<32&&d<30)bare=false
    if(bare){
     if(skinish&&diff(c,skin)<42)return c
     if(id===20&&y<121&&u>70&&ink)return c
     if(!cuff&&side<95&&d<40&&!skinish)return c
     return cloth(c,skin,cuff&&arm>.86&&nearArm<25**2?hidden:0,15)
    }
    if(id===28&&front>.25||id===33&&front>.2||id===22&&u<0||id===18&&y>165&&skinish&&u<0)return c
    if(skinish&&!cuff&&hand<1600&&front>.3)return c
    return cloth(c,top,max(hidden,skinish?.45:0),14)
   }
  }
  if(y<hem-100){
   if(id===22)return y<-375?c:cloth(c,pants,hidden)
   if(y<boot){
    const band=sole&&y<-480
    return cloth(c,band?[214,211,207]:shoe,hidden*(band?.86:.89),12)
   }
   if(short&&y<short){
    if(sock&&y<boot+23)return cloth(c,white,hidden)
    return cloth(c,skin,max(hidden,skinish?0:ramp(short-5,short-33,y)*.55))
   }
   if(short&&y>short)return cloth(c,pants,hidden)
   return cloth(c,pants,hidden*.96,11)
  }
  if(id===25&&y<60||id===22&&y<5||id===28&&y>40&&front>.35)return c
  const line=hem+min(side,99)*.029+2*sin(u*.033)
  const target=y<line?pants:top
  if(id===0&&d<-14&&y>-56&&y<83&&skinish)return target
  if(y<line&&short&&y<short)return cloth(c,skin,hidden)
  if(y>hy-28&&side<60&&d>-27&&skinish)return c
  if(warm&&!skinish&&diff(c,top)<43)return c
  if(id===0&&d>30&&abs(u)<46&&y>-4&&y<245&&ink)return c
  if(y>line&&open&&d>25&&side<69){
   // The right and left edges of an open shirt form one continuous placket.
   if(id===0||id===3||id===5||id===9||id===30){
    const t=limit((y-hem)/(hy-hem))
    const center=id===0?-4:id===3?-10:-5
    const panel=(id===0?31:32)-12*t+6*sin(t*4)
    if(t<.96&&y>hem+12&&d>45){
     const edge=abs(u-center)-panel
     if(id===0){
      const f=ramp(-1,1,edge)
      const shirt=mix(under,top,f)
      if(y<2)return c
      if(id===0&&edge>0&&diff(c,top)<24)return c
      return cloth(c,shirt,1,9)
     }
     if(edge>6&&r>177&&g>165)return top
    }
   }
   if(r>170&&side<44&&y<hy-30&&d>45)return c
  }
  if(y>line&&d<5&&id===18&&y<183&&side<59)return pants
  if(y>line&&d>20&&front>.2&&side<70&&!open)return c
  if(open&&side>51&&y>line&&y<hy&&r>167&&g>163&&id!==14&&id!==15&&id!==6&&id!==25)return cloth(c,top,1)
  if(id===0&&y<94&&y>-61&&d<-14&&skinish)return target
  if(id===0&&d<0&&y>line&&side<88)return cloth(c,top,1,8)
  if(id===1&&d<0&&y>line&&side<90)return cloth(c,top,1,10)
  return cloth(c,target,max(hidden*.98,back),11)
 }
}
module.exports={boundaries,ramp,mix,diff,outfits,rgb}
