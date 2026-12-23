"""Sets a head on a body that was modelled without one. Both were fitted to the same drawing, so the drawing says how they line up.
join.py head_prefix body_prefix out_prefix head_place body_place [shift x,y,z] [skirt]
  *_place  scale,offsetx,offsety,cropx,cropy : how each input picture was cut from the original drawing
  shift    a last nudge of the head, in body heights
  skirt    how far below the top of the body's neck the head's own neck may reach, in body heights"""
import sys,cv2,numpy as np
from PIL import Image
from scipy.spatial import cKDTree
hp,bp,out=sys.argv[1:4];hpl,bpl=[np.array([float(x) for x in a.split(',')]) for a in sys.argv[4:6]];shift=np.array([float(v) for v in sys.argv[6].split(',')]) if len(sys.argv)>6 else np.zeros(3);skirt=float(sys.argv[7]) if len(sys.argv)>7 else .03
H,B=np.load(hp+'_mesh.npz'),np.load(bp+'_mesh.npz');R=1024.
def cam(z):c=z['cam'];return c[:9].reshape(3,3),c[9],c[10],c[11],c[12]
Mh,sh,txh,tyh,kh=cam(H);Mb,sb,txb,tyb,kb=cam(B)
def drawn(V,M,s,tx,ty,k,pl): # model -> original drawing pixels, and depth
    q=V@M.T;w=1/(1-k*q[:,2]);x=(q[:,0]*w*s+tx)*R;y=(ty-q[:,1]*w*s)*R;return (x-pl[1])/pl[0]+pl[3],(y-pl[2])/pl[0]+pl[4],q[:,2]
hx,hy,hz=drawn(H['V'],Mh,sh,txh,tyh,kh,hpl);bx,by,bz=drawn(B['V'],Mb,sb,txb,tyb,kb,bpl)
unit=lambda s,pl:s*R/pl[0] # drawing pixels per model unit
r=unit(sh,hpl)/unit(sb,bpl)
hmap=np.asarray(Image.open(hp+'_tex.png').convert('RGB').resize((1024,1024),Image.BOX)).astype(np.float32)/255
def paint(z,T):
    F=z['F'];uv=z['UV'][F].mean(1)%1;n=len(T);return cv2.cvtColor(T[np.clip(((1-uv[:,1])*n).astype(int),0,n-1),np.clip((uv[:,0]*n).astype(int),0,n-1)][None],cv2.COLOR_RGB2LAB)[0]
Bm=np.asarray(Image.open(bp+'_tex.png').convert('RGB').resize((1024,1024),Image.BOX)).astype(np.float32)/255
top=B['V'][:,1].max();P=B['V'].copy();nk=P[(P[:,1]>top-.03)&(np.abs(P[:,0])<.12)];cx=nk[:,0][nk[:,1]>nk[:,1].max()-.02];axis=np.array([np.median(cx),0,np.median(nk[:,2][nk[:,1]>nk[:,1].max()-.02])])
near=np.hypot(P[:,0]-axis[0],P[:,2]-axis[2])<.07;ntop=P[near][:,1].max();axis=(P[near&(P[:,1]>ntop-.012)].max(0)+P[near&(P[:,1]>ntop-.012)].min(0))/2;wide=np.ptp(P[near&(P[:,1]>ntop-.012)],axis=0)
def place(zc):
    zz=hz*r+zc;u=((hx-bpl[3])*bpl[0]+bpl[1])/R;v=((hy-bpl[4])*bpl[0]+bpl[2])/R;w=1-kb*zz;return np.stack([(u-txb)/sb*w,(tyb-v)/sb*w,zz],1)@Mb
lab=paint(H,hmap);skin=(lab[:,0]>58)&(lab[:,1]>6)&(lab[:,1]<34)&(lab[:,2]>8);zc=0.
# line up the two throats: over the neck both have a front, seen from the drawing's side
def front(x,y,z,k):
    m=np.full((420,420),-9.)
    for a,b,c in zip(x[k].astype(int),y[k].astype(int),z[k]):
        if 0<=a<420 and 0<=b<420:m[b:b+2,a:a+2]=np.maximum(m[b:b+2,a:a+2],c)
    return m
sv=np.zeros(len(hx),bool);sv[np.unique(H['F'][skin])]=True;bl=paint(B,Bm);bs=np.zeros(len(bx),bool);bs[np.unique(B['F'][(bl[:,0]>58)&(bl[:,1]>6)&(bl[:,1]<34)&(bl[:,2]>8)])]=True
ny=np.median(by[near&(P[:,1]>ntop-.012)]);nx=np.median(bx[near&(P[:,1]>ntop-.012)]);fh,fb=front(hx,hy,hz,sv),front(bx,by,bz,bs&near);yy,xx=np.mgrid[:420,:420];k=(fh>-8)&(fb>-8)&(yy>ny+6)&(yy<ny+26)&(np.abs(xx-nx)<16);d=(fb-fh*r)[k];zc=float(np.median(d))+float(shift[2])
HV=place(zc);HV[:,:2]+=shift[:2];HN=H['N']@Mh.T@Mb;c=HV[H['F']].mean(1);print('size',round(r,3),'throat match over',int(k.sum()),'px, spread',np.percentile(d-np.median(d),[10,90]).round(3),'neck top at',int(nx),int(ny))
rad=np.hypot(c[:,0]-axis[0],c[:,2]-axis[2]);keep=~(skin&(c[:,1]<ntop-skirt)&(rad<.2));keep&=~((c[:,1]<ntop-skirt)&(rad<.03)&(c[:,2]<axis[2]+.02)&(c[:,2]>axis[2]-.03));bk=np.ones(len(B['F']),bool);print('head keeps',int(keep.sum()),'body keeps',int(bk.sum()))
# hair that would run through the shoulders or chest is laid on top of them
low=np.flatnonzero(HV[:,1]<ntop-.01);tb=cKDTree(P);dd,ii=tb.query(HV[low],k=6);n_=B['N'][ii].mean(1);n_/=np.linalg.norm(n_,axis=1,keepdims=True)+1e-9;away=((HV[low]-P[ii].mean(1))*n_).sum(1);gap=float(S_['gap']) if 'S_' in globals() else .009;push=np.where(dd[:,0]<.07,np.clip(gap-away,0,.07),0)[:,None]*n_;t=cKDTree(HV[low]);j=t.query(HV[low],k=40)[1];fade=np.clip((ntop-.01-HV[low][:,1])/.02,0,1)[:,None]
for _ in range(3):push=push[j].mean(1)
HV[low]+=push*fade;print('hair laid over the shoulders by up to',np.linalg.norm(push,axis=1).max().round(3))
Th,Tb=[Image.open(p+'_tex.png').convert('RGB') for p in(hp,bp)];n=Th.width;T=Image.new('RGB',(2*n,2*n));T.paste(Th,(0,0));T.paste(Tb.resize((n,n)),(n,0));T.save(out+'_tex.png')
uh=H['UV']%1*.5+[0,.5];ub=B['UV']%1*.5+[.5,.5];ok=lambda z,f:f[np.ptp(z['UV'][f]%1,axis=1).max(1)<.5]
Fh=ok(H,H['F'][keep]);Fb=ok(B,B['F'][bk]);V=np.r_[HV,P];F=np.r_[Fh,Fb+len(HV)];UV=np.r_[uh,ub];N=np.r_[HN,B['N']];used=np.unique(F);m=np.full(len(V),-1);m[used]=np.arange(len(used));V,UV,N,F=V[used],UV[used],N[used],m[F]
mid=(V.max(0)+V.min(0))/2;V=V-mid;t=np.ptp(V[:,1]);V/=t;az=np.arctan2(-Mb[0,2],Mb[0,0]);az=-az # paint.py turns the other way
np.savez(out+'_fit.npz',V=V,F=F,UV=UV,N=N,p=np.array([-np.arctan2(-Mb[0,2],Mb[0,0]),0,1,0,0]),part=np.r_[np.zeros(len(Fh)),np.ones(len(Fb))]);print('joined',len(F),'triangles')
import subprocess;ns={'np':np};import os;HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();exec('from numba import njit\n'+src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns)
Ti=np.asarray(T).astype(np.float32);n=len(Ti);rows=[]
for zoom,oy in((800,0),(2100,.36)):
    row=[]
    for d in(28,0,-45,-90,180,90):
        a=np.radians(d);Hh,Ww=860,420;x=V[:,0]*np.cos(a)-V[:,2]*np.sin(a);zz=V[:,0]*np.sin(a)+V[:,2]*np.cos(a);_,f,b=ns['raster'](np.stack([x*zoom+Ww/2,Hh/2-(V[:,1]-oy)*zoom],1),zz,F,Ww,Hh);k=f>=0;t=F[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];q=(UV[t]*w).sum(1);nn=(N[t]*w).sum(1);im=np.full((Hh,Ww,3),(196,224,229),np.uint8);im[k]=(Ti[np.clip(((1-q[:,1])*n).astype(int),0,n-1),np.clip((q[:,0]*n).astype(int),0,n-1)]*(.88+.12*nn[:,1:2])).clip(0,255);row.append(im)
    rows.append(np.hstack(row))
Image.fromarray(np.vstack(rows)).save(out+'_views.jpg',quality=90)
