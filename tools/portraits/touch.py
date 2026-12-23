"""Hand touch-ups for spots the drawing hides: touch.py <prefix> [--where x,y ...]
Reads "touch" from <prefix>_extra.json. Each entry paints one box of the model:
  box   [x0,x1,y0,y1,z0,z1] in model units (height 1, feet at -.5, facing +z); null leaves a side open
  to    the colour, "#rrggbb"
  disc  optional [y,z,radius y,radius z]: keep to an oval seen from the side, such as racket strings
  only  optional [colour, distance]: change only what is close to this colour (Lab distance)
  not   optional [colour, distance]: leave what is close to this colour
Keeps the untouched texture as <prefix>_tex0.png, so it can run again."""
import sys,json,os,shutil,numpy as np,cv2
from PIL import Image
HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();ns={'np':np};exec('from numba import njit\n'+src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns)
pre=sys.argv[1];todo=json.load(open(pre+'_extra.json')).get('touch',[]);tex,keep=pre+'_tex.png',pre+'_tex0.png'
if os.path.exists(keep) and os.path.getmtime(keep)>=os.path.getmtime(tex)-1 or (os.path.exists(keep) and os.path.exists(pre+'_touched') and os.path.getmtime(tex)<=os.path.getmtime(pre+'_touched')+2):shutil.copy2(keep,tex)
if not todo:sys.exit()
shutil.copy2(tex,keep);z=np.load(pre+'_fit.npz');V,F,UV,N=z['V'],z['F'],z['UV'],z['N'];T=np.array(Image.open(tex).convert('RGB')).astype(np.float32);S=T.shape[0];U=UV%1;F=F[np.ptp(U[F],axis=1).max(1)<.5]
_,fi,ba=ns['raster'](np.stack([U[:,0]*S,(1-U[:,1])*S],1),np.zeros(len(U)),F,S,S);m=fi>=0;t=F[fi[m]];w=np.c_[ba[m],1-ba[m].sum(1)];X=(V[t]*w[...,None]).sum(1);n=(N[t]*w[...,None]).sum(1);C=T[m]
hexa=lambda h:np.array([int(h[i:i+2],16) for i in(1,3,5)],np.float32);lab=lambda c:cv2.cvtColor((np.atleast_2d(c)[None]/255).astype(np.float32),cv2.COLOR_RGB2LAB)[0]
for q in todo:
    k=np.ones(len(X),bool)
    for i,b in enumerate(q['box']):
        if b is not None:k&=(X[:,i//2]>b) if i%2==0 else (X[:,i//2]<b)
    if 'disc' in q:y_,z_,a_,b_=q['disc'];k&=((X[:,1]-y_)/a_)**2+((X[:,2]-z_)/b_)**2<1
    L=lab(C)
    if 'only' in q:k&=np.linalg.norm(L-lab(hexa(q['only'][0])),axis=1)<q['only'][1]
    if 'not' in q:k&=np.linalg.norm(L-lab(hexa(q['not'][0])),axis=1)>q['not'][1]
    C[k]=hexa(q['to'])*(.95+.06*n[k,1:2]+.03*n[k,2:3]);print('  touched',int(k.sum()),q['to'])
T[m]=C.clip(0,255);gap=np.ones((S,S),np.uint8);gap[m]=0;_,lb=cv2.distanceTransformWithLabels(gap,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);yy,xx=np.where(m);lut=np.zeros((lb.max()+1,2),int);lut[lb[yy,xx]]=np.stack([yy,xx],1);near=gap.astype(bool)&(cv2.distanceTransform(gap,cv2.DIST_L2,5)<6);T[near]=T[lut[lb[near]][:,0],lut[lb[near]][:,1]]
Image.fromarray(T.astype(np.uint8)).save(tex);open(pre+'_touched','w').write('1')
