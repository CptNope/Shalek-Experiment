"""round_cells.py : a drawn ball becomes two pictures for a sphere: its body without the shine, and the shine alone"""
import cv2,numpy as np
def disc(im,cx,cy,r):
    N,H=256,128;ph=(np.arange(N)+.5)/N*2*np.pi;th=(np.arange(H)+.5)/H*np.pi;P,T=np.meshgrid(ph,th);x=-np.cos(P)*np.sin(T);y=np.cos(T);z=np.sin(P)*np.sin(T);o=r+12
    q=cv2.copyMakeBorder(im,o,o,o,o,cv2.BORDER_REPLICATE);c=q[cy:cy+2*o,cx:cx+2*o].copy();l=cv2.cvtColor((c/255).astype(np.float32),cv2.COLOR_RGB2LAB);yy,xx=np.mgrid[:2*o,:2*o];d=np.hypot(xx-o,yy-o)/r
    m=np.median(l[d<.95],0);hi=((l[...,0]>m[0]+7)&(l[...,1]<m[1]*.8)&(d<1)).astype(np.uint8);hi=cv2.morphologyEx(hi,cv2.MORPH_OPEN,np.ones((3,3)))
    body=cv2.inpaint(c,((cv2.dilate(hi,np.ones((7,7)))>0)|(d>.9)).astype(np.uint8),6,cv2.INPAINT_TELEA);s=.80*r;b=cv2.remap(body,(o+x*s).astype(np.float32),(o-y*s).astype(np.float32),cv2.INTER_LINEAR)
    a=np.maximum(cv2.GaussianBlur(hi.astype(np.float32),(0,0),.8),np.clip((d-.80)/.08,0,1));g=cv2.remap(np.dstack([cv2.inpaint(c,(d>.985).astype(np.uint8),5,cv2.INPAINT_TELEA),(a*255).astype(np.uint8)]),(o+x*r).astype(np.float32),(o-y*r).astype(np.float32),cv2.INTER_LINEAR);g[...,3][z<-.02]=0
    return cv2.cvtColor(b,cv2.COLOR_RGB2BGR),cv2.cvtColor(g,cv2.COLOR_RGBA2BGRA)
def circle(im,cx,cy,r,slack=10):
    """the sharpest circle near a guess"""
    L=cv2.GaussianBlur(cv2.cvtColor((im/255).astype(np.float32),cv2.COLOR_RGB2LAB),(0,0),1.2);a=np.linspace(0,2*np.pi,120,endpoint=False);H,W=L.shape[:2];best=None;at=lambda X,Y,q:L[np.clip(Y+q*np.sin(a),0,H-1).astype(int),np.clip(X+q*np.cos(a),0,W-1).astype(int)]
    for q in range(r-slack,r+slack):
        for X in range(cx-slack,cx+slack+1,2):
            for Y in range(cy-slack,cy+slack+1,2):
                e=np.median(np.linalg.norm(at(X,Y,q-3)-at(X,Y,q+3),axis=1))
                if best is None or e>best[0]:best=(e,X,Y,q)
    return best[1:]
def flat(im,box):
    """outline of a flat purple cell inside a box; the drawn side below it is left to the real one"""
    x0,y0,x1,y1=box;q=cv2.cvtColor((im[y0:y1,x0:x1]/255).astype(np.float32),cv2.COLOR_RGB2LAB);c=((q[...,1]>9)&(q[...,2]<5)).astype(np.uint8);c=cv2.morphologyEx(c,cv2.MORPH_CLOSE,np.ones((9,9)));k,l,st,_=cv2.connectedComponentsWithStats(c);c=(l==1+st[1:,4].argmax()).astype(np.uint8);t=c.copy();cv2.floodFill(t,np.zeros((t.shape[0]+2,t.shape[1]+2),np.uint8),(0,0),2);c[t==0]=1
    top=c.copy();top[:-8]&=c[8:];top=cv2.morphologyEx(top,cv2.MORPH_OPEN,np.ones((5,5)));p=max(cv2.findContours(top,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float);p=np.array([np.convolve(np.r_[p[-7:,i],p[:,i],p[:7,i]],np.ones(15)/15,'valid') for i in(0,1)]).T
    return dict(outline=(cv2.approxPolyDP(p.astype(np.float32),1.1,True)[:,0]+[x0,y0]).round(1).tolist(),box=[x0,y0,x1-x0,y1-y0])
