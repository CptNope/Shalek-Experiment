import cv2,numpy as np,json
im=cv2.cvtColor(cv2.imread('art.png'),cv2.COLOR_BGR2RGB);L=cv2.cvtColor((im/255).astype(np.float32),cv2.COLOR_RGB2LAB)
def disc(cx,cy,r,name):
    N=256;H=128;ph=(np.arange(N)+.5)/N*2*np.pi;th=(np.arange(H)+.5)/H*np.pi;P,Tt=np.meshgrid(ph,th);x=-np.cos(P)*np.sin(Tt);y=np.cos(Tt);z=np.sin(P)*np.sin(Tt)
    c=im[cy-r-12:cy+r+12,cx-r-12:cx+r+12].copy();o=r+12;l=cv2.cvtColor((c/255).astype(np.float32),cv2.COLOR_RGB2LAB)
    yy,xx=np.mgrid[:2*o,:2*o];q=np.hypot(xx-o,yy-o)/r;sat=np.hypot(l[...,1],l[...,2])
    hi=((l[...,0]>np.median(l[q<.95][:,0])+7)&(l[...,1]<np.median(l[q<.95][:,1])*.8)&(q<1)).astype(np.uint8);hi=cv2.morphologyEx(hi,cv2.MORPH_OPEN,np.ones((3,3)))
    big=cv2.dilate(hi,np.ones((7,7)));body=cv2.inpaint(c,((big>0)|(q>.9)).astype(np.uint8),6,cv2.INPAINT_TELEA)
    s=.80*r;b=cv2.remap(body,(o+x*s).astype(np.float32),(o-y*s).astype(np.float32),cv2.INTER_LINEAR)
    a=np.maximum(cv2.GaussianBlur(hi.astype(np.float32),(0,0),.8),np.clip((q-.80)/.08,0,1));rgba=np.dstack([cv2.inpaint(c,((q>.985)).astype(np.uint8),5,cv2.INPAINT_TELEA),(a*255).astype(np.uint8)])
    g=cv2.remap(rgba,(o+x*r).astype(np.float32),(o-y*r).astype(np.float32),cv2.INTER_LINEAR);g[...,3][z<-.02]=0
    cv2.imwrite(f'{name}_body.png',cv2.cvtColor(b,cv2.COLOR_RGB2BGR));cv2.imwrite(f'{name}_shine.png',cv2.cvtColor(g,cv2.COLOR_RGBA2BGRA));return np.hstack([cv2.resize(c,(200,200)),cv2.resize(b,(400,200)),cv2.resize(g[...,:3],(400,200)),cv2.resize(np.dstack([g[...,3]]*3),(400,200))])
rows=[];out={}
for n,(x,y,r) in dict(ball1=(464,295,84),ball2=(1355,1204,72),ball3=(716,1525,82)).items():
    m=np.zeros(im.shape[:2],np.uint8);cv2.circle(m,(x,y),int(r*1.25),1,-1)
    g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);best=(1e9,0)
    s=L[...,2]>45 if n!='ball3' else (L[...,0]<62)&(L[...,1]>42)
    # sharpest circle: the biggest step in colour between just inside and just outside
    Lb=cv2.GaussianBlur(L,(0,0),1.2);a=np.linspace(0,2*np.pi,120,endpoint=False);bst=None
    for rr in range(r-10,r+9):
        for dx in range(-10,11,2):
            for dy in range(-10,11,2):
                X=x+dx;Y=y+dy;i=Lb[(Y+(rr-3)*np.sin(a)).astype(int),(X+(rr-3)*np.cos(a)).astype(int)];o=Lb[(Y+(rr+3)*np.sin(a)).astype(int),(X+(rr+3)*np.cos(a)).astype(int)];e=np.median(np.linalg.norm(i-o,axis=1))
                if bst is None or e>bst[0]:bst=(e,X,Y,rr)
    print(n,bst);out[n]=[int(v) for v in bst[1:]];rows.append(disc(*out[n],n))
for n,(x0,y0,x1,y1) in dict(purple1=(360,10,800,180),purple2=(2430,585,2790,745)).items():
    l=L[y0:y1,x0:x1];m=((l[...,1]>9)&(l[...,2]<4)).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((9,9)));k,lb,st,_=cv2.connectedComponentsWithStats(m);j=1+st[1:,4].argmax();m=(lb==j).astype(np.uint8)
    f=m.copy();ff=np.zeros((f.shape[0]+2,f.shape[1]+2),np.uint8);t=f.copy();cv2.floodFill(t,ff,(0,0),2);m[t==0]=1
    top=m.copy();sh=8;top[:-sh]&=m[sh:]  # the drawn side below is left to the real one
    top=cv2.morphologyEx(top,cv2.MORPH_OPEN,np.ones((5,5)));c=max(cv2.findContours(top,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float)
    g=np.array([np.convolve(np.r_[c[-7:,i],c[:,i],c[:7,i]],np.ones(15)/15,'valid') for i in(0,1)]).T;p=cv2.approxPolyDP(g.astype(np.float32),1.1,True)[:,0]+[x0,y0];print(n,len(p));out[n]=dict(outline=p.round(1).tolist(),box=[x0,y0,x1-x0,y1-y0]);v=im.copy();cv2.polylines(v,[p.astype(np.int32)],True,(255,255,0),2);rows.append(cv2.resize(v[y0:y1,x0:x1],(1400,int(1400*(y1-y0)/(x1-x0)))))
json.dump(out,open('cells.json','w'));cv2.imwrite('/tmp/cells.jpg',cv2.cvtColor(np.vstack(rows),cv2.COLOR_RGB2BGR))
