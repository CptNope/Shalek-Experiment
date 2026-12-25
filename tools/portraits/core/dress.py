"""dress.py : clothes are fitted to the core body in a plain A-pose, tied to its bones, then carried into the drawing's pose."""
import numpy as np,json
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from pose import solve
from glb import load
from u import normals,look
from PIL import Image
n3=np.linalg.norm
def apose(J,arm=62,leg=5):
    Q={};J={k:np.array(v) for k,v in J.items() if not k.startswith('twist')};H=(J['hipL']+J['hipR'])/2;S=(J['shoulderL']+J['shoulderR'])/2;hw=n3(J['hipL']-J['hipR'])/2;sw=n3(J['shoulderL']-J['shoulderR'])/2;t=n3(S-H)
    for s,x in(('L',1),('R',-1)):
        a=np.radians(arm);d=np.array([x*np.cos(a),-np.sin(a),0]);l=np.array([x*np.sin(np.radians(leg)),-np.cos(np.radians(leg)),0]);h=np.array([x*hw,0,0]);p=np.array([x*sw,t,0]);L=lambda a,b:n3(J[a+s]-J[b+s])
        Q['hip'+s]=h;Q['shoulder'+s]=p;Q['elbow'+s]=p+d*L('shoulder','elbow');Q['wrist'+s]=Q['elbow'+s]+d*L('elbow','wrist');Q['index'+s]=Q['wrist'+s]+d*.05+[0,0,.01];Q['pinky'+s]=Q['wrist'+s]+d*.05-[0,0,.01];Q['knee'+s]=h+l*L('hip','knee');Q['ankle'+s]=Q['knee'+s]+l*L('knee','ankle');Q['heel'+s]=Q['ankle'+s]+[0,-.045,-.03];Q['toe'+s]=Q['ankle'+s]+[0,-.045,.09]
    return Q,H
def pairs(F):e=np.sort(np.concatenate([F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]),1);return np.unique(e,axis=0)
def weld(V,F,UV=None):
    _,i,inv=np.unique(np.round(V,6),axis=0,return_index=True,return_inverse=True);return V[i],inv.ravel()[F]
def smooth(W,E,n,times,keep=.5):
    A=coo_matrix((np.ones(2*len(E)),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),shape=(n,n)).tocsr();d=np.asarray(A.sum(1)).ravel()+1e-9
    for _ in range(times):W=keep*W+(1-keep)*(A@W)/d.reshape((-1,)+(1,)*(W.ndim-1))
    return W
def tie(G,F,A,allow,k=12,times=25):
    """weights for clothes from the nearest body, smoothed so cloth bends softly"""
    ok=np.isin(np.array(A['N'])[A['w'].argmax(1)],allow);t=cKDTree(A['P'][ok]);d,i=t.query(G,k=k);q=1/(d+.004)**2;W=(A['w'][ok][i]*q[...,None]).sum(1)/q.sum(1,keepdims=True);W[:,[n not in allow for n in A['N']]]=0;W/=W.sum(1,keepdims=True);return smooth(W,pairs(F),len(G),times)
def outward(G,F,A,ease,rounds=5,allow=None,reach=.028):
    """move cloth off the body, whole folds at a time, so its inside and outside stay apart"""
    NB=normals(A['P'],A['F']);ok=np.ones(len(A['P']),bool) if allow is None else np.isin(np.array(A['N'])[A['w'].argmax(1)],allow);t=cKDTree(A['P'][ok]);tot=0
    for r in range(rounds):
        d,i=t.query(G,k=6);n=NB[ok][i].mean(1);n/=n3(n,axis=1,keepdims=True);h=((G-A['P'][ok][i].mean(1))*n).sum(1);p=np.clip(ease-h,0,.03);tot=max(tot,int((p>0).sum()));D=n*p[:,None];q=cKDTree(G);sel=np.random.default_rng(r).permutation(len(G))[:6000];q=cKDTree(G[sel]);d,i=q.query(G,k=40);w=np.exp(-(d/reach)**2)[...,None];w=w*(p[sel][i]>0)[...,None]+w*.35;m=(D[sel][i]*w).sum(1)/w.sum(1);G=G+m*1.1
    print('pushed out',tot,'of',len(G),'still inside',int((h<0).sum()));return G
def centre(G,A,y0,y1,xw,ease):
    """match depth and place of cloth to the body between two heights"""
    f=lambda P:P[(P[:,1]>y0)&(P[:,1]<y1)&(np.abs(P[:,0])<xw)];b,g=f(A['P']),f(G);k=max(1,(np.ptp(b[:,2])+2*ease)/np.ptp(g[:,2]));c=(b[:,2].max()+b[:,2].min())/2;gc=(g[:,2].max()+g[:,2].min())/2;print('depth x',round(k,3),'shift',round(c-gc,3));G=G.copy();G[:,2]=(G[:,2]-gc)*k+c;return G
