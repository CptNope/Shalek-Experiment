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
import os,json
SK=[float(v) for v in os.environ.get('SKIN','').split(',') if v]
isskin=(lambda l:(l[:,0]>SK[0]-36)&(l[:,0]<SK[0]+22)&(np.abs(l[:,1]-SK[1])<11)&(np.abs(l[:,2]-SK[2])<13)) if SK else (lambda l:(l[:,0]>58)&(l[:,1]>6)&(l[:,1]<34)&(l[:,2]>8))
P=B['V'].copy()
NK=[float(v) for v in os.environ.get('NECK','').split(',') if v] # where the drawing says the neck is: x, half width, highest and lowest y
Tb0=Image.open(bp+'_tex.png').convert('RGB')
if os.environ.get('CAPPED') and NK: # a neck modelled with something dark over its top: paint that skin colour, this many drawing pixels down
    f=B['F'];q=((np.abs(bx-NK[0])<NK[1]*1.6)&(by<NK[2]+float(os.environ['CAPPED'])))[f].all(1);t_=np.array(Tb0);n_=len(t_);c=tuple(int(v*255) for v in cv2.cvtColor(np.float32([[SK]]),cv2.COLOR_LAB2RGB)[0,0]);uv=B['UV'][f[q]]%1;uv=uv[np.ptp(uv,axis=1).max(1)<.5];t_=np.ascontiguousarray(t_)
    for u in (np.stack([uv[...,0],1-uv[...,1]],2)*n_).astype(np.int32):cv2.fillConvexPoly(t_,u,c);cv2.polylines(t_,[u],True,c,3)
    Tb0=Image.fromarray(t_);Bm=np.asarray(Tb0.resize((1024,1024),Image.BOX)).astype(np.float32)/255;print('cap painted',int(q.sum()))
sf=B['F'][isskin(paint(B,Bm))];cand=np.zeros(len(P),bool);cand[np.unique(sf)]=True
if NK:cand&=(np.abs(bx-NK[0])<NK[1])&(by>NK[2])&(by<NK[3])
if NK: # nothing of the body's neck may stand in front of the chin
    v_=np.zeros(len(P),bool);v_[np.unique(sf)]=True;tall=v_&(np.abs(bx-NK[0])<NK[1]*1.5)&(by<NK[2]);B={k:B[k] for k in B.files};B['F']=B['F'][~tall[B['F']].any(1)];print('neck shortened by',int(tall.sum()));sf=B['F'][isskin(paint(B,Bm))]
if cand.sum()<60:cand=(np.abs(bx-NK[0])<NK[1])&(by>NK[2])&(by<NK[3]) if NK else (P[:,1]>P[:,1].max()-.03)
hi_=np.percentile(P[cand][:,1],99);sl=cand&(P[:,1]>hi_-.02);c0=np.median(P[sl],0);sl&=np.hypot(P[:,0]-c0[0],P[:,2]-c0[2])<.075
near=(np.hypot(P[:,0]-c0[0],P[:,2]-c0[2])<.07);ntop=P[sl][:,1].max();near&=P[:,1]<ntop+.004;q_=near&(P[:,1]>ntop-.012);axis=(P[q_].max(0)+P[q_].min(0))/2;wide=np.ptp(P[q_],axis=0)
def place(zc):
    zz=hz*r+zc;u=((hx-bpl[3])*bpl[0]+bpl[1])/R;v=((hy-bpl[4])*bpl[0]+bpl[2])/R;w=1-kb*zz;return np.stack([(u-txb)/sb*w,(tyb-v)/sb*w,zz],1)@Mb
lab=paint(H,hmap);skin=isskin(lab);zc=0.;f_=np.ptp(by)/776
# line up the two throats: over the neck both have a front, seen from the drawing's side
def front(x,y,z,k):
    m=np.full((420,420),-9.)
    for a,b,c in zip(x[k].astype(int),y[k].astype(int),z[k]):
        if 0<=a<420 and 0<=b<420:m[b:b+2,a:a+2]=np.maximum(m[b:b+2,a:a+2],c)
    return m
sv=np.zeros(len(hx),bool);sv[np.unique(H['F'][skin])]=True;bl=paint(B,Bm);bs=np.zeros(len(bx),bool);bs[np.unique(B['F'][isskin(bl)])]=True
ny=np.median(by[near&(P[:,1]>ntop-.012)]);nx=np.median(bx[near&(P[:,1]>ntop-.012)]);fh,fb=front(hx,hy,hz,sv),front(bx,by,bz,bs&near);yy,xx=np.mgrid[:420,:420];k=(fh>-8)&(fb>-8)&(yy>ny+6*f_)&(yy<ny+26*f_)&(np.abs(xx-nx)<16*f_);print('throat',int(k.sum()));k=k if k.sum()>25 else (fh>-8)&(fb>-8)&(yy>ny)&(yy<ny+45*f_)&(np.abs(xx-nx)<30*f_);
if k.sum()<25:
    al_=np.ones(len(hx),bool);fh,fb=front(hx,hy,hz,al_),front(bx,by,bz,near);k=(fh>-8)&(fb>-8)&(yy>ny)&(yy<ny+30*f_)&(np.abs(xx-nx)<14*f_)
if k.sum()<5:k=(fh>-8)&(fb>-8)
d=(fb-fh*r)[k];zc=float(np.median(d))+float(shift[2])
# settle it on the necks alone, just under the chin: same front, same height
def ring(Q,ok):
    k=ok&(Q[:,1]<ntop-.008)&(Q[:,1]>ntop-.04)&(np.abs(Q[:,0]-axis[0])<.035)&(np.abs(Q[:,2]-axis[2])<.085)
    if k.sum()<25:return None
    q=Q[k];d=q[:,2];return np.median(q[d>=np.percentile(d,88)],0)
bsk=np.zeros(len(P),bool);bsk[np.unique(sf)]=True;rb=ring(P,bsk);rb=ring(P,np.ones(len(P),bool)) if rb is None else rb
chin_=sv&(hy<NK[2]-1)&(hy>NK[2]-NK[1]*.45)&(np.abs(hx-np.median(hx[sv&(np.abs(hy-NK[2])<NK[1])]))<NK[1]*1.2) if NK else sv&False;ahead=float(os.environ.get('AHEAD','.036'))*r/.28
if rb is not None and chin_.sum()>25:
    old=zc
    for _ in range(8): # the chin's front stands a little before the throat, as on anyone
        Q=place(zc)[chin_];zc+=.8*float(rb[2]+ahead-np.percentile(Q[:,2],97))/max(.5,Mb[2,2])
    zc+=float(shift[2])
print('chin set, moved',round(zc-old,3) if rb is not None and chin_.sum()>25 else 'no','| throat',None if rb is None else rb.round(3),'neck top',round(float(ntop),3),'axis',axis.round(3),'neck points',int(cand.sum()),'chin points',int(chin_.sum()))
HV=place(zc);HV[:,:2]+=shift[:2]
# a neck thicker than the collar it goes into is narrowed towards it, the chin left alone
bn=near&(P[:,1]>ntop-.03)&(P[:,1]<ntop-.004);g_=(HV[:,1]>ntop-.02)&(HV[:,1]<ntop+.012)&(np.hypot(HV[:,0]-axis[0],HV[:,2]-axis[2])<.12)&sv
if bn.sum()>40 and g_.sum()>60:
    b0,b1=np.percentile(P[bn],2,axis=0),np.percentile(P[bn],98,axis=0);h0,h1=np.percentile(HV[g_],2,axis=0),np.percentile(HV[g_],98,axis=0);bc,bh=(b0+b1)/2,(b1-b0)/2;hc_,hh=(h0+h1)/2,(h1-h0)/2;sm=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
    t_=sm((ntop+.04-HV[:,1])/.045)*sm((b1[2]+.012-HV[:,2])/.035)*(np.hypot(HV[:,0]-axis[0],HV[:,2]-axis[2])<.13);
    if os.environ.get('LONG'):t_=t_*sv
    for ax_ in(0,2):
        q_=np.minimum(1,bh[ax_]*1.03/hh[ax_]);HV[:,ax_]+=t_*((bc[ax_]+(HV[:,ax_]-hc_[ax_])*q_)-HV[:,ax_])
    print('neck widths head',(2*hh[[0,2]]).round(3),'body',(2*bh[[0,2]]).round(3))
HN=H['N']@Mh.T@Mb;c=HV[H['F']].mean(1);print('size',round(r,3),'throat match over',int(k.sum()),'px, spread',np.percentile(d-np.median(d),[10,90]).round(3),'neck top at',int(nx),int(ny))
rad=np.hypot(c[:,0]-axis[0],c[:,2]-axis[2]);HR=[float(v) for v in os.environ.get('HAIR','').split(',') if v];hair=np.linalg.norm((lab-np.array(HR))*[.6,1.2,1.2],axis=1)<float(os.environ.get('HAIRTOL','17')) if HR else ~skin
if skin.any() and HR:hair&=~skin|(np.linalg.norm((lab-np.array(HR))*[.6,1.2,1.2],axis=1)<np.linalg.norm((lab-np.array(SK))*[.6,1.2,1.2],axis=1))
if os.environ.get('LONG') and 'own' in H.files: # the model's own colours know its bare shoulders from its hair, whatever was painted there
    ow=paint(H,H['own'].astype(np.float32)/255);yf=H['V'][H['F']].mean(1)[:,1];face=skin&(c[:,1]>ntop+.03);crown=hair&(yf>np.percentile(yf,85))
    if face.sum()>200 and crown.sum()>200:
        a_,b_=np.median(ow[face],0),np.median(ow[crown],0);bare=np.linalg.norm(ow-a_,axis=1)<np.linalg.norm(ow-b_,axis=1);print('bare shoulders',int((bare&hair&(c[:,1]<ntop)).sum()));hair&=~bare
keep=(c[:,1]>ntop-np.where(c[:,2]<axis[2]-.01,.006,skirt))|(hair if os.environ.get('LONG') else np.zeros(len(hair),bool)) # one straight cut; only long hair goes on below it
CH=float(os.environ.get('CHIN','0'));fyd=hy[H['F']].mean(1);keep|=(fyd<CH)&(hz[H['F']].mean(1)*r+zc>-.2) # the chin stays, even when it dips below the collar
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
_,wi=np.unique(np.round(H['V'],5),axis=0,return_inverse=True);wi=wi.ravel();q=np.flatnonzero(keep);g_=wi[H['F'][q]];e1=np.r_[g_[:,0],g_[:,1]];e2=np.r_[g_[:,1],g_[:,2]];_,cc=connected_components(coo_matrix((np.ones(len(e1)),(e1,e2)),(wi.max()+1,)*2),directed=False);cc=cc[g_[:,0]];nn_=np.bincount(cc);hi=np.full(len(nn_),-9.);np.maximum.at(hi,cc,c[q][:,1]);keep[q[(hi[cc]<ntop+.004)&(nn_[cc]<.02*len(q))]]=False # rims and crumbs of the bust
bc_=P[B['F']].mean(1);loose=np.zeros(len(B['F']),bool)
if os.environ.get('LOOSE'): # small separate bits on the front that are better built by hand: x0,x1,y0,y1 in body heights
    q=[float(v) for v in os.environ['LOOSE'].split(',')];_,wi=np.unique(np.round(B['V'],5),axis=0,return_inverse=True);g_=wi.ravel()[B['F']];_,cb=connected_components(coo_matrix((np.ones(len(g_)*2),(np.r_[g_[:,0],g_[:,1]],np.r_[g_[:,1],g_[:,2]])),(g_.max()+1,)*2),directed=False);cb=cb[g_[:,0]];nb_=np.bincount(cb);inside=(bc_[:,0]>q[0])&(bc_[:,0]<q[1])&(bc_[:,1]>q[2])&(bc_[:,1]<q[3])&(bc_[:,2]>0);al2=np.bincount(cb,inside);loose=(al2[cb]>.9*nb_[cb])&(nb_[cb]<.06*len(cb));print('loose bits removed',int(loose.sum()))
bk=~loose&~(near[B['F']].all(1)&isskin(paint(B,Bm))&(bc_[:,1]>ntop-np.where(bc_[:,2]<axis[2]-.01,.003,.018)));print('head keeps',int(keep.sum()),'body keeps',int(bk.sum()))
# hair that would run through the shoulders or chest is laid on top of them
low=np.flatnonzero(HV[:,1]<ntop-.01);tb=cKDTree(P);dd,ii=tb.query(HV[low],k=6);n_=B['N'][ii].mean(1);n_/=np.linalg.norm(n_,axis=1,keepdims=True)+1e-9;away=((HV[low]-P[ii].mean(1))*n_).sum(1);gap=float(S_['gap']) if 'S_' in globals() else .009;push=np.where(dd[:,0]<.07,np.clip(gap-away,0,.07),0)[:,None]*n_;t=cKDTree(HV[low]);j=t.query(HV[low],k=40)[1];fade=np.clip((ntop-.01-HV[low][:,1])/.02,0,1)[:,None]
for _ in range(3):push=push[j].mean(1)
HV[low]+=push*fade;print('hair laid over the shoulders by up to',np.linalg.norm(push,axis=1).max().round(3))
Th,Tb=Image.open(hp+'_tex.png').convert('RGB'),Tb0;n=Th.width;T=Image.new('RGB',(2*n,2*n));T.paste(Th,(0,0));T.paste(Tb.resize((n,n)),(n,0));T.save(out+'_tex.png')
uh=H['UV']%1*.5+[0,.5];ub=B['UV']%1*.5+[.5,.5];ok=lambda z,f:f[np.ptp(z['UV'][f]%1,axis=1).max(1)<.5]
Fh=ok(H,H['F'][keep]);Fb=ok(B,B['F'][bk]);V=np.r_[HV,P];F=np.r_[Fh,Fb+len(HV)];UV=np.r_[uh,ub];N=np.r_[HN,B['N']];used=np.unique(F);m=np.full(len(V),-1);m[used]=np.arange(len(used));V,UV,N,F=V[used],UV[used],N[used],m[F]
part=np.r_[np.zeros(len(Fh)),np.ones(len(Fb))]
# animals: same size and place as drawn, upright, turned the way they were drawn, feet on the floor unless they sit on someone
floor=V[:,1].min();yaw=lambda M:np.arctan2(M[0,2],M[2,2])
for j,(pp,pl,zp,*mode) in enumerate(json.loads(os.environ.get('PETS','[]'))):
    Z=np.load(pp+'_mesh.npz');Mp,sp,txp,typ,kp=cam(Z);px_,py_,_=drawn(Z['V'],Mp,sp,txp,typ,kp,pl);r_=unit(sp,pl)/unit(sb,bpl)*(mode[1] if len(mode)>1 and mode[0]!='perch' else 1);q=yaw(Mp)-yaw(Mb);c,s_=np.cos(q),np.sin(q);Ry=np.array([[c,0,s_],[0,1,0],[-s_,0,c]]);W_=Z['V']@Ry.T*r_;NP=Z['N']@Ry.T
    ce=np.array([(px_.min()+px_.max())/2,(py_.min()+py_.max())/2]);w=1-kb*zp;pt=np.array([(((ce[0]-bpl[3])*bpl[0]+bpl[1])/R-txb)/sb*w,(tyb-((ce[1]-bpl[4])*bpl[0]+bpl[2])/R)/sb*w,zp])@Mb;W_+=pt-(W_.max(0)+W_.min(0))/2
    if mode and mode[0]=='perch': # sits on whatever shoulder is under this x,z, at this height
        W_*=mode[3]/np.ptp(W_[:,1]);W_-=(W_.max(0)+W_.min(0))/2;top_=P[(np.abs(P[:,0]-mode[1])<.03)&(np.abs(P[:,2]-mode[2])<.03)][:,1].max();W_+=np.array([mode[1],top_-W_[:,1].min()-.008+(mode[4] if len(mode)>4 else 0),mode[2]])
    elif not mode or not mode[0]:W_[:,1]+=floor-W_[:,1].min()
    elif isinstance(mode[0],list):W_+=np.array(mode[0])
    Tp=Image.open(pp+'_tex.png').convert('RGB').resize((n,n));T.paste(Tp,(j*n,n));Fp=ok(Z,Z['F']);_,wi=np.unique(np.round(Z['V'],5),axis=0,return_inverse=True);g_=wi.ravel()[Fp];_,cp=connected_components(coo_matrix((np.ones(len(g_)*2),(np.r_[g_[:,0],g_[:,1]],np.r_[g_[:,1],g_[:,2]])),(g_.max()+1,)*2),directed=False);cp=cp[g_[:,0]];ar=np.bincount(cp,np.linalg.norm(np.cross(Z['V'][Fp[:,1]]-Z['V'][Fp[:,0]],Z['V'][Fp[:,2]]-Z['V'][Fp[:,0]]),axis=1)/2);lo_=np.full((len(ar),3),9.);h_=-lo_;cen=Z['V'][Fp].mean(1);np.minimum.at(lo_,cp,cen);np.maximum.at(h_,cp,cen);thin=ar/(((h_-lo_)**2).sum(1)+1e-9)<.06;Fp=Fp[~thin[cp]];print('whiskers dropped',int(thin[cp].sum())) # loose whiskers read as scratches at this size
    F=np.r_[F,Fp+len(V)];V=np.r_[V,W_];N=np.r_[N,NP];UV=np.r_[UV,Z['UV']%1*.5+[j*.5,0]];part=np.r_[part,np.full(len(Fp),2+j)];print('animal',pp,'size',round(r_,3),W_.min(0).round(3),W_.max(0).round(3))
if part.max()>1:T.save(out+'_tex.png')
mid=(V.max(0)+V.min(0))/2;V=V-mid;t=np.ptp(V[:,1]);V/=t;az=np.arctan2(-Mb[0,2],Mb[0,0]);az=-az # paint.py turns the other way
np.savez(out+'_fit.npz',V=V,F=F,UV=UV,N=N,p=np.array([-np.arctan2(-Mb[0,2],Mb[0,0]),0,1,0,0]),part=part);print('joined',len(F),'triangles')
import subprocess;ns={'np':np};import os;HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();exec('from numba import njit\n'+src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns)
Ti=np.asarray(T).astype(np.float32);n=len(Ti);rows=[]
for zoom,oy in((800,0),(2100,.36)):
    row=[]
    for d in(28,0,-45,-90,180,90):
        a=np.radians(d);Hh,Ww=860,420;x=V[:,0]*np.cos(a)-V[:,2]*np.sin(a);zz=V[:,0]*np.sin(a)+V[:,2]*np.cos(a);_,f,b=ns['raster'](np.stack([x*zoom+Ww/2,Hh/2-(V[:,1]-oy)*zoom],1),zz,F,Ww,Hh);k=f>=0;t=F[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];q=(UV[t]*w).sum(1);nn=(N[t]*w).sum(1);im=np.full((Hh,Ww,3),(196,224,229),np.uint8);im[k]=(Ti[np.clip(((1-q[:,1])*n).astype(int),0,n-1),np.clip((q[:,0]*n).astype(int),0,n-1)]*(.88+.12*nn[:,1:2])).clip(0,255);row.append(im)
    rows.append(np.hstack(row))
Image.fromarray(np.vstack(rows)).save(out+'_views.jpg',quality=90)
