"""Paints one part (a head, a body, a pet) from several drawings of it.
multipaint.py model.glb out_prefix drawing.png:azimuth[:priority][:flip] ...
Azimuth is where the viewer stands, in degrees: 0 faces the model, 90 looks at its left side (viewer's right), 180 its back.
Each drawing is fitted to the shape, eased onto its outline, and every spot takes the drawing that sees it most squarely."""
import sys,os,cv2,numpy as np,trimesh
from PIL import Image
from scipy.spatial import cKDTree
from scipy.optimize import minimize
from numba import njit
HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();ns={'np':np,'njit':njit};exec(src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster']
glb,out=sys.argv[1:3];TS=int(os.environ.get('TS','2048'));R=1024
g=trimesh.load(glb).to_geometry();V=np.array(g.vertices,float);F=np.array(g.faces);UV=np.array(g.visual.uv)%1;N=np.array(g.vertex_normals);V-=(V.max(0)+V.min(0))/2;V/=np.ptp(V,axis=0).max()
def cam(a,e):
    ca,sa,ce,se=np.cos(a),np.sin(a),np.cos(e),np.sin(e);return np.array([[ca,0,-sa],[-sa*se,ce,-ca*se],[sa*ce,se,ca*ce]])
def see(M,k): # near things look bigger: k is how strongly
    q=V@M.T;z=1/(1-k*q[:,2]);return np.stack([q[:,0]*z,q[:,1]*z,q[:,2]],1)
@njit
def fillsil(P,F,n):
    im=np.zeros((n,n),np.uint8)
    for f in F:
        x0,y0=P[f[0]];x1,y1=P[f[1]];x2,y2=P[f[2]];d=(y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)
        im[min(n-1,max(0,int(y0))),min(n-1,max(0,int(x0)))]=1
        if abs(d)<1e-12:continue
        for y in range(max(0,int(min(y0,y1,y2))),min(n-1,int(max(y0,y1,y2)))+1):
            for x in range(max(0,int(min(x0,x1,x2))),min(n-1,int(max(x0,x1,x2)))+1):
                u=((y1-y2)*(x+.5-x2)+(x2-x1)*(y+.5-y2))/d;v=((y2-y0)*(x+.5-x2)+(x0-x2)*(y+.5-y2))/d
                if u>=0 and v>=0 and u+v<=1:im[y,x]=1
    return im
def sil(q,s,tx,ty,n):return fillsil(np.stack([(q[:,0]*s+tx)*n,(ty-q[:,1]*s)*n],1),F,n)
ok=np.ptp(UV[F],axis=1).max(1)<.5;px=np.stack([UV[:,0]*TS,(1-UV[:,1])*TS],1);_,fi,ba=raster(px,np.zeros(len(V)),F[ok],TS,TS);m=fi>=0;t=F[ok][fi[m]];w3=np.c_[ba[m],1-ba[m].sum(1)][...,None];X=(V[t]*w3).sum(1);Y=(N[t]*w3).sum(1);Y/=np.linalg.norm(Y,axis=1,keepdims=True)+1e-9
OWN=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((1024,1024),Image.LANCZOS))
EX=(.86,.5,.5) # the camera used for fill-in pictures
W=[];C=[];BOX=[];CAM=None;PU=[];KEEP=[[float(v) for v in b.split(',')] for b in os.environ.get('KEEP','').split(';') if b]
def at(im,x,y,how): # cv2.remap only takes pictures up to 32767 tall
    n=len(x);k=-(-n//2048);p=np.zeros(k*2048,np.float32);q=p.copy();p[:n]=x;q[:n]=y;r=cv2.remap(im,p.reshape(k,2048),q.reshape(k,2048),how,borderMode=cv2.BORDER_REPLICATE);return r.reshape(k*2048,-1)[:n]
for spec in sys.argv[3:]:
    f=spec.split(':');a0=np.radians(float(f[1]));pri=float(f[2]) if len(f)>2 and f[2] else 1;im=Image.open(f[0]).convert('RGBA')
    if 'flip' in f[3:]:im=im.transpose(Image.FLIP_LEFT_RIGHT)
    exact='exact' in f[3:]
    im=np.array(im.resize((R,R),Image.LANCZOS));dr=None;al=(im[...,3]>128).astype(np.uint8);n=160;small=cv2.resize(al,(n,n),interpolation=cv2.INTER_AREA);ys,xs=np.where(al);bx=np.array([xs.min(),xs.max(),ys.min(),ys.max()])/R
    def place(q):
        lo,hi=q.min(0),q.max(0);s=((bx[1]-bx[0])/(hi[0]-lo[0])*(bx[3]-bx[2])/(hi[1]-lo[1]))**.5;return s,(bx[0]+bx[1])/2-s*(lo[0]+hi[0])/2,(bx[2]+bx[3])/2+s*(lo[1]+hi[1])/2
    free=180 if 'any' in f[3:] else float(os.environ.get('SWING','12'))
    def iou(p):
        if abs(np.degrees(p[0]-a0))>free or abs(np.degrees(p[1]))>20 or not 0<=p[2]<=.6:return 0
        q=see(cam(p[0],p[1]),p[2]);s,tx,ty=place(q);k=sil(q,s,tx,ty,n);return (k&small).sum()/max(1,(k|small).sum())
    pk=0.
    if exact:M=cam(a0,0);s,tx,ty=EX
    else:
        best=max(((iou((a0+np.radians(d)*.99,np.radians(e),k)),a0+np.radians(d)*.99,np.radians(e),k) for d in np.arange(-free,free+1,12 if free>99 else max(free/3,1)) for e in(-10,0,10) for k in(.05,.3)),key=lambda q:q[0])
        r=minimize(lambda p:-iou(p),best[1:],method='Nelder-Mead',options=dict(maxiter=90,initial_simplex=np.array(best[1:])+np.array([[0,0,0],[.08,0,0],[0,.08,0],[0,0,.12]])));a,e,pk=r.x if -r.fun>best[0] else best[1:];M=cam(a,e);s,tx,ty=place(see(M,pk));print(os.path.basename(f[0]),'angle',round(np.degrees(a),1),'tilt',round(np.degrees(e),1),'perspective',round(pk,2),'overlap',round(iou((a,e,pk)),3),flush=True)
    def look(M,pk,s,tx,ty,n): # the model in its own colours, from this camera
        q=see(M,pk);zb,vf,b=raster(np.stack([(q[:,0]*s+tx)*n,(ty-q[:,1]*s)*n],1),q[:,2],F,n,n);k=vf>=0;t=F[vf[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];uv=(UV[t]*w).sum(1);o=np.full((n,n,3),235,np.uint8);o[k]=OWN[np.clip(((1-uv[:,1])*1024).astype(int),0,1023),np.clip((uv[:,0]*1024).astype(int),0,1023)];return o,k
    grey=lambda o:cv2.createCLAHE(2.,(4,4)).apply(cv2.cvtColor(o,cv2.COLOR_RGB2GRAY))
    if not exact and os.environ.get('MATCH'): # turn it until its own eyes, hair and clothes lie on the drawn ones
        n=256;dr=np.where(al[...,None]>0,im[...,:3],235).astype(np.uint8);ds=cv2.GaussianBlur(grey(cv2.resize(dr,(n,n),interpolation=cv2.INTER_AREA)),(0,0),1.5).astype(np.float32);ka=cv2.resize(al,(n,n),interpolation=cv2.INTER_AREA)>0;fb=[float(v)/1024 for v in os.environ['MATCH'].split(',')];wt=np.ones((n,n),np.float32)*.15;wt[int(fb[1]*n):int(fb[3]*n),int(fb[0]*n):int(fb[2]*n)]=1
        def miss(p):
            M=cam(p[0],p[1])
            if abs(np.degrees(p[0]-a0))>free*2 or abs(np.degrees(p[1]))>25 or not 0<=p[2]<=.6:return 1
            s_,tx_,ty_=s0*p[3],tx0+p[4],ty0+p[5];o,k=look(M,p[2],s_,tx_,ty_,n);g_=cv2.GaussianBlur(grey(o),(0,0),1.5).astype(np.float32);w=wt*(k&ka);A_,B_=g_-(g_*w).sum()/w.sum(),ds-(ds*w).sum()/w.sum();return 1-(A_*B_*w).sum()/np.sqrt((A_*A_*w).sum()*(B_*B_*w).sum())+.8*(1-(k&ka).sum()/(k|ka).sum())
        best=(9,None)
        for da in(-14,-7,0,7,14):
            for e0 in(-6,0,6):
                a_=a0+np.radians(da);s0,tx0,ty0=place(see(cam(a_,np.radians(e0)),pk));x0=np.array([a_,np.radians(e0),pk,1,0,0]);v=miss(x0)
                if v<best[0]:best=(v,x0,(s0,tx0,ty0))
        s0,tx0,ty0=best[2];x0=best[1];r=minimize(miss,x0,method='Nelder-Mead',options=dict(maxiter=420,initial_simplex=np.vstack([x0]+[x0+d for d in np.diag([.09,.09,.12,.05,.02,.02])])));p=r.x;M=cam(p[0],p[1]);pk=p[2];s,tx,ty=s0*p[3],tx0+p[4],ty0+p[5];print('   matched on features: angle',round(np.degrees(p[0]),1),'tilt',round(np.degrees(p[1]),1),'perspective',round(pk,2),'miss',round(best[0],3),'->',round(r.fun,3))
    q=see(M,pk);P=np.stack([(q[:,0]*s+tx)*R,(ty-q[:,1]*s)*R],1);zb,vf,_=raster(P,q[:,2],F,R,R);k=(vf>=0).astype(np.uint8)
    if CAM is None:CAM=np.r_[M.ravel(),s,tx,ty,pk]
    feat=np.zeros((R,R,2),np.float32)
    if not exact and os.environ.get('MATCH'): # then slide the last few pixels so drawn eyes sit on modelled eyes
        o,_=look(M,pk,s,tx,ty,R);h=512;ga=grey(cv2.resize(o,(h,h),interpolation=cv2.INTER_AREA));gb=grey(cv2.resize(dr,(h,h),interpolation=cv2.INTER_AREA));f_=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM);f_.setFinestScale(2);f_.setVariationalRefinementAlpha(60.);fl=f_.calc(ga,gb,None);kk=cv2.resize(k,(h,h))[...,None].astype(np.float32);sg=float(os.environ.get('SOFT','9'));fl=cv2.GaussianBlur(fl*kk,(0,0),sg)/np.maximum(cv2.GaussianBlur(kk,(0,0),sg)[...,None],.05);ln=np.linalg.norm(fl,axis=2,keepdims=True);fl*=np.minimum(1,float(os.environ.get('SLIDE','14'))/2/np.maximum(ln,1e-6));feat=cv2.resize(fl,(R,R))*2;print('   features slid by',np.percentile(np.linalg.norm(feat[k>0],axis=1),[50,95]).round(1))
        gx_,gy_=np.meshgrid(np.arange(R,dtype=np.float32),np.arange(R,dtype=np.float32));al0,im0=al,im;im=cv2.remap(np.dstack([dr,al*255]),gx_+feat[...,0],gy_+feat[...,1],cv2.INTER_CUBIC);al=(im[...,3]>128).astype(np.uint8);im=np.dstack([im[...,:3],im[...,3]])
        Image.fromarray(np.hstack([o,np.where(al[...,None]>0,im[...,:3],235).astype(np.uint8),(o//2+im[...,:3]//2)])).save(out+'_match.jpg')
    # ease the drawing onto the model's outline
    H=256;half=lambda b:cv2.resize(b,(H,H),interpolation=cv2.INTER_AREA);sd=lambda b:np.clip(cv2.distanceTransform(b,cv2.DIST_L2,5)-cv2.distanceTransform(1-b,cv2.DIST_L2,5),-60,60).astype(np.float32)/4;A,B=half(sd(al)),half(sd(k));gx,gy=np.meshgrid(np.arange(H,dtype=np.float32),np.arange(H,dtype=np.float32));u=np.zeros((H,H,2),np.float32)
    for sg,it in(() if exact else ((14,30),(8,30),(5,20))):
        for _ in range(it):
            w=cv2.remap(A,gx+u[...,0],gy+u[...,1],cv2.INTER_LINEAR,borderValue=-15);d=B-w;Gx=cv2.Sobel(w,cv2.CV_32F,1,0,scale=.125);Gy=cv2.Sobel(w,cv2.CV_32F,0,1,scale=.125);z=(np.abs(B)<6.5)/(Gx*Gx+Gy*Gy+.35);u+=cv2.GaussianBlur(np.dstack([d*Gx*z,d*Gy*z]),(0,0),sg)*.9;ln=np.linalg.norm(u,axis=2,keepdims=True);u*=np.minimum(1,float(os.environ.get('EASE','5'))/np.maximum(ln,1e-6))
    u=cv2.resize(u,(R,R),interpolation=cv2.INTER_CUBIC)*4
    mx=float(np.percentile(np.linalg.norm(u[k>0],axis=1),95));print('   eased by up to',round(mx,1),'px of',R)
    # pull colour in from inside the drawing's own outline, so no background can bleed
    er=cv2.erode(al,np.ones((int(os.environ.get('INSET','5')),)*2,np.uint8));_,lb=cv2.distanceTransformWithLabels(1-er,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);y,x=np.where(er);lut=np.zeros((lb.max()+1,2),int);lut[lb[y,x]]=np.stack([y,x],1);rgb=im[...,:3][lut[lb][...,0],lut[lb][...,1]]
    qx=X@M.T;qx[:,:2]/=(1-pk*qx[:,2:3]);pu=((qx[:,0]*s+tx)*R).astype(np.float32);pv=((ty-qx[:,1]*s)*R).astype(np.float32);du=at(u,pu,pv,cv2.INTER_LINEAR);c=at(rgb,pu+du[:,0]-.5,pv+du[:,1]-.5,cv2.INTER_CUBIC).astype(np.float32)
    zz=cv2.erode(np.where(zb<-1e8,9,zb).astype(np.float32),np.ones((1,1)));vis=qx[:,2]>zb[np.clip(pv,0,R-1).astype(int),np.clip(pu,0,R-1).astype(int)]-.006;fz=(Y@M.T)[:,2];w=np.where(vis,np.clip((fz-.12)/.88,0,1),0)*pri;FOLD=(qx[:,2]>zb[np.clip(pv,0,R-1).astype(int),np.clip(pu,0,R-1).astype(int)]-.03) if len(W)==0 else FOLD;W.append(w);C.append(c);kx=pu+du[:,0];ky=pv+du[:,1];PU.append(np.stack([np.clip(kx,0,R-1),np.clip(ky,0,R-1)],1).astype(np.int32));BOX.append(np.any([(kx>b[0])&(ky>b[1])&(kx<b[2])&(ky<b[3]) for b in KEEP],0) if KEEP and len(W)==1 else np.zeros(len(X),bool))
W=np.array(W);C=np.array(C)
if KEEP and os.environ.get('FIRM','0')!='0':z=BOX[0]&FOLD;W[0][z]=np.maximum(W[0][z],.8*W[0].max()) # folds round the mouth and eyes still take the drawing
FLAT=None
if os.environ.get('SAME'):
    # The model has colours of its own: crude, but always on the right thing. Sort them into a few materials, and turn down
    # any drawing that puts another material's colour there (hair on a cheek, skin on a shirt). KEEP=x0,y0,x1,y1 is the part of the
    # first drawing that is always trusted: the eyes, nose and mouth.
    lab=lambda c:cv2.cvtColor((np.clip(c,0,255)/255).astype(np.float32).reshape(-1,1,3),cv2.COLOR_RGB2LAB)[:,0]
    o=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((TS,TS),Image.LANCZOS)) if TS<=1024 else np.array(g.visual.material.baseColorTexture.convert('RGB').resize((TS,TS),Image.BOX));ol=lab(cv2.medianBlur(o,5)[m]);ol*=[.7,1.3,1.3]
    cv2.setRNGSeed(1);K=int(os.environ['SAME']);sub=ol[np.random.default_rng(0).choice(len(ol),60000)].astype(np.float32);_,_,ce=cv2.kmeans(sub,K,None,(3,40,.1),4,cv2.KMEANS_PP_CENTERS);kind=cKDTree(ce).query(ol,workers=-1)[1]
    # a scrap of one material far from the rest of it (red in an armpit) is a shadow that was misread: it takes on its surroundings
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    pk_=np.random.default_rng(2).choice(len(X),min(len(X),120000),replace=False);kp=kind[pk_];nn_=cKDTree(X[pk_]).query(X[pk_],k=9,workers=-1)[1];a_=np.repeat(np.arange(len(pk_)),9);b_=nn_.ravel();z=np.linalg.norm(ce[kp[a_]]-ce[kp[b_]],axis=1)<14;_,cc=connected_components(coo_matrix((np.ones(z.sum()),(a_[z],b_[z])),(len(pk_),)*2),directed=False);sz=np.bincount(cc);small=sz[cc]<float(os.environ.get('SCRAP','.0025'))*len(pk_)
    if small.any() and not small.all():
        big=np.flatnonzero(~small);kp=kp.copy();kp[small]=kp[big][cKDTree(X[pk_][big]).query(X[pk_][small])[1]];hit=cKDTree(X[pk_]).query(X,workers=-1)[1];z=small[hit];kind[z]=kp[hit][z];print('   scraps',round(100*z.mean(),2),'%')
    _,kind=np.unique(kind,return_inverse=True);kind=kind.ravel();K=kind.max()+1 # groups that ended up empty are dropped
    for i in range(1,len(W)): # bring every made-up side to the tone of the real drawing, material by material
        for k in range(K):
            a=(kind==k)&(W[0]>.35*W[0].max());b=(kind==k)&(W[i]>.35*W[i].max())
            if a.sum()<400 or b.sum()<400:continue
            ma,mb=np.median(C[0][a],0),np.median(C[i][b],0);wide=np.abs(C[0][a]-ma).mean()
            if wide>26:continue # a mixture of things: nothing to match
            if np.abs(ma-mb).max()<75:z=(kind==k)&(W[i]>0);C[i][z]+=(ma-mb)
    best=W.argmax(0);BC=C[best,np.arange(len(X))];sure=(W/np.maximum(1e-9,np.array([w.max() for w in W]))[:,None]).max(0)>.6;L=[lab(c) for c in C];mid=[]
    for k in range(K):
        z=(kind==k)&sure;c=[BC[z] if z.sum()>200 else BC[kind==k]]+[C[i][(kind==k)&(W[i]>.5*W[i].max())] for i in range(len(W))];c=[q for q in c if len(q)>200] or [BC[kind==k]];mid.append(np.median(c[int(np.argmin([np.abs(q-np.median(q,0)).mean()+(4 if j else 0) for j,q in enumerate(c)]))],0))
    for k in range(K):print('  own',[int(v) for v in np.median(o[m][kind==k],0)],'drawn',[int(v) for v in mid[k]],'share',round(100*(kind==k).mean(),1),'seen',round(100*((kind==k)&(W[0]>.5*W[0].max())).sum()/max(1,(kind==k).sum()),1))
    mid=np.array(mid,np.float32)
    for v in [v for v in os.environ.get('PAIR','').split(';') if v]: # own colour:drawn colour, where the automatic pairing is wrong
        u_,w_=[np.array([float(x) for x in q.split(',')]) for q in v.split(':')];co=np.array([np.median(o[m][kind==k],0) for k in range(K)]);j=np.linalg.norm(co-u_,axis=1).argmin();mid[j]=w_;print('   paired',co[j],w_)
    if os.environ.get('SHADE'): # a deep shadow no drawing shows (under the jaw) belongs with the colour whose hue it shares, not with dark hair
        ow=np.array([np.median(ol[kind==k],0) for k in range(K)])/[.7,1.3,1.3];sn=np.array([((kind==k)&(W[0]>.5*W[0].max())).sum()/max(1,(kind==k).sum()) for k in range(K)])
        for k in np.flatnonzero(sn<.08):
            j=min(np.flatnonzero(sn>=.12),key=lambda j:np.linalg.norm(ow[k,1:]-ow[j,1:])+.3*abs(ow[k,0]-ow[j,0]))
            if np.linalg.norm(lab(mid[k:k+1])-lab(mid[j:j+1]))>30:print('   shadow',mid[k],'->',mid[j]*.86);mid[k]=mid[j]*.86
    ml=lab(mid);print('materials',[(tuple(int(v) for v in mid[k]),round(100*(kind==k).mean())) for k in range(K)]);FLAT=mid[kind];far=float(os.environ.get('FAR','26'))
    # own colours are only believed inside a patch of one material: thin strips and edges are left to the drawings
    pick=np.random.default_rng(1).choice(len(X),min(len(X),150000),replace=False);nb=cKDTree(X[pick]).query(X,k=24,workers=-1)[1];sure=(kind[pick][nb]==kind[:,None]);same=np.linalg.norm(ml[kind[pick]][nb]-ml[kind][:,None],axis=2)<16;sure=same.mean(1)>.8
    cls=[];dst=[]
    for i in range(len(W)):
        a=np.linalg.norm((L[i][:,None]-ml[None])*[.8,1,1],axis=2);cls.append(np.where(W[i]>0,a.argmin(1),-1-i));dst.append(np.where(np.linalg.norm((L[i]-ml[kind])*[.8,1,1],axis=1)>far,1,0)*(a.min(1)<np.linalg.norm((L[i]-ml[kind])*[.8,1,1],axis=1)-10))
    grp=np.arange(K)
    for k in range(K):
        for j in range(k):
            if np.linalg.norm(ml[k]-ml[j])<16:grp[k]=grp[j];break
    cls=[np.where(c>=0,grp[np.maximum(c,0)],c) for c in cls]
    for i in range(len(W)):
        voted=np.any([(cls[j]==cls[i])&(W[j]>0) for j in range(len(W)) if j!=i],0) if len(W)>1 and os.environ.get('VOTE')!='0' else np.zeros(len(X),bool)
        bad=(dst[i]>0)&(W[i]>0)&sure&~BOX[i]&~voted;q=PU[i];im=np.zeros((R,R),np.uint8);im[q[bad][:,1],q[bad][:,0]]=1;im=cv2.morphologyEx(cv2.morphologyEx(im,cv2.MORPH_CLOSE,np.ones((3,3))),cv2.MORPH_OPEN,np.ones((3,3)));r=int(os.environ.get('HALO','6'));im=cv2.dilate(im,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
        near=(im[q[:,1],q[:,0]]>0)&(W[i]>0)&~BOX[i];d=np.linalg.norm((L[i]-ml[kind])*[.8,1,1],axis=1);bad|=near&(d>9);print('   turned down',round(100*bad.mean(),1),'%');W[i][bad]=0
if FLAT is not None and os.environ.get('REST'):
    # whatever no drawing shows keeps the model's own detail, moved to the drawing's colours
    fine=cv2.bilateralFilter(o,9,28,9)[m].astype(np.float32);base=np.array([np.median(fine[kind==k],0) for k in range(K)]);gain=float(os.environ.get('DETAIL','.8'));fl=lab(fine)*[.7,1.3,1.3];cb=lab(base.astype(np.float32))*[.7,1.3,1.3];lum=fine.mean(1,keepdims=True)+8;own_=np.zeros_like(fine);bl_=np.zeros((len(fine),1),np.float32);tw=np.full((len(fine),1),1e-9,np.float32)
    for k in range(K): # shade smoothly from one tone of a material to the next, with no contour lines
        kin=np.linalg.norm(mid-mid[k],axis=1)<38;w=(np.exp(-((fl-cb[k])**2).sum(1)/float(os.environ.get('BLEND','420')))*kin[kind]+(kind==k)*.02)[:,None].astype(np.float32);own_+=w*mid[k];bl_+=w*(base[k].mean()+8);tw+=w
    own_=own_/tw;fa=((lum*tw/bl_)**gain).clip(.4,1.6);own_*=np.minimum(fa,np.maximum(1,1+(fa-1)*np.clip((250-own_.max(1,keepdims=True))/60,0,1))).clip(None,252/np.maximum(own_.max(1,keepdims=True),1)) # light skin must not brighten into yellow
    for b_ in [v for v in os.environ.get('WIPE','').split(';') if v]: # invented logos: x0,x1,y0,y1 on the back
        q=[float(v) for v in b_.split(',')];z=(X[:,0]>q[0])&(X[:,0]<q[1])&(X[:,1]>q[2])&(X[:,1]<q[3])&(X[:,2]<0);fe=np.clip(np.minimum(np.minimum(X[z,0]-q[0],q[1]-X[z,0]),np.minimum(X[z,1]-q[2],q[3]-X[z,1]))/.035,0,1)[:,None].astype(np.float32);own_[z]=own_[z]*(1-fe)+np.median(own_[z],0)*fe
    C=np.concatenate([C,own_[None].astype(C.dtype)]);W=np.concatenate([W,np.full((1,len(X)),float(os.environ['REST']),W.dtype)])
top=W.max(0);blend=(W/(top+1e-9))**10*(W>0);tot=blend.sum(0);T0=np.zeros((len(X),3),np.float32);T0=(C*blend[...,None]).sum(0)/np.maximum(tot,1e-9)[:,None];seen=top>.04
for d in [x for x in os.environ.get('FILL','').split(',') if x]: # pictures of what is still blank, to be finished by an image model
    M=cam(np.radians(float(d)),0);q=V@M.T;_,vf,b=raster(np.stack([(q[:,0]*EX[0]+EX[1])*R,(EX[2]-q[:,1]*EX[0])*R],1),q[:,2],F,R,R);k=vf>=0;t=F[vf[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];p3=(V[t]*w).sum(1);n3=(N[t]*w).sum(1);n3/=np.linalg.norm(n3,axis=1,keepdims=True)+1e-9
    FT=globals().get('FT') or cKDTree(np.c_[X,Y*.02],leafsize=32);dd,ii=FT.query(np.c_[p3,n3*.02],workers=-1);good=(top[ii]>float(os.environ.get('SURE','.3')));o=np.full((R,R,3),255,np.uint8);z=n3@M.T;grey=(150+90*np.clip(z[:,2]*.6+z[:,1]*.4,0,1))[:,None].repeat(3,1);o[k]=np.where(good[:,None],T0[ii],grey).clip(0,255);Image.fromarray(o).save(f'{out}_fill{d}.png')
print('seen by a drawing',round(100*seen.mean(),1),'%')
if FLAT is not None:T0[~seen]=FLAT[~seen];seen[:]=True
for b_ in [v for v in os.environ.get('TINT','').split(';') if v]: # a patch that must be one colour: x0,x1,y0,y1,z0,z1,r,g,b
    q=[float(v) for v in b_.split(',')];z=np.all([(X[:,i]>q[2*i])&(X[:,i]<q[2*i+1]) for i in range(3)],0);l_=o[m][z].astype(np.float32).mean(1);T0[z]=np.array(q[6:9])*np.clip((l_/(np.median(l_)+1e-6)) if z.any() else 1,.88,1.08)[:,None];print('tinted',int(z.sum()))
sq=np.flatnonzero(seen)[::3 if TS>1500 else 1];hq=np.flatnonzero(~seen);i=None if not len(hq) else cKDTree(np.c_[X[sq],Y[sq]*.03],leafsize=32).query(np.c_[X[hq],Y[hq]*.03],k=4,workers=-1)[1]
if len(hq):T0[hq]=np.median(T0[sq][i],1)
T=np.zeros((TS,TS,3),np.float32);T[m]=T0;_,lb=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);y,x=np.where(m);lut=np.zeros((lb.max()+1,2),int);lut[lb[y,x]]=np.stack([y,x],1);T=T[lut[lb][...,0],lut[lb][...,1]]
Image.fromarray(T.clip(0,255).astype(np.uint8)).save(out+'_tex.png');own=np.array(g.visual.material.baseColorTexture.convert('RGB').resize((1024,1024),Image.LANCZOS));np.savez(out+'_mesh.npz',V=V,F=F,UV=UV,N=N,cam=CAM,own=own)
rows=[];S=520
for r in((0,45,90,135),(180,225,270,315)):
    row=[]
    for d in r:
        M=cam(np.radians(d),.05);q=V@M.T;_,vf,b=raster(np.stack([q[:,0]*490+S/2,S/2-q[:,1]*490],1),q[:,2],F,S,S);k=vf>=0;t=F[vf[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];uv=(UV[t]*w).sum(1);nn=(N[t]*w).sum(1)@M.T;o=np.full((S,S,3),(196,224,229),np.uint8);o[k]=(T[np.clip(((1-uv[:,1])*TS).astype(int),0,TS-1),np.clip((uv[:,0]*TS).astype(int),0,TS-1)]*np.clip(.86+.14*nn[:,1:2]+.06*nn[:,2:3],.7,1.02)).clip(0,255);row.append(o)
    rows.append(np.hstack(row))
Image.fromarray(np.vstack(rows)).save(out+'_views.jpg',quality=92)
