"""Fits a TRELLIS.2 model to its drawing, then paints the drawing back on.
python3 paint.py model.glb drawing.png out_prefix"""
import json,os,sys,cv2,numpy as np,trimesh
from numba import njit
from scipy.optimize import minimize
from PIL import Image
src,draw,out=sys.argv[1:4];TS=2048
g=trimesh.load(src).to_geometry();V=np.array(g.vertices,float);F=np.array(g.faces);UV=np.array(g.visual.uv);N=np.array(g.vertex_normals)
tex=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((TS,TS),Image.LANCZOS)).astype(np.float32)
# TRELLIS.2 often returns drawings far too dark. The detail is still there, so lift it first.
raw_mean=float(tex.mean());used=tex.reshape(-1,3);murky=np.percentile(used.max(1),75)<120
if murky:
    top=np.percentile(used.max(1),99.3);tex=np.clip(tex/max(top,8),0,1)**.5*235
V-=(V.max(0)+V.min(0))/2;V/=np.ptp(V[:,1])
@njit(cache=True)
def raster(P,Z,F,w,h):
    zb=np.full((h,w),-1e9);fi=np.full((h,w),-1);ba=np.zeros((h,w,2))
    for k in range(len(F)):
        a,b,c=F[k];x0,y0=P[a];x1,y1=P[b];x2,y2=P[c]
        d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        if abs(d)<1e-12:continue
        for y in range(max(0,int(min(y0,y1,y2)-.5)),min(h-1,int(max(y0,y1,y2)+.5))+1):
            for x in range(max(0,int(min(x0,x1,x2)-.5)),min(w-1,int(max(x0,x1,x2)+.5))+1):
                px=x+.5;py=y+.5;u=((y1-y2)*(px-x2)+(x2-x1)*(py-y2))/d;v=((y2-y0)*(px-x2)+(x0-x2)*(py-y2))/d
                if u<-1e-6 or v<-1e-6 or u+v>1+1e-6:continue
                z=u*Z[a]+v*Z[b]+(1-u-v)*Z[c]
                if z>zb[y,x]:zb[y,x]=z;fi[y,x]=k;ba[y,x,0]=u;ba[y,x,1]=v
    return zb,fi,ba
def cam(p):
    az,el,s,tx,ty=p[:5];ca,sa,ce,se=np.cos(az),np.sin(az),np.cos(el),np.sin(el)
    R=np.array([[ca,0,sa],[0,1,0],[-sa,0,ca]]);E=np.array([[1,0,0],[0,ce,-se],[0,se,ce]]);c_,s_=(np.cos(p[5]),np.sin(p[5])) if len(p)>5 else (1,0);return np.array([[c_,-s_,0],[s_,c_,0],[0,0,1]])@E@R
def project(p,X,scale=1):
    q=X@cam(p).T;return np.stack([(q[:,0]*p[2]+p[3])*scale,(-q[:,1]*p[2]+p[4])*scale],1),q[:,2]
im=np.array(Image.open(draw).convert('RGBA'));H0,W0=im.shape[:2]
pad=60;im=np.pad(im,((pad,pad),(pad,pad),(0,0)));H,W=im.shape[:2]
vc=np.zeros((len(V),3),np.float32);vc[:]=tex[np.clip(((1-UV[:,1]%1)*TS).astype(int),0,TS-1),np.clip((UV[:,0]%1*TS).astype(int),0,TS-1)]
fc=vc[F].mean(1)
q=.4;sw,sh=int(W*q),int(H*q);am=cv2.resize(im[...,3],(sw,sh),interpolation=cv2.INTER_AREA)>128;ai=cv2.GaussianBlur(cv2.resize(im[...,:3],(sw,sh),interpolation=cv2.INTER_AREA).astype(np.float32),(0,0),3)
ys,xs=np.where(im[...,3]>128);cx,cy,hh=(xs.min()+xs.max())/2,(ys.min()+ys.max())/2,ys.max()-ys.min()
def loss(p):
    P,Z=project(p,V,q);zb,fi,ba=raster(P,Z,F,sw,sh);m=fi>=0
    c=np.zeros((sh,sw,3),np.float32);c[m]=fc[fi[m]];c=cv2.GaussianBlur(c,(0,0),3)
    both=m&am;iou=both.sum()/max(1,(m|am).sum());return 1-iou+.9*np.abs(c[both]-ai[both]).mean()/255
def refine(p0,step,n):
    p0=np.array(p0,float);k=len(p0);return minimize(loss,p0,method='Nelder-Mead',options=dict(initial_simplex=np.vstack([p0]+[p0+np.eye(k)[i]*step[i] for i in range(k)]),maxiter=n,xatol=1e-3,fatol=1e-5))
tilt=os.environ.get('TILT') # a drawing that leans, such as a snowboarder: search the lean and the size too
if tilt:
    area=float(np.sqrt(am.sum()/q/q));S0=sorted((loss([a,e,hh*k,cx,cy,t]),a,e,hh*k,t) for a in np.radians([-50,-30,-10,10,30,50]) for e in (0,.25,.5) for k in (.7,.85,1) for t in np.radians([-25,-12,0,12,25]))[:5]
    r=min((refine([a,e,k,cx,cy,t],[.15,.1,-30,15,15,.1],320) for _,a,e,k,t in S0),key=lambda r:r.fun)
else:
    best=min((loss([a,e,hh,cx,cy]),a,e) for a in np.radians(np.arange(-60,61,10)) for e in (0,.12))
    r=refine([best[1],best[2],hh,cx,cy],[.15,.1,30,12,12],260)
p=r.x
P,Z=project(p,V,q);m=raster(P,Z,F,sw,sh)[1]>=0
print('angle',np.degrees(p[:2]).round(1),*(['lean',np.degrees(p[5]).round(1)] if tilt else []),'loss',round(r.fun,4),'overlap',round((m&am).sum()/(m|am).sum(),4))
# bring features into line with a smooth warp
S=2;w2,h2=W*S,H*S;P,Z=project(p,V,S);zb,fi,ba=raster(P,Z,F,w2,h2);m=fi>=0
def attr(A,fi,ba):
    t=F[fi];return A[t[...,0]]*ba[...,:1]+A[t[...,1]]*ba[...,1:2]+A[t[...,2]]*(1-ba.sum(-1,keepdims=True))
uv=attr(UV,fi,ba);bg=np.array([120,150,178],np.float32)
def look(T,uv):return cv2.remap(T,(uv[...,0]%1*TS-.5).astype(np.float32),((1-uv[...,1]%1)*TS-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
R=np.where(m[...,None],look(tex,uv),bg)
big=cv2.resize(im,(w2,h2),interpolation=cv2.INTER_CUBIC);al=big[...,3:]/255.;I=big[...,:3]*al+bg*(1-al)
# extend the drawing past its outline so no background is picked up
solid=cv2.erode((big[...,3]>245).astype(np.uint8),np.ones((5,5),np.uint8));dist,lab=cv2.distanceTransformWithLabels(1-solid,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)
yy,xx=np.where(solid>0);lut=np.zeros((lab.max()+1,2),int);lut[lab[yy,xx]]=np.stack([yy,xx],1);near=lut[lab];ext=big[...,:3][near[...,0],near[...,1]].astype(np.float32)
# Face landmarks on the drawing and on the model say where the eyes, nose and mouth belong.
def finder():
    import threading,http.server,functools,base64,io,os
    from playwright.sync_api import sync_playwright
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(*a):pass
    home=os.environ.get('POSE',os.path.dirname(os.path.abspath(__file__)))
    srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Quiet,directory=home));threading.Thread(target=srv.serve_forever,daemon=True).start()
    pw=sync_playwright().start();b=pw.chromium.launch(executable_path=os.environ.get('CHROME','/usr/bin/google-chrome'),args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=b.new_page();pg.goto(f'http://127.0.0.1:{srv.server_port}/face.html')
    def find(x,box):
        x0,y0,x1,y1=box;c=Image.fromarray(x[y0:y1,x0:x1].clip(0,255).astype(np.uint8)).resize((720,int(720*(y1-y0)/(x1-x0))),Image.LANCZOS);bf=io.BytesIO();c.save(bf,'PNG')
        l=pg.evaluate('s=>run(s)','data:image/png;base64,'+base64.b64encode(bf.getvalue()).decode());return None if not l else np.array(l)[:468,:2]*[x1-x0,y1-y0]+[x0,y0]
    def close():b.close();pw.stop();srv.shutdown()
    return find,close
find,shut=finder();hr=int(hh*S*float(os.environ.get('HEAD','.2')));top_=int(ys.min()*S);cols=np.where(big[top_:top_+int(hr*.5),:,3].max(0)>128)[0];hc=int(np.median(cols))
def boxes():
    for q in(1.15,.95,1.45,1.9):
        a=int(hr*q);yield max(0,hc-int(a*.62)),max(0,top_-a//10),min(w2,hc+int(a*.62)),min(h2,top_+a)
fd=next((l for l in (find(big[...,:3]*al+235*(1-al),bx) for bx in boxes()) if l is not None),None)
# Centres of the eyes and the mouth. How far they are open is left to the drawing.
mids=lambda l:np.vstack([l,(l[159]+l[145])/2,(l[386]+l[374])/2,(l[0]+l[17])/2])
if fd is not None:fd=mids(fd)
HEADF=(fd[152][1]/S-ys.min())/hh+.012 if fd is not None else .19;print('head is',round(float(HEADF),3),'of the height')
# every texel: where is it, which way does it face, can the drawing see it
Pt=np.stack([UV[:,0]%1*TS,(1-UV[:,1]%1)*TS],1);_,tf,tb=raster(Pt,np.zeros(len(V)),np.where((np.ptp(UV[F]%1,axis=1).max(1)>.5)[:,None],0,F),TS,TS);tm=tf>=0
X=attr(V,tf,tb);nn=attr(N,tf,tb);nn/=np.linalg.norm(nn,axis=-1,keepdims=True)+1e-9
q2,tz=project(p,X.reshape(-1,3),S);q2=q2.reshape(TS,TS,2).astype(np.float32);tz=tz.reshape(TS,TS)
face=(nn@cam(p).T)[...,2];zz=cv2.dilate(np.where(m,zb,-9).astype(np.float32),np.ones((3,3)))
seen=cv2.remap(zz,q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_NEAREST)-tz<.012
edge=cv2.remap(cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5),q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_LINEAR)
ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1)) # also works with a > b
near_=cv2.remap(zz,q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_NEAREST)-tz<.05;onhead=X[...,1]>.5-HEADF
# On the head the drawing wins almost everywhere, even in the shadow of glasses or a moustache.
w=(np.where(onhead,ss(-.05,.16,face)*near_,ss(.22,.55,face)*seen)*ss(2,9,edge)*tm).astype(np.float32);w=np.minimum(w,cv2.GaussianBlur(w,(0,0),2.5)*1.0)
Lab=lambda x:cv2.cvtColor((x/255).astype(np.float32),cv2.COLOR_RGB2LAB)
A=Lab(tex);Y=X[...,1].astype(np.float32);body=Y<.5-HEADF;rng=np.random.default_rng(1);pick=rng.choice(np.flatnonzero(tm),60000)
# Group the model's colours by shade and by height, so a dark shirt is not confused with dark hair.
feat=np.dstack([A[...,0],A[...,1]*1.5,A[...,2]*1.5,Y*110]).astype(np.float32);K=26
_,_,C=cv2.kmeans(feat.reshape(-1,4)[pick],K,None,(3,60,.1),4,cv2.KMEANS_PP_CENTERS)
idx=np.zeros((TS,TS),int);wt=np.zeros((TS,TS,3),np.float32);ids=np.zeros((TS,TS,3),int)
for r0 in range(0,TS,256):
    D2=((feat[r0:r0+256,:,None,:]-C)**2).sum(-1);o=np.argpartition(D2,3,-1)[...,:3];v=np.take_along_axis(D2,o,-1);ids[r0:r0+256]=o;wt[r0:r0+256]=np.exp(-(v-v.min(-1,keepdims=True))/90);idx[r0:r0+256]=D2.argmin(-1)
wt/=wt.sum(-1,keepdims=True)
def recolour(B,good):
    """Move each colour group to what the drawing shows there, keeping the model's own soft detail."""
    tgt=np.zeros((K,3),np.float32);have=np.zeros(K,bool);cen=np.zeros((K,3),np.float32)
    for k in range(K):
        s=(idx==k);cen[k]=np.median(A[s&tm],0) if (s&tm).any() else 0
        t=s&good
        if t.sum()>400:
            smp=B[t];smp=smp[rng.choice(len(smp),min(len(smp),4000))].astype(np.float32)
            _,l,cc=cv2.kmeans(smp,min(3,len(smp)),None,(3,20,.5),2,cv2.KMEANS_PP_CENTERS);tgt[k]=cc[np.bincount(l.ravel()).argmax()];have[k]=True
    for k in np.flatnonzero(~have):
        j=np.flatnonzero(have);tgt[k]=tgt[j[((C[j]-C[k])**2).sum(1).argmin()]]
    dev=np.clip((A-(wt[...,None]*cen[ids]).sum(2))*np.array([.45,.3,.3]),-9,9)
    return np.clip(cv2.cvtColor(((wt[...,None]*tgt[ids]).sum(2)+dev).astype(np.float32),cv2.COLOR_LAB2RGB)*255,0,255)
nr=attr(N,fi,ba);nr/=np.linalg.norm(nr,axis=-1,keepdims=True)+1e-9;nc_=nr@cam(p).T
def variants(cur):
    lit=.35+.65*np.clip(nc_@np.array([-.35,.45,.82]),0,1);skin=np.array([238,190,165.]);yield 'colour',np.where(m[...,None],look(cur.astype(np.float32),uv)*(.55+.45*lit[...,None]),235)
    raw=look(tex,uv);bx=next(boxes());y0,y1=bx[1],bx[3];part=raw[y0:y1][m[y0:y1]];lo_,hi_=np.percentile(part,[2,98]);yield 'stretched',np.where(m[...,None],(raw-lo_)/(hi_-lo_+1e-3)*220+20,235)
    yield 'clay',np.where(m[...,None],skin*lit[...,None],235)
    yield 'both',np.where(m[...,None],np.clip((raw-lo_)/(hi_-lo_+1e-3),.25,1)*skin*lit[...,None],235)
KEY=[33,133,362,263,1,2,98,327,61,291,70,105,107,336,334,300,152,168,6,234,454,58,288,10,46,276,197,195,4,148,377,0,1,2,3]
KEY=KEY[:-4]+[468,469,470]

pairs=os.environ.get('PAIRS') # hand-placed [model x,y, drawing x,y] points, for faces the finder misses
Image.fromarray(np.hstack([np.where(m[...,None],look(tex,uv),bg),I]).clip(0,255).astype(np.uint8)).save(out+'_match.jpg',quality=88)
def spread(a,b,size,hold):
    from scipy.interpolate import RBFInterpolator
    f_=RBFInterpolator(a,b-a,kernel='thin_plate_spline',smoothing=2);x0,y0=np.maximum(a.min(0)-size*.6,0).astype(int);x1,y1=np.minimum(a.max(0)+size*.6,[w2-1,h2-1]).astype(int)
    gx,gy=np.meshgrid(np.arange(x0,x1,3),np.arange(y0,y1,3));g_=f_(np.c_[gx.ravel(),gy.ravel()].astype(float)).reshape(gx.shape+(2,)).astype(np.float32);full=np.zeros((h2,w2,2),np.float32);full[y0:y1,x0:x1]=cv2.resize(g_,(x1-x0,y1-y0))
    hull=np.zeros((h2,w2),np.uint8);cv2.fillConvexPoly(hull,cv2.convexHull(a.astype(np.int32)),1);far=cv2.distanceTransform(1-hull,cv2.DIST_L2,5);return full,1-ss(size*.05,size*hold,far)
def face_warp(cur):
    if pairs:
        q_=np.array(json.loads(pairs),float);print('face: placed by hand misfit 0');return spread(q_[:,:2],q_[:,2:],np.ptp(q_[:,1]),.45)
    """Displacement field that carries each model landmark to the drawing's."""
    best=None
    for name,x in variants(cur):
        for bx in boxes():
            l=find(x,bx)
            if l is None:continue
            l=mids(l)
            A_=np.c_[l[KEY],np.ones(len(KEY))];M_,_,_,_=np.linalg.lstsq(A_,fd[KEY],rcond=None);size=np.ptp(fd[:,1]);res=np.linalg.norm(A_@M_-fd[KEY],axis=1).mean()/size*{'clay':1.3,'both':1.1,'colour':1.2}.get(name,1);shift=np.linalg.norm(l.mean(0)-fd.mean(0))/size;sc=np.ptp(l[:,1])/size
            score=res+.12*max(0,shift-.12)+.03*abs(np.log(sc))
            if shift<.27 and .55<sc<1.7 and (best is None or score<best[5]):best=(res,name,l,shift,sc,score)
            break
    if best is None:print('face: not found on the model');return None
    res,name,l,shift,sc,_=best;print('face:',name,'misfit',round(res,3),'shift',round(shift,2),'scale',round(sc,2))
    from scipy.interpolate import RBFInterpolator
    f_=RBFInterpolator(l[KEY],(fd-l)[KEY],kernel='thin_plate_spline',smoothing=4);x0,y0=np.maximum(l.min(0)-size*.45,0).astype(int);x1,y1=np.minimum(l.max(0)+size*.45,[w2-1,h2-1]).astype(int)
    gx,gy=np.meshgrid(np.arange(x0,x1,3),np.arange(y0,y1,3));g_=f_(np.c_[gx.ravel(),gy.ravel()].astype(float)).reshape(gx.shape+(2,)).astype(np.float32);full=np.zeros((h2,w2,2),np.float32);full[y0:y1,x0:x1]=cv2.resize(g_,(x1-x0,y1-y0))
    hull=np.zeros((h2,w2),np.uint8);cv2.fillConvexPoly(hull,cv2.convexHull(l.astype(np.int32)),1);far=cv2.distanceTransform(1-hull,cv2.DIST_L2,5);return full,1-ss(size*.02,size*.3,far)
dis=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);dis.setFinestScale(2);fl=np.zeros((h2,w2,2),np.float32);cur=tex
def prep(x):return cv2.GaussianBlur(cv2.cvtColor(x.clip(0,255).astype(np.uint8),cv2.COLOR_RGB2GRAY),(0,0),2)
for step_ in range(3):
    d=cv2.remap(fl,q2[...,0]-.5,q2[...,1]-.5,cv2.INTER_LINEAR);hit=cv2.remap(ext,q2[...,0]+d[...,0]-.5,q2[...,1]+d[...,1]-.5,cv2.INTER_LINEAR);B=Lab(hit)
    rest=recolour(B,w>.7)
    if step_==2:break
    R=np.where(m[...,None],look(rest.astype(np.float32),uv),bg);fl=dis.calc(prep(R),prep(I),None);fl=cv2.GaussianBlur(cv2.medianBlur(fl,5),(0,0),7);mag=np.linalg.norm(fl,axis=-1,keepdims=True);fl*=np.minimum(1,45/np.maximum(mag,1e-3));fl=fl.astype(np.float32)
    if fd is not None or pairs:
        fw=face_warp(rest)
        if fw:
            fl=(fl*(1-fw[1][...,None])+fw[0]*fw[1][...,None]).astype(np.float32)
    print('warp px',np.abs(fl[m]).mean().round(1))
shut()
off=np.linalg.norm((B-Lab(rest.astype(np.float32)))*np.array([.6,1.3,1.3]),axis=-1)
# Skip the wrong-garment test for people holding or standing with pets and props.
if not os.environ.get('TRUST'):w=np.where(body,w*(1-ss(14,26,cv2.GaussianBlur(off.astype(np.float32),(0,0),1.5))),w)
# What the drawing can't see borrows from painted surfaces: first the closest ones, and
# further round the back whichever painted patch is the shortest walk away over the body.
# Walking up or down costs more than walking round, and so does crossing a crease, so a
# trouser side colours the trouser back and a cat doesn't colour the jacket behind it.
from scipy.spatial import cKDTree
print('own colours',round(raw_mean),'lifted' if murky else 'usable')
# Keep what seams.py needs: the lined-up drawing, how far to trust it, and where the face is.
fz=np.zeros((TS,TS),np.float32)
if fd is not None:
    hull_=np.zeros((h2,w2),np.uint8);cv2.fillConvexPoly(hull_,cv2.convexHull(fd[:468].astype(np.int32)),1);fz=cv2.remap(hull_.astype(np.float32),q2[...,0]+d[...,0]-.5,q2[...,1]+d[...,1]-.5,cv2.INTER_LINEAR)*(onhead&near_)
np.savez(out+'_state.npz',hit=hit.clip(0,255).astype(np.uint8),w=(w*255).astype(np.uint8),fz=(fz*255).astype(np.uint8),face=(face*127).astype(np.int8),HEADF=float(HEADF))
if os.environ.get('STATE'):sys.exit()
solidw=(w>.75).ravel();src_=np.flatnonzero(solidw);src_=rng.choice(src_,min(len(src_),140000),replace=False);half=np.zeros((TS,TS),bool);half[::2,::2]=True;want=np.flatnonzero((half&tm&(w<.98)).ravel())
def borrow(f_,k):
    d_,i_=cKDTree(f_[0]).query(f_[1],k=k,workers=-1);c_=hit.reshape(-1,3)[src_][i_];o_=np.argsort(c_.mean(-1),1);return d_[:,0],np.take_along_axis(c_,o_[:,k//2-1:k//2+2,None],1).mean(1)
XF,NF,AF=X.reshape(-1,3),nn.reshape(-1,3),A.reshape(-1,3)
g1=lambda q:np.c_[XF[q],NF[q]*.03]
def walk(plain):
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import dijkstra
    _,at,back=np.unique(np.round(V,5),axis=0,return_index=True,return_inverse=True);back=back.ravel();P=V[at].astype(float);Q=N[at].astype(float);F_=back[F]
    e=np.unique(np.sort(np.r_[F_[:,[0,1]],F_[:,[1,2]],F_[:,[2,0]]],1),axis=0);e=e[e[:,0]!=e[:,1]];D_=P[e[:,1]]-P[e[:,0]];L=np.linalg.norm(D_*[1,2.5,1],axis=1)
    crease=np.maximum(0,-((Q[e[:,1]]-Q[e[:,0]])*D_).sum(1)/np.maximum(np.linalg.norm(D_,axis=1),1e-6));L=L*(1+5*crease)+1e-6
    n=len(P);W_=coo_matrix((np.r_[L,L],(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr()
    d_,c_=borrow((g1(src_),np.c_[P,Q*.03]),9);seeds=np.flatnonzero(d_<.006)
    # Skin and outlines set off with a handicap, so a bare arm doesn't colour the back of a shirt.
    LC=Lab(c_[seeds][None].astype(np.float32))[0].astype(float);near=cKDTree(P[seeds]).query(P[seeds],k=60)[1];late=.09*ss(10,25,np.linalg.norm(LC-np.median(LC[near],1),axis=1))
    if fd is not None:
        q_=fd[[50,280,4,9,151]].round().astype(int);sk=np.median(Lab(ext[q_[:,1],q_[:,0]][None].astype(np.float32))[0],0);late+=.08*ss(16,9,np.linalg.norm((LC-sk)*[.35,1,1],axis=1))*(P[seeds,1]<.5-HEADF)
    top=coo_matrix((np.maximum(late,1e-6),(np.full(len(seeds),n),seeds)),(n+1,n+1));W1=W_.tocoo();W1=(coo_matrix((W1.data,(W1.row,W1.col)),(n+1,n+1))+top).tocsr()
    far_,pre=dijkstra(W1,indices=n,return_predecessors=True);far_=far_[:n];from_=np.arange(n);is_=np.zeros(n+1,bool)
    for v_ in np.argsort(far_):
        if np.isfinite(far_[v_]) and pre[v_]!=n:from_[v_]=from_[pre[v_]]
    ok=np.isfinite(far_);C=c_.copy();C[ok]=c_[from_[ok]]
    one=coo_matrix((np.ones(2*len(e)),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr();loose=~np.isin(np.arange(n),seeds)
    for _ in range(12): # smooth inside a colour, not across two
        a_,b_=e[:,0],e[:,1];s_=np.exp(-(np.linalg.norm(C[a_]-C[b_],axis=1)/28)**2)+.02;K=coo_matrix((np.r_[s_,s_],(np.r_[a_,b_],np.r_[b_,a_])),(n,n)).tocsr();t=np.asarray(K.sum(1)).ravel()+1;C=np.where(loose[:,None],(K@C+C)/t[:,None],C)
    dd,ii=cKDTree(np.c_[P,Q*.02]).query(np.c_[XF[want],NF[want]*.02],k=4,workers=-1);ww=1/(dd+1e-4)**2;ww/=ww.sum(1,keepdims=True);r_=(C[ii]*ww[...,None]).sum(1);bad=~np.isfinite(far_)[ii[:,0]];r_[bad]=plain[bad];return r_
d1,c1=borrow((g1(src_),g1(want)),15);c2=walk(c1);t_=ss(.02,.05,d1)[:,None];mix=c1*(1-t_)+c2*t_
if fd is not None: # behind the ears it is hair, unless the drawing shows otherwise
    q_=np.flatnonzero(solidw&onhead.ravel()&(XF[:,1]>.5-HEADF*.3));hair=np.median(hit.reshape(-1,3)[q_],0) if len(q_)>500 else None
    front=XF[np.flatnonzero(solidw&onhead.ravel()&(XF[:,1]<.5-HEADF*.45))];ear=np.percentile(front[:,2],12) if len(front) else 0
    if hair is not None:
        P_=XF[want];b_=ss(ear+.012,ear-.012,P_[:,2])*ss(.5-HEADF*.86,.5-HEADF*.74,P_[:,1])*(np.hypot(P_[:,0]-np.median(front[:,0]),P_[:,2]-ear)<HEADF*.75)*ss(.012,.035,d1);mix=mix*(1-b_[:,None])+hair*b_[:,None]
G=TS//2;k_=(want//TS//2)*G+(want%TS)//2;fill=np.zeros((G*G,3),np.float32);fill[k_]=mix;gap=np.ones(G*G,np.uint8);gap[k_]=0;_,lb=cv2.distanceTransformWithLabels(gap.reshape(G,G),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);lut=np.zeros(lb.max()+1,int);lut[lb.ravel()[k_]]=k_;fill=fill[lut[lb.ravel()]].reshape(G,G,3)
rest=np.repeat(np.repeat(fill,2,0),2,1)
T=rest*(1-w[...,None])+hit*w[...,None]
_,lb=cv2.distanceTransformWithLabels((~tm).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);yy,xx=np.where(tm);lut=np.zeros((lb.max()+1,2),int);lut[lb[yy,xx]]=np.stack([yy,xx],1);T=T[lut[lb][...,0],lut[lb][...,1]]
Image.fromarray(T.clip(0,255).astype(np.uint8)).save(out+'_tex.png')
np.savez(out+'_fit.npz',p=p,V=V,F=F,UV=UV,N=N)
def shot(T,az,el=0,s=900):
    qq=[az,el,s*.92,s*.3,s*.5];P,Z=project(qq,V);zb,fi,ba=raster(P,Z,F,int(s*.6),s);m=fi>=0;c=look(T.astype(np.float32),attr(UV,fi,ba));n=attr(N,fi,ba);n/=np.linalg.norm(n,axis=-1,keepdims=True)+1e-9
    L=.86+.16*np.clip(n@np.array([-.3,.6,.7]),0,1);return np.where(m[...,None],c*L[...,None],250).clip(0,255).astype(np.uint8)
a=p[0];row=lambda T:np.hstack([shot(T,x) for x in(a,a+.6,a-.7,a+1.6,a+3.1)])
z=lambda T:shot(T,a,0,2600)[100:760,430:1130]
Image.fromarray(np.vstack([row(tex),row(T)])).save(out+'_views.jpg',quality=90)
i2=I[int(pad*S):int(pad*S)+340,int(pad*S)+120:int(pad*S)+480];i2=cv2.resize(i2.astype(np.uint8),(700,660),interpolation=cv2.INTER_CUBIC)
Image.fromarray(np.hstack([i2,z(tex),z(T)])).save(out+'_face.jpg',quality=92)
