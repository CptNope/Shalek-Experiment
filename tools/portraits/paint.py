"""Fits a TRELLIS.2 model to its drawing, then paints the drawing back on.
python3 paint.py model.glb drawing.png out_prefix"""
import sys,cv2,numpy as np,trimesh
from numba import njit
from scipy.optimize import minimize
from PIL import Image
src,draw,out=sys.argv[1:4];TS=2048
g=trimesh.load(src).to_geometry();V=np.array(g.vertices,float);F=np.array(g.faces);UV=np.array(g.visual.uv);N=np.array(g.vertex_normals)
tex=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((TS,TS),Image.LANCZOS)).astype(np.float32)
V-=(V.max(0)+V.min(0))/2;V/=np.ptp(V[:,1])
@njit(cache=True)
def raster(P,Z,F,w,h):
    zb=np.full((h,w),-1e9);fi=np.full((h,w),-1);ba=np.zeros((h,w,2))
    for k in range(len(F)):
        a,b,c=F[k];x0,y0=P[a];x1,y1=P[b];x2,y2=P[c]
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-12:continue
        for y in range(max(0,int(min(y0,y1,y2)-.5)),min(h-1,int(max(y0,y1,y2)+.5))+1):
            for x in range(max(0,int(min(x0,x1,x2)-.5)),min(w-1,int(max(x0,x1,x2)+.5))+1):
                px=x+.5;py=y+.5;u=((y1-y2)*(px-x2)+(x2-x1)*(py-y2))/d;v=((y2-y0)*(px-x2)+(x0-x2)*(py-y2))/d
                if u<-1e-6 or v<-1e-6 or u+v>1+1e-6:continue
                z=u*Z[a]+v*Z[b]+(1-u-v)*Z[c]
                if z>zb[y,x]:zb[y,x]=z;fi[y,x]=k;ba[y,x,0]=u;ba[y,x,1]=v
    return zb,fi,ba
def cam(p):
    az,el,s,tx,ty=p[:5];ca,sa,ce,se=np.cos(az),np.sin(az),np.cos(el),np.sin(el)
    R=np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]]);E=np.array([[1,0,0],[0,ce,-se],[0,se,ce]]);return E@R
def project(p,X,scale=1):
    q=X@cam(p).T;return np.stack([(q[:,0]*p[2]+p[3])*scale,(-q[:,1]*p[2]+p[4])*scale],1),q[:,2]
im=np.array(Image.open(draw).convert('RGBA'));H0,W0=im.shape[:2]
pad=60;im=np.pad(im,((pad,pad),(pad,pad),(0,0)));H,W=im.shape[:2]
vc=np.zeros((len(V),3),np.float32);vc[:]=tex[np.clip(((1-UV[:,1]%1)*TS).astype(int),0,TS-1),np.clip((UV[:,0]%1*TS).astype(int),0,TS-1)]
fc=vc[F].mean(1)
q=.4;sw,sh=int(W*q),int(H*q);am=cv2.resize(im[...,3],(sw,sh),interpolation=cv2.INTER_AREA)>128;ai=cv2.GaussianBlur(cv2.resize(im[...,:3],(sw,sh),interpolation=cv2.INTER_AREA).astype(np.float32),(0,0),3)
ys,xs=np.where(im[...,3]>128);cx,cy,hh=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2,ys.max()-ys.min()
def loss(p):
    P,Z=project(p,V,q);zb,fi,ba=raster(P,Z,F,sw,sh);m=fi>=0
    c=np.zeros((sh,sw,3),np.float32);c[m]=fc[fi[m]];c=cv2.GaussianBlur(c,(0,0),3)
    both=m&am;iou=both.sum()/max(1,(m|am).sum());return 1-iou+.9*np.abs(c[both]-ai[both]).mean()/255
best=min((loss([a,e,hh,cx,cy]),a,e) for a in np.radians(np.arange(-60,61,10)) for e in (0,.12))
p0=np.array([best[1],best[2],hh,cx,cy]);step=np.array([.15,.1,30,12,12])
simplex=np.vstack([p0]+[p0+np.eye(5)[i]*step[i] for i in range(5)])
r=minimize(loss,p0,method='Nelder-Mead',options=dict(initial_simplex=simplex,maxiter=260,xatol=1e-3,fatol=1e-5));p=r.x
P,Z=project(p,V,q);m=raster(P,Z,F,sw,sh)[1]>=0
print('angle',np.degrees(p[:2]).round(1),'loss',round(r.fun,4),'overlap',round((m&am).sum()/(m|am).sum(),4))
# bring features into line with a smooth warp
S=2;w2,h2=W*S,H*S;P,Z=project(p,V,S);zb,fi,ba=raster(P,Z,F,w2,h2);m=fi>=0
def attr(A,fi,ba):
    t=F[fi];return A[t[...,0]]*ba[...,:1]+A[t[...,1]]*ba[...,1:2]+A[t[...,2]]*(1-ba.sum(-1,keepdims=True))
uv=attr(UV,fi,ba);bg=np.array([120,150,178],np.float32)
def look(T,uv):return cv2.remap(T,(uv[...,0]%1*TS-.5).astype(np.float32),((1-uv[...,1]%1)*TS-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
R=np.where(m[...,None],look(tex,uv),bg)
big=cv2.resize(im,(w2,h2),interpolation=cv2.INTER_CUBIC);al=big[...,3:]/255.;I=big[...,:3]*al+bg*(1-al)
# extend the drawing past its outline so no background is picked up
solid=cv2.erode((big[...,3]>245).astype(np.uint8),np.ones((5,5),np.uint8));dist,lab=cv2.distanceTransformWithLabels(1-solid,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
yy,xx=np.where(solid>0);lut=np.zeros((lab.max()+1,2),int);lut[lab[yy,xx]]=np.stack([yy,xx],1);near=lut[lab];ext=big[...,:3][near[...,0],near[...,1]].astype(np.float32)
# every texel: where is it, which way does it face, can the drawing see it
Pt=np.stack([UV[:,0]%1*TS,(1-UV[:,1]%1)*TS],1);_,tf,tb=raster(Pt,np.zeros(len(V)),F,TS,TS);tm=tf>=0
X=attr(V,tf,tb);nn=attr(N,tf,tb);nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-9
q2,tz=project(p,X.reshape(-1,3),S);q2=q2.reshape(TS,TS,2).astype(np.float32);tz=tz.reshape(TS,TS)
face=(nn@cam(p).T)[...,2];zz=cv2.dilate(np.where(m,zb,-9).astype(np.float32),np.ones((3,3)))
seen=cv2.remap(zz,q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_NEAREST)-tz<.012
edge=cv2.remap(cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5),q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_LINEAR)
ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
w=(ss(.22,.55,face)*seen*ss(2,9,edge)*tm).astype(np.float32);w=np.minimum(w,cv2.GaussianBlur(w,(0,0),2.5)*1.0)
Lab=lambda x:cv2.cvtColor((x/255).astype(np.float32),cv2.COLOR_RGB2LAB)
A=Lab(tex);Y=X[...,1].astype(np.float32);body=Y<.5-.165;rng=np.random.default_rng(1);pick=rng.choice(np.flatnonzero(tm),60000)
# Group the model's colours by shade and by height, so a dark shirt is not confused with dark hair.
feat=np.dstack([A[...,0],A[...,1]*1.5,A[...,2]*1.5,Y*110]).astype(np.float32);K=26
_,_,C=cv2.kmeans(feat.reshape(-1,4)[pick],K,None,(3,60,.1),4,cv2.KMEANS_PP_CENTERS)
idx=np.zeros((TS,TS),int);wt=np.zeros((TS,TS,3),np.float32);ids=np.zeros((TS,TS,3),int)
for r0 in range(0,TS,256):
    D2=((feat[r0:r0+256,:,None,:]-C)**2).sum(-1);o=np.argpartition(D2,3,-1)[...,:3];v=np.take_along_axis(D2,o,-1);ids[r0:r0+256]=o;wt[r0:r0+256]=np.exp(-(v-v.min(-1,keepdims=True))/90);idx[r0:r0+256]=D2.argmin(-1)
wt/=wt.sum(-1,keepdims=True)
def recolour(B,good):
    """Move each colour group to what the drawing shows there, keeping the model's own soft detail."""
    tgt=np.zeros((K,3),np.float32);have=np.zeros(K,bool);cen=np.zeros((K,3),np.float32)
    for k in range(K):
        s=(idx==k);cen[k]=np.median(A[s&tm],0) if (s&tm).any() else 0
        t=s&good
        if t.sum()>400:
            smp=B[t];smp=smp[rng.choice(len(smp),min(len(smp),4000))].astype(np.float32)
            _,l,cc=cv2.kmeans(smp,min(3,len(smp)),None,(3,20,.5),2,cv2.KMEANS_PP_CENTERS);tgt[k]=cc[np.bincount(l.ravel()).argmax()];have[k]=True
    for k in np.flatnonzero(~have):
        j=np.flatnonzero(have);tgt[k]=tgt[j[((C[j]-C[k])**2).sum(1).argmin()]]
    dev=np.clip((A-(wt[...,None]*cen[ids]).sum(2))*np.array([.45,.3,.3]),-9,9)
    return np.clip(cv2.cvtColor(((wt[...,None]*tgt[ids]).sum(2)+dev).astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);dis.setFinestScale(2);fl=np.zeros((h2,w2,2),np.float32);cur=tex
def prep(x):return cv2.GaussianBlur(cv2.cvtColor(x.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2GRAY),(0,0),2)
for step_ in range(3):
    d=cv2.remap(fl,q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_LINEAR);hit=cv2.remap(ext,q2[...,0]+d[...,0]-.5,q2[...,1]+d[...,1]-.5,cv2.INTER_LINEAR);B=Lab(hit)
    rest=recolour(B,w>.7)
    if step_==2:break
    R=np.where(m[...,None],look(rest.astype(np.float32),uv),bg);fl=dis.calc(prep(R),prep(I),None);fl=cv2.GaussianBlur(cv2.medianBlur(fl,5),(0,0),7);mag=np.linalg.norm(fl,axis=-1,keepdims=True);fl*=np.minimum(1,45/np.maximum(mag,1e-3));fl=fl.astype(np.float32)
    print('warp px',np.abs(fl[m]).mean().round(1))
off=np.linalg.norm((B-Lab(rest.astype(np.float32)))*np.array([.6,1.3,1.3]),axis=-1)
w=np.where(body,w*(1-ss(14,26,cv2.GaussianBlur(off.astype(np.float32),(0,0),1.5))),w)
T=rest*(1-w[...,None])+hit*w[...,None]
_,lb=cv2.distanceTransformWithLabels((~tm).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);yy,xx=np.where(tm);lut=np.zeros((lb.max()+1,2),int);lut[lb[yy,xx]]=np.stack([yy,xx],1);T=T[lut[lb][...,0],lut[lb][...,1]]
Image.fromarray(T.clip(0,255).astype(np.uint8)).save(out+'_tex.png')
np.savez(out+'_fit.npz',p=p,V=V,F=F,UV=UV,N=N)
def shot(T,az,el=0,s=900):
    qq=[az,el,s*.92,s*.3,s*.5];P,Z=project(qq,V);zb,fi,ba=raster(P,Z,F,int(s*.6),s);m=fi>=0;c=look(T.astype(np.float32),attr(UV,fi,ba));n=attr(N,fi,ba);n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    L=.86+.16*np.clip(n@np.array([-.3,.6,.7]),0,1);return np.where(m[...,None],c*L[...,None],250).clip(0,255).astype(np.uint8)
a=p[0];row=lambda T:np.hstack([shot(T,x) for x in(a,a+.6,a-.7,a+1.6,a+3.1)])
z=lambda T:shot(T,a,0,2600)[100:760,430:1130]
Image.fromarray(np.vstack([row(tex),row(T)])).save(out+'_views.jpg',quality=90)
i2=I[int(pad*S):int(pad*S)+340,int(pad*S)+120:int(pad*S)+480];i2=cv2.resize(i2.astype(np.uint8),(700,660),interpolation=cv2.INTER_CUBIC)
Image.fromarray(np.hstack([i2,z(tex),z(T)])).save(out+'_face.jpg',quality=92)
