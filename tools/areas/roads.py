"""roads.py : lays the ground back where something stood on it: nearest ground colour first, then the roads that ran underneath"""
import numpy as np,cv2
def smooth(p,n=14):
    p=np.array(p,float);q=np.vstack([2*p[0]-p[1],p,2*p[-1]-p[-2]]);o=[]
    for i in range(1,len(q)-2):
        for t in np.arange(n)/n:a,b,c,d=q[i-1:i+3];o.append(.5*(2*b+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return np.array(o+[q[-2]])
def snap(p,w,paint,gone):
    """moves a hand-traced line onto the middle of the drawn road wherever both of its edges can be seen"""
    H,W=gone.shape;d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;n=np.stack([-d[:,1],d[:,0]],1);t=np.arange(-w-24,w+25);off=np.full(len(p),np.nan)
    for i in range(len(p)):
        q=np.round(p[i]+n[i]*t[:,None]).astype(int);ok=(q[:,0]>=0)&(q[:,0]<W)&(q[:,1]>=0)&(q[:,1]<H)
        if not ok.all():continue
        r=paint[q[:,1],q[:,0]]>0;g=gone[q[:,1],q[:,0]]>0;c=len(t)//2;k=np.where(r)[0]
        if not len(k):continue
        m=k[np.abs(k-c).argmin()];a=b=m
        while a>0 and r[a-1]:a-=1
        while b<len(t)-1 and r[b+1]:b+=1
        if a>1 and b<len(t)-2 and not g[max(0,a-3):b+4].any() and 1.5*w<b-a<2.5*w:off[i]=t[a]/2+t[b]/2
    k=np.where(~np.isnan(off))[0]
    if len(k)<3:return p
    o=np.interp(np.arange(len(p)),k,off[k]);o=np.convolve(np.pad(o,6,'edge'),np.ones(13)/13,'valid');return p+n*o[:,None]
def fill(c,hole):
    """every hole pixel takes the colour of the nearest pixel that is not one"""
    _,l=cv2.distanceTransformWithLabels(hole,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);y,x=np.where(hole==0);t=np.zeros((l.max()+1,3),np.uint8);t[l[y,x]]=c[y,x];return t[l]
def underlay(art,gone,paths,road,inside=None,shade=62,avoid=None):
    """paths: (points, half width). road(lab) says which pixels are road paint, so they are never smeared into the ground."""
    lab=cv2.cvtColor((art/255).astype(np.float32),cv2.COLOR_RGB2LAB);near=cv2.dilate(gone,np.ones((201,201)));r=cv2.dilate(road(lab).astype(np.uint8),np.ones((5,5)));dark=lab[...,0]<shade
    bad=(gone>0)|((r>0)|dark)&(near>0)
    if avoid is not None:bad|=cv2.dilate(avoid(lab).astype(np.uint8),np.ones((7,7)))>0
    u=cv2.medianBlur(cv2.medianBlur(fill(art,bad.astype(np.uint8)),41),41).copy()
    seen=cv2.morphologyEx(road(lab).astype(np.uint8),cv2.MORPH_CLOSE,np.ones((5,5)));P=[(snap(snap(smooth(p),w,seen,gone),w,seen,gone),w) for p,w in paths];line=lambda c,k,dy=0:[cv2.polylines(u,[np.round((p+[0,dy])*8).astype(np.int32)],False,c,max(1,int(round(2*w*k))),cv2.LINE_AA,3) for p,w in P]
    line((133,34,24),1.,3);line((231,133,54),.94);line((160,48,32),.70);line((186,70,51),.60,1);return u
