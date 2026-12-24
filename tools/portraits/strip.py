"""strip.py in.glb out.glb [below] : a head modelled alone often comes with a plain white shirt. Take off everything near-white in the lower part."""
import sys,cv2,numpy as np,trimesh
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
g=trimesh.load(sys.argv[1]).to_geometry();T=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((1024,1024)));V=np.array(g.vertices);F=np.array(g.faces);uv=np.array(g.visual.uv)[F].mean(1)%1;c=T[((1-uv[:,1])*1023).astype(int),(uv[:,0]*1023).astype(int)].astype(np.float32)/255;L=cv2.cvtColor(c[None],cv2.COLOR_RGB2LAB)[0];P=V[F].mean(1);y=(P[:,1]-V[:,1].min())/np.ptp(V[:,1])
w=(L[:,0]>72)&(np.hypot(L[:,1],L[:,2])<14);nb=cKDTree(P).query(P,k=7)[1];w=w[nb].mean(1)>.5
U=np.array(g.visual.uv)%1;cv_=T[((1-U[:,1])*1023).astype(int),(U[:,0]*1023).astype(int)].astype(np.float32)/255;l_=cv2.cvtColor(cv_[None],cv2.COLOR_RGB2LAB)[0];pale=(l_[:,0]>55)&(np.hypot(l_[:,1],l_[:,2])<14);w|=pale[F].any(1)|((L[:,0]>55)&(np.hypot(L[:,1],L[:,2])<14)) # and its pale edge along the hair
# grow over the shirt's own shading: grey next to white, as long as the change is gentle
low=y<float(sys.argv[3] if len(sys.argv)>3 else .45);w&=low;nb12=cKDTree(P).query(P,k=9)[1];gr=(np.hypot(L[:,1],L[:,2])<17)&(L[:,0]>float(__import__('os').environ.get('DARKEST','32')))&low;soft=np.linalg.norm(L[nb12]-L[:,None],axis=2)<9
for _ in range(400):
    n_=w|(gr&(w[nb12]&soft).any(1))
    if (n_^w).sum()<5:break
    w=n_
keep=~(w&(y<float(sys.argv[3] if len(sys.argv)>3 else .45)))
_,i=np.unique(np.round(V,5),axis=0,return_inverse=True);i=i.ravel();G=i[F[keep]];a=np.r_[G[:,0],G[:,1]];b=np.r_[G[:,1],G[:,2]];_,k=connected_components(coo_matrix((np.ones(len(a)),(a,b)),(i.max()+1,)*2),directed=False);k=k[G[:,0]];n=np.bincount(k);q=np.flatnonzero(keep);hi=np.zeros(len(n))-9;np.maximum.at(hi,k,y[q]);keep[q[(n[k]<60)|(hi[k]<.12)]]=False # crumbs, and the underside of the shirt
print('taken off',round(100*(~keep).mean(),1),'%');g.update_faces(keep);g.remove_unreferenced_vertices();g.export(sys.argv[2])
