"""cap.py in.glb out.glb : a body modelled without a head sometimes gets a white cap on its neck. Take off whatever sits above the first skin."""
import sys,cv2,numpy as np,trimesh
g=trimesh.load(sys.argv[1]).to_geometry();T=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((1024,1024)));V=np.array(g.vertices);F=np.array(g.faces);uv=np.array(g.visual.uv)[F].mean(1)%1;c=T[((1-uv[:,1])*1023).astype(int),(uv[:,0]*1023).astype(int)].astype(np.float32)/255;L=cv2.cvtColor(c[None],cv2.COLOR_RGB2LAB)[0];P=V[F].mean(1);lo,h=V[:,1].min(),np.ptp(V[:,1]);y=(P[:,1]-lo)/h
t=(y>.55)&(y<.78);ax=[(np.percentile(P[t,i],3)+np.percentile(P[t,i],97))/2 for i in(0,2)];col=np.hypot(P[:,0]-ax[0],P[:,2]-ax[1])<.11*h;skin=(L[:,1]>5)&(L[:,2]>4)&(np.hypot(L[:,1],L[:,2])>13);top=y[col].max();cut=None
for s in np.arange(top,top-.13,-.004):
    k=col&(y<=s)&(y>s-.004)
    if k.sum()>12 and skin[k].mean()>.55:cut=s;break
keep=np.ones(len(F),bool)
if cut is not None and cut<top-.004:keep=~(col&(y>cut))
print('taken off',round(100*(~keep).mean(),2),'% cap',None if cut is None else round(top-cut,3));g.update_faces(keep);g.remove_unreferenced_vertices();g.export(sys.argv[2])
