import numpy as np,json,sys
from numba import njit
from PIL import Image
src=open('/home/claude/shalek/tools/portraits/paint.py').read();ns={'np':np,'njit':njit};exec(src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster']
def normals(V,F):
    n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);N=np.zeros_like(V)
    for i in range(3):np.add.at(N,F[:,i],n)
    return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
def look(V,F,C,D=(28,0,-45,-90,180,90),zoom=800,oy=0,ox=0,w=420,h=860,flat=False):
    """C: a colour for each triangle, 0..255"""
    N=normals(V,F);row=[]
    for d in D:
        a=np.radians(d);x=V[:,0]*np.cos(a)-V[:,2]*np.sin(a);z=V[:,0]*np.sin(a)+V[:,2]*np.cos(a);_,f,b=raster(np.stack([(x-ox)*zoom+w/2,h/2-(V[:,1]-oy)*zoom],1),z,F,w,h);k=f>=0;t=F[f[k]];q=np.c_[b[k],1-b[k].sum(1)][...,None];n=(N[t]*q).sum(1);L=np.array([-.35*1,.6,.7]);nx=n[:,0]*np.cos(a)-n[:,2]*np.sin(a);nz=n[:,0]*np.sin(a)+n[:,2]*np.cos(a);s=.62+.38*np.clip(nx*-.35+n[:,1]*.55+nz*.7,0,1);im=np.full((h,w,3),(196,224,229),np.uint8);im[k]=(C[f[k]]*(1 if flat else s[:,None])).clip(0,255);row.append(im)
    return np.hstack(row)
