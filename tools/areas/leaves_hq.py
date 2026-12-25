import cv2,numpy as np,json
im=cv2.imread('art.png');f=np.load('gl.npy');H,W=f.shape
m=np.isin(f,[0,1,2,3,5,6,7,8,9,10,12,15,17,18]).astype(np.uint8)
BB=json.load(open('hull.json')) if __import__('os').path.exists('hull.json') else {}
L=cv2.cvtColor((im/255).astype(np.float32),cv2.COLOR_BGR2LAB);YEL=((L[...,2]>38)&(L[...,1]<-3)&(L[...,0]>60)).astype(np.uint8)
for x0,y0,x1,y1 in((1840,0,2080,310),(2200,0,2290,90),(505,1270,655,1475)):m[y0:y1,x0:x1]|=YEL[y0:y1,x0:x1]
core=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)))
m=cv2.morphologyEx(core,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(9,9)))
inv=1-m;k,lb,st,_=cv2.connectedComponentsWithStats(inv,connectivity=4)
for i in range(1,k):
    if st[i,4]<2600:m[lb==i]=1
no=np.zeros((H,W),np.uint8)
for p in BB.values():
    for q in p:cv2.fillPoly(no,[np.array(q,np.int32)],1)
k,lb,st,_=cv2.connectedComponentsWithStats(m)
for i in range(1,k):
    if st[i,4]<330 or st[i,2]<14:m[lb==i]=0
np.save('tm.npy',m);v=im.copy();v[m==0]=(v[m==0]*.35+165).astype(np.uint8);cv2.imwrite('/tmp/tm.jpg',cv2.resize(v,(1900,1070),interpolation=cv2.INTER_AREA));print(cv2.connectedComponents(m)[0])
