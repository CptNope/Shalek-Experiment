"""Pushes a neck that flares out over a collar back down inside it.
tuck.py <prefix> z y0 y1 : skin behind z and between heights y0 and y1 is folded straight down"""
import sys,numpy as np
from PIL import Image
p=sys.argv[1];z0,y0,y1=map(float,sys.argv[2:5]);d=dict(np.load(p+'_fit.npz'));V,UV=d['V'],d['UV'];T=np.array(Image.open(p+'_tex.png').convert('RGB')).astype(int);n=len(T)
C=T[np.clip(((1-UV[:,1])*n).astype(int),0,n-1),np.clip((UV[:,0]*n).astype(int),0,n-1)]
k=(V[:,2]<z0)&(V[:,1]>y0)&(V[:,1]<y1)&(C[:,0]>140)&(C[:,1]>100);e=z0-V[k,2]
_,same=np.unique(V.round(6),axis=0,return_inverse=True);same=same.ravel();hit=np.zeros(same.max()+1,bool);hit[same[k]]=1;k=hit[same]&(V[:,2]<z0) # copies of a point move together
e=z0-V[k,2];V[k,2]=z0-.15*e;V[k,1]-=e*1.05;d['V']=V;np.savez(p+'_fit.npz',**d);print('tucked',int(k.sum()))
