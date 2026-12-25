import trimesh,numpy as np
def load(p):
    g=trimesh.load(p).to_geometry();V=np.array(g.vertices,float);F=np.array(g.faces);UV=np.array(g.visual.uv)%1;T=np.array(g.visual.material.baseColorTexture.convert('RGB'));V-=(V.max(0)+V.min(0))/2;V/=np.ptp(V,axis=0).max();return V,F,UV,T
def tint(F,UV,T):
    n=len(T);u=UV[F].mean(1)%1;return T[np.clip(((1-u[:,1])*n).astype(int),0,n-1),np.clip((u[:,0]*n).astype(int),0,n-1)].astype(float)
