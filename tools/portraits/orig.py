"""orig.py redrawn.png original_cutout.png out.png : the redrawn piece, with the original drawing's own pixels wherever they agree"""
import sys,cv2,numpy as np
from PIL import Image,ImageDraw
a=Image.open(sys.argv[1]).convert('RGB').resize((1024,1024),Image.LANCZOS);o=np.array(Image.open(sys.argv[2]).convert('RGBA'));A=np.array(a)
import os
if os.environ.get('BLUE'): # an animal redrawn on light blue: lift it off its background
    e=np.concatenate([A[:40].reshape(-1,3),A[-40:].reshape(-1,3),A[:,:40].reshape(-1,3),A[:,-40:].reshape(-1,3)]);bg=np.median(e,0);lb=lambda x:cv2.cvtColor((np.asarray(x,np.float32)/255).reshape(-1,1,3),cv2.COLOR_RGB2LAB).reshape(-1,3);d_=np.linalg.norm((lb(A)-lb(bg[None]))*[.45,1,1],axis=1).reshape(1024,1024);A[d_<11]=255;BG=d_<11
m=(A.min(2)<236).astype(np.uint8)
if os.environ.get('BLUE'):m=(~BG).astype(np.uint8)
m=m;m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)))
g=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY).astype(np.float32)/255;om=o[...,3]>200
for b_ in [v for v in os.environ.get('NOTO','').split(';') if v]: # places where the original shows something else
    x0,y0,x1,y1=map(int,b_.split(','));om[y0:y1,x0:x1]=False
O=o[...,:3].copy();O[~om]=255;W=A.copy();W[m==0]=255
mk=cv2.erode((om&(m>0)).astype(np.uint8),np.ones((9,9)))*255;# line the redrawn picture up with the original: matching points first, then a fine adjustment; keep whichever agrees most
I_=np.eye(2,3,dtype=np.float32);cand=[I_];Ls=lambda x:cv2.cvtColor(cv2.GaussianBlur(x,(0,0),2).astype(np.float32)/255,cv2.COLOR_RGB2LAB);LO=Ls(O)
try:
    sf=cv2.SIFT_create(6000,contrastThreshold=.01);g8=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY);k1,d1=sf.detectAndCompute(g8(O),(om*255).astype(np.uint8));k2,d2=sf.detectAndCompute(g8(W),None);mt=[u for u,v in cv2.BFMatcher().knnMatch(d1,d2,k=2) if u.distance<.75*v.distance]
    if len(mt)>12:
        q,_=cv2.estimateAffinePartial2D(np.float32([k1[u.queryIdx].pt for u in mt]),np.float32([k2[u.trainIdx].pt for u in mt]),ransacReprojThreshold=4)
        if q is not None:cand.append(q.astype(np.float32))
except cv2.error:pass
for q in cand[:]:
    try:cand.append(cv2.findTransformECC(g(O),g(W),q.copy(),cv2.MOTION_AFFINE,(3,120,1e-6),mk,9)[1])
    except cv2.error:pass
def agree(q):
    if abs(np.linalg.det(q[:,:2])-1)>.8 or np.abs(q[:,:2]-np.array([[q[0,0],q[0,1]],[-q[0,1],q[0,0]]])).max()>.05:return -1
    t=cv2.warpAffine(W,q,(1024,1024),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderValue=(255,)*3);return float((np.linalg.norm(Ls(t)-LO,axis=2)<8)[om].mean())
sc=[agree(q) for q in cand];w=cand[int(np.argmax(sc))];c=max(sc)
if os.environ.get('BLUE')=='pure':w=np.eye(2,3,dtype=np.float32);om=om&False
A=cv2.warpAffine(A,w,(1024,1024),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,)*3);m=cv2.warpAffine(m*255,w,(1024,1024),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)>127
L=lambda x:cv2.cvtColor(cv2.GaussianBlur(x,(0,0),3).astype(np.float32)/255,cv2.COLOR_RGB2LAB);d=np.linalg.norm((L(A)-L(O))*[.6,1.6,1.6],axis=2);ok=(d<13)&om;ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5)))>0;ok&=om
if os.environ.get('BLUE'):ok&=cv2.warpAffine((~BG).astype(np.uint8),w,(1024,1024),flags=cv2.INTER_NEAREST|cv2.WARP_INVERSE_MAP)>0
ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_OPEN,np.ones((15,15)));m|=ok>0;m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)));n,l,st,_=cv2.connectedComponentsWithStats(m);m=np.isin(l,1+np.flatnonzero(st[1:,4]>1500))
if os.environ.get('CLOSE'): # white cloth on a white page: close the gap a lock of hair left. size,lowest y
    q,yb=map(int,os.environ['CLOSE'].split(','));t=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(q,q)))>0;t[yb:]=False;m|=t
k=cv2.GaussianBlur(cv2.erode(ok,np.ones((3,3))).astype(np.float32),(0,0),1.5)[...,None]
r=(O*k+A*(1-k)).clip(0,255).astype(np.uint8);al=(m|(ok>0)&m).astype(np.uint8)*255;Image.fromarray(np.dstack([r,al])).save(sys.argv[3]);print('match',c,'shift',w.round(3).tolist(),'original share',round(float((ok>0)[m].mean()),3))
v=np.where(m[...,None],r,235);v2=v.copy();v2[(ok==0)&m]=v2[(ok==0)&m]//2+np.array([120,0,120]);Image.fromarray(np.hstack([v,v2]).astype(np.uint8)).save('/tmp/orig_'+sys.argv[3].split('/')[-1][:-4]+'.jpg')
