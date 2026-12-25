"""prep_hub.py : the hub's leaf mask and its flat purple cell"""
import numpy as np,cv2,json,sys
sys.path.insert(0,'/home/claude/shalek/tools/areas');import hub as G
D='/home/claude/areas/hub/';art=cv2.cvtColor(cv2.imread(D+'art.png'),cv2.COLOR_BGR2RGB);H,W=art.shape[:2];lab=cv2.cvtColor(cv2.bilateralFilter(art,7,30,7).astype(np.float32)/255,cv2.COLOR_RGB2LAB)
land=np.zeros((H,W),np.uint8);cv2.fillPoly(land,[np.round(G.LAND).astype(np.int32)],1);cover=G.cover(art,lab)
house=np.zeros((H,W),np.uint8);cv2.fillPoly(house,[np.array(q,np.int32) for q in ([(1016,178),(1062,158),(1090,100),(1127,78),(1200,50),(1310,-5),(1820,-5),(1822,330),(1352,606),(1272,608),(1018,470)],)],1)
m=(G.leafy(lab)&(land>0)&(house==0)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)));big=cv2.morphologyEx(np.pad(m,60,mode='edge'),cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(61,61)))[60:-60,60:-60];m|=big&cover&land;m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(9,9)))
k,l,st,_=cv2.connectedComponentsWithStats(1-m,connectivity=4)
for i in range(1,k):
    if st[i,4]<2600:m[l==i]=1
k,l,st,_=cv2.connectedComponentsWithStats(m)
for i in range(1,k):
    if st[i,4]<700:m[l==i]=0
np.save(D+'tm.npy',m);out={}
for n,(x0,y0,x1,y1) in G.CREEP.items():
    q=lab[y0:y1,x0:x1];c=((q[...,1]>9)&(q[...,2]<5)).astype(np.uint8);c=cv2.morphologyEx(c,cv2.MORPH_CLOSE,np.ones((9,9)));k,l,st,_=cv2.connectedComponentsWithStats(c);c=(l==1+st[1:,4].argmax()).astype(np.uint8);t=c.copy();cv2.floodFill(t,np.zeros((t.shape[0]+2,t.shape[1]+2),np.uint8),(0,0),2);c[t==0]=1
    top=c.copy();top[:-8]&=c[8:];top=cv2.morphologyEx(top,cv2.MORPH_OPEN,np.ones((5,5)));p=max(cv2.findContours(top,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float);p=np.array([np.convolve(np.r_[p[-7:,i],p[:,i],p[:7,i]],np.ones(15)/15,'valid') for i in(0,1)]).T
    out[n]=dict(outline=(cv2.approxPolyDP(p.astype(np.float32),1.1,True)[:,0]+[x0,y0]).round(1).tolist(),box=[x0,y0,x1-x0,y1-y0])
json.dump(out,open(D+'cells.json','w'));v=art.copy();v[m==0]=(v[m==0]*.35+165).astype(np.uint8);v[cover>0]=(v[cover>0]*.4+np.array([255,0,120])*.6).astype(np.uint8);cv2.imwrite('/tmp/tm.jpg',cv2.resize(cv2.cvtColor(v,cv2.COLOR_RGB2BGR),(1500,845),interpolation=cv2.INTER_AREA))
