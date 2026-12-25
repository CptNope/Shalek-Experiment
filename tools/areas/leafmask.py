"""leafmask.py : which pixels of a drawing are leaves"""
import numpy as np,cv2
def leaves(lab,solid,cover,L=74,vivid=56,least=700,skip=(),only=None):
    l,a,b=lab[...,0],lab[...,1],lab[...,2];C=np.hypot(a,b);m=(((a<-6)&(l<L)&(b>12))|((a<-9)&(C>vivid))).astype(np.uint8);m[solid]=0;m[cover>0]=0
    for q in skip:cv2.fillPoly(m,[np.array(q,np.int32)],0)
    if only:k=np.zeros_like(m);[cv2.fillPoly(k,[np.array(q,np.int32)],1) for q in only];m&=k
    m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5)));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(2,(9,9)));k,q,st,_=cv2.connectedComponentsWithStats(1-m,connectivity=4)
    for i in range(1,k):
        if st[i,4]<1600:m[q==i]=1
    m[solid]=0;k,q,st,_=cv2.connectedComponentsWithStats(m)
    for i in range(1,k):
        if st[i,4]<least:m[q==i]=0
    return m
