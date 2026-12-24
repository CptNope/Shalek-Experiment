"""Repaints small specks on a joined person with the colour around them.
dab.py prefix '[[x,y,r],...]' : x,y are pixels in prefix_views.jpg, r is in body heights"""
import sys,json,os,cv2,numpy as np
from PIL import Image
from numba import njit
from scipy.spatial import cKDTree
HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();ns={'np':np,'njit':njit};exec(src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster']
p=sys.argv[1];z=np.load(p+'_fit.npz');V,F,UV,N=z['V'],z['F'],z['UV'],z['N'];T=np.array(Image.open(p+'_tex.png').convert('RGB'));n=len(T);D=(28,0,-45,-90,180,90)
ok=np.ptp(UV[F],axis=1).max(1)<.5;_,fi,ba=raster(np.stack([UV[:,0]*n,(1-UV[:,1])*n],1),np.zeros(len(V)),F[ok],n,n);m=fi>=0;w=np.c_[ba[m],1-ba[m].sum(1)][...,None];t=F[ok][fi[m]];X=(V[t]*w).sum(1);Y=(N[t]*w).sum(1);Y/=np.linalg.norm(Y,axis=1,keepdims=True)+1e-9;tree=cKDTree(X);C=T[m].astype(np.float32)
for x,y,r in json.loads(sys.argv[2]):
    i=int(x//420);zoom,oy=((800,0),(2100,.36))[int(y//860)];a=np.radians(D[i]);px=V[:,0]*np.cos(a)-V[:,2]*np.sin(a);pz=V[:,0]*np.sin(a)+V[:,2]*np.cos(a);_,f,b=raster(np.stack([px*zoom+210,430-(V[:,1]-oy)*zoom],1),pz,F,420,860);u,v=int(x%420),int(y%860)
    if f[v,u]<0:print('nothing at',x,y);continue
    q=F[f[v,u]];wb=np.r_[b[v,u],1-b[v,u].sum()];P=(V[q]*wb[:,None]).sum(0);nn=(N[q]*wb[:,None]).sum(0);nn/=np.linalg.norm(nn)
    big=np.array(tree.query_ball_point(P,2.1*r));big=big[(Y[big]@nn)>.2];d=np.linalg.norm(X[big]-P,axis=1);ring=C[big[d>1.25*r]];col=np.median(ring,0);k=np.clip((1.15*r-d)/(.25*r),0,1)[:,None];C[big]=C[big]*(1-k)+col*k;print('dab',P.round(3),col.astype(int),int((k>0).sum()))
T[m]=C.clip(0,255).astype(np.uint8);k=(~m).astype(np.uint8);_,lb=cv2.distanceTransformWithLabels(k,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);ys,xs=np.where(m);lut=np.zeros((lb.max()+1,2),int);lut[lb[ys,xs]]=np.stack([ys,xs],1);T=T[lut[lb][...,0],lut[lb][...,1]];Image.fromarray(T).save(p+'_tex.png')
Ti=T.astype(np.float32);rows=[]
for zoom,oy in((800,0),(2100,.36)):
    row=[]
    for d in D:
        a=np.radians(d);x=V[:,0]*np.cos(a)-V[:,2]*np.sin(a);zz=V[:,0]*np.sin(a)+V[:,2]*np.cos(a);_,f,b=raster(np.stack([x*zoom+210,430-(V[:,1]-oy)*zoom],1),zz,F,420,860);k=f>=0;t=F[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];q=(UV[t]*w).sum(1);nn=(N[t]*w).sum(1);im=np.full((860,420,3),(196,224,229),np.uint8);im[k]=(Ti[np.clip(((1-q[:,1])*n).astype(int),0,n-1),np.clip((q[:,0]*n).astype(int),0,n-1)]*(.88+.12*nn[:,1:2])).clip(0,255);row.append(im)
    rows.append(np.hstack(row))
Image.fromarray(np.vstack(rows)).save(p+'_views.jpg',quality=90)
