"""orig.py redrawn.png original_cutout.png out.png : the redrawn piece, with the original drawing's own pixels wherever they agree"""
import sys,cv2,numpy as np
from PIL import Image,ImageDraw
a=Image.open(sys.argv[1]).convert('RGB').resize((1024,1024),Image.LANCZOS);o=np.array(Image.open(sys.argv[2]).convert('RGBA'));A=np.array(a)
m=(A.min(2)<236).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((3,3)))
g=lambda x:cv2.cvtColor(x,cv2.COLOR_RGB2GRAY).astype(np.float32)/255;om=o[...,3]>200;O=o[...,:3].copy();O[~om]=255;W=A.copy();W[m==0]=255
mk=cv2.erode((om&(m>0)).astype(np.uint8),np.ones((9,9)))*255;w=np.eye(2,3,dtype=np.float32)
try:c,w=cv2.findTransformECC(g(O),g(W),w,cv2.MOTION_AFFINE,(3,200,1e-6),mk,9)
except Exception as e:c=str(e)
A=cv2.warpAffine(A,w,(1024,1024),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=(255,)*3);m=cv2.warpAffine(m*255,w,(1024,1024),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)>127
L=lambda x:cv2.cvtColor(cv2.GaussianBlur(x,(0,0),3).astype(np.float32)/255,cv2.COLOR_RGB2LAB);d=np.linalg.norm((L(A)-L(O))*[.6,1.6,1.6],axis=2);ok=(d<13)&om;ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5)))>0;ok&=om;ok=cv2.morphologyEx(ok.astype(np.uint8),cv2.MORPH_OPEN,np.ones((15,15)));m|=ok>0;m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)));n,l,st,_=cv2.connectedComponentsWithStats(m);m=np.isin(l,1+np.flatnonzero(st[1:,4]>1500));k=cv2.GaussianBlur(cv2.erode(ok,np.ones((3,3))).astype(np.float32),(0,0),1.5)[...,None]
r=(O*k+A*(1-k)).clip(0,255).astype(np.uint8);al=(m|(ok>0)&m).astype(np.uint8)*255;Image.fromarray(np.dstack([r,al])).save(sys.argv[3]);print('match',c,'shift',w.round(3).tolist(),'original share',round(float((ok>0)[m].mean()),3))
v=np.where(m[...,None],r,235);v2=v.copy();v2[(ok==0)&m]=v2[(ok==0)&m]//2+np.array([120,0,120]);Image.fromarray(np.hstack([v,v2]).astype(np.uint8)).save('/tmp/orig_'+sys.argv[3].split('/')[-1][:-4]+'.jpg')
