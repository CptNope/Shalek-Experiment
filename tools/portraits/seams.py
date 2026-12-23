"""Repaints a figure so colours stop at real seams: seams.py model.glb work/prefix [recoloured.glb or 'own' ...]
TRELLIS.2 paints its own model very dark, but the borders between its colours are accurate all the
way round. They divide the figure into pieces: shirt, arm, sock, sole. Drawing paint that spilled over
a border is removed, and hidden surfaces take their colour from the drawn part of the same piece."""
import sys,os,cv2,numpy as np,trimesh
cv2.setRNGSeed(3)
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();ns={'np':np};exec('from numba import njit\n'+src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster'];exec(src[src.index('def cam(p)'):src.index('\n',src.index('return',src.index('def cam(p)')))],ns)
glb,pre=sys.argv[1:3];others=sys.argv[3:]
z=np.load(pre+'_fit.npz');V,F,UV,N=z['V'],z['F'],z['UV'],z['N'];st=np.load(pre+'_state.npz');TS=2048;G=1024
ss=lambda a,b,x:np.clip((x-a)/(b-a),0,1)**2*(3-2*np.clip((x-a)/(b-a),0,1))
Lab=lambda c:cv2.cvtColor((np.asarray(c,np.float32).reshape(1,-1,3)/255),cv2.COLOR_RGB2LAB)[0]
def points(V,F,UV,N,S,overlap=False):
    # a few long thin triangles of the model lie on top of others in its texture: the larger triangle owns the spot
    ab,ac=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]];long=np.maximum.reduce([np.linalg.norm(q,axis=1) for q in(ab,ac,ab-ac)]);F=F[(np.linalg.norm(np.cross(ab,ac),axis=1)>=.04*long**2)&(np.ptp(UV[F]%1,axis=1).max(1)<.5)] # no width in space, or wrapped round the sheet's edge
    px=np.stack([UV[:,0]%1*S,(1-UV[:,1]%1)*S],1)[F];e=px-px[:,:1];area=np.abs(e[:,1,0]*e[:,2,1]-e[:,1,1]*e[:,2,0]);E=np.arange(len(F)*3).reshape(-1,3)
    def at(sign):
        _,fi,ba=raster(px.reshape(-1,2),np.repeat(sign*np.sqrt(area),3),E,S,S);m=fi>=0;t=F[fi[m]];b=np.c_[ba[m],1-ba[m].sum(1)].astype(np.float32);n=(N[t]*b[...,None]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
        return m,(V[t]*b[...,None]).sum(1).astype(np.float32),n.astype(np.float32)
    r=at(1);return r+(np.linalg.norm(r[1]-at(-1)[1],axis=1)>.006,) if overlap else r
def own(path):
    g=trimesh.load(path).to_geometry();T=np.array(g.visual.material.baseColorTexture.convert('RGB')).astype(np.float32);k=len(T)//G;return g,T[k//2::k,k//2::k][:G,:G]
m,P,Q,over=points(V,F,UV,N,G,True);print('overlapping texels',int(over.sum()));n=len(P);g,T=own(glb);R=T[m]
Rs=[]
for o in others or ['own']: # the same shape coloured again: carry its colours over by position
    if o=='own':Rs.append(R);continue
    g,T=own(o);v=np.array(g.vertices,float);v-=(v.max(0)+v.min(0))/2;v/=np.ptp(v[:,1]);mo,Po,Qo=points(v,np.array(g.faces),np.array(g.visual.uv),np.array(g.vertex_normals),G);dist,i=cKDTree(np.c_[Po,Qo*.02]).query(np.c_[P,Q*.02],workers=-1);Rs.append(T[mo][i]);print('recoloured copy is',round(float(np.median(dist)),4),'away')
# ---- pieces
def stretch(R):
    L=np.log(R+3);lo,hi=np.percentile(L,[2,99.7]);return Lab(((L-lo)/(hi-lo)).clip(0,1)*255)
f=np.hstack([stretch(R) for R in Rs]);rng=np.random.default_rng(2)
tree=cKDTree(np.c_[P,Q*.012]);nd,nb=tree.query(np.c_[P,Q*.012],k=16,workers=-1)
for _ in range(2):f=np.hstack([np.median(f[:,k:k+3][nb],1) for k in range(0,f.shape[1],3)])
_,_,C=cv2.kmeans(f[rng.choice(n,min(n,50000),replace=False)].astype(np.float32),16,None,(3,60,.1),4,cv2.KMEANS_PP_CENTERS)
lab=cKDTree(C).query(f)[1];C=C.astype(float);W=np.bincount(lab,minlength=len(C)).astype(float);JOIN=float(os.environ.get('JOIN','8'))
while len(C)>2:
    D=np.linalg.norm(C[:,None]-C[None],axis=-1)+np.eye(len(C))*1e9;i,j=np.unravel_index(D.argmin(),D.shape)
    if D[i,j]>JOIN:break
    i,j=min(i,j),max(i,j);C[i]=(C[i]*W[i]+C[j]*W[j])/(W[i]+W[j]);W[i]+=W[j];lab[lab==j]=i;lab[lab>j]-=1;C=np.delete(C,j,0);W=np.delete(W,j)
K=len(C)
def vote(lab,rounds):
    for _ in range(rounds):
        cnt=np.zeros((n,K),np.uint8)
        for c in range(nb.shape[1]):np.add.at(cnt,(np.arange(n),lab[nb[:,c]]),1)
        lab=cnt.argmax(1)
    return lab
lab=vote(lab,3)
for _ in range(int(os.environ.get('SLIVERS','2'))): # slivers only a few texels wide are outvoted by a wider circle
    new=lab.copy()
    for a0 in range(0,n,60000):
        q=slice(a0,min(n,a0+60000));v=lab[tree.query(np.c_[P[q],Q[q]*.012],k=60,workers=-1)[1]];cnt=np.stack([(v==k).sum(1) for k in range(K)],1);new[q]=cnt.argmax(1)
    lab=np.where((P[:,1]>.5-float(st['HEADF']))&(Q[:,2]>.2),lab,new) # but not the glasses
def pieces(lab):
    a=np.repeat(np.arange(n),9);b=nb[:,1:10].ravel();ok=(lab[a]==lab[b])&(nd[:,1:10].ravel()<.008);return connected_components(coo_matrix((np.ones(ok.sum(),np.uint8),(a[ok],b[ok])),(n,n)),directed=False)[1]
MIN=int(os.environ.get('SMALL','260'))
for _ in range(4): # specks join whatever surrounds them
    pc=pieces(lab);size=np.bincount(pc);small=size[pc]<MIN
    if not small.any():break
    big=np.flatnonzero(~small);_,i=cKDTree(P[big]).query(P[small],k=9,workers=-1);v=lab[big[i]];lab[small]=np.array([np.bincount(r,minlength=K).argmax() for r in v])
pc=pieces(lab);size=np.bincount(pc);small=size[pc]<MIN
if small.any(): # any left over simply belong to the nearest real piece
    big=np.flatnonzero(~small);_,i=cKDTree(P[big]).query(P[small],k=9,workers=-1);v=pc[big[i]];pc[small]=np.array([np.bincount(r).argmax() for r in v])
_,first,pc=np.unique(pc,return_index=True,return_inverse=True);pc=pc.ravel();np_=len(first);lab=np.array([np.bincount(lab[pc==c]).argmax() for c in range(np_)])[pc]
# ---- what the drawing shows of each piece
pick=lambda a:a.reshape(TS,TS,-1)[::2,::2][m] if a.shape[0]==TS else a
hit2=st['hit'].astype(np.float32);at=lambda a:a[1::2,1::2][m];hs=at(hit2);w=np.where(over,0,at(st['w'])/255.);fz=at(st['fz'])/255.;fc=at(st['face'].astype(np.float32))/127
w=np.maximum(w,np.median(w[nb],1));vp=V@ns['cam'](z['p']).T;tp=P@ns['cam'](z['p']).T;s_=900;zb,_,_=raster(np.stack([vp[:,0]*s_+900,700-vp[:,1]*s_],1),vp[:,2],F,1800,1400)
zb=cv2.dilate(zb.astype(np.float32),np.ones((3,3)));behind=zb[np.clip(700-tp[:,1]*s_,0,1399).astype(int),np.clip(tp[:,0]*s_+900,0,1799).astype(int)]-tp[:,2];clear=behind<.008
head=P[:,1]>.5-float(st['HEADF']);w=np.where(head&(fz<.5),w*ss(.08,.32,fc),w) # no smears round the side of the head
w=np.where(head,w*ss(.03,.015,behind),w) # nor on a cheek hidden behind hair or the nose
rim=(pc[nb]!=pc[:,None]).any(1);bd=cKDTree(P[rim]).query(P,workers=-1)[0] if rim.any() else np.full(n,9.)
HL=Lab(hs);seen=w>.7
def mid(c,k): # middle colour of the k nearest, by brightness
    o=np.argsort(c.mean(-1),1);return np.take_along_axis(c,o[:,int(k*.4):max(int(k*.4)+1,int(k*.6)),None],1).mean(1)
pure=np.zeros(n,bool)
for c in range(np_):
    q=np.flatnonzero((pc==c)&seen)
    for depth in (.012,.007,.004,0):
        r=q[bd[q]>depth]
        if len(r)>=min(150,.35*len(q)):break
    pure[r]=True
# a drawn colour that suits the neighbouring piece much better than its own has spilled over
ref=np.full((n,3),np.nan,np.float32)
for c in range(np_):
    a=np.flatnonzero(pc==c);r=np.flatnonzero((pc==c)&pure)
    if len(r)<40:continue
    if len(r)>30000:r=rng.choice(r,30000,replace=False)
    k=min(40,len(r));_,i=cKDTree(P[r]).query(P[a],k=k,workers=-1);ref[a]=Lab(mid(hs[r][i],k))
has=~np.isnan(ref[:,0]);own_=np.linalg.norm((HL-np.nan_to_num(ref))*[.7,1,1],axis=1);best=np.full(n,1e9)
edge=np.flatnonzero(rim&has)
if len(edge):
    et=cKDTree(P[edge]);dd,ii=et.query(P,k=24,distance_upper_bound=float(os.environ.get('SPILL','.045')),workers=-1);ii=np.where(ii<len(edge),ii,0);oth=(pc[edge][ii]!=pc[:,None])&np.isfinite(dd);best=np.where(oth,np.linalg.norm((HL[:,None]-ref[edge][ii])*[.7,1,1],axis=2),1e9).min(1)
spill=(seen|(w>.05))&has&(own_>15)&(best<own_*.62)&((fz<float(os.environ.get('SIDE','.4')))|~clear);spill=spill[nb].mean(1)>.35;w=np.where(spill,0,w);w=np.minimum(w,w[nb].mean(1)*1.15)
print('pieces',np_,'colours',K,'spill removed',round(100*spill.sum()/max(1,seen.sum()),1),'% of the drawn area')
# hair drawn in front of a cheek lands on the cheek: where the model says skin, only skin colours may stay
if os.path.exists(pre+'_joints.json') and os.environ.get('CHEEK','1')!='0':
    import json
    J={k:np.array(v) for k,v in json.load(open(pre+'_joints.json')).items()};stain=np.zeros(n,bool)
    for s_ in 'LR':
        eye,mo,ear,eo=J['eye'+s_],J['mouth'+s_],J['ear'+s_],J['eye'+s_+'o'];o_='R' if s_=='L' else 'L';mid_=(eye+mo)/2;q=seen&(np.linalg.norm(P-mid_,axis=1)<.016)
        if q.sum()<40:q=seen&(np.linalg.norm(P-(J['eye'+o_]+J['mouth'+o_])/2,axis=1)<.016)
        if q.sum()<40:continue
        fq=np.median(f[q][:,:3],0);c_=np.median(HL[q],0);side_=np.sign(eo[0]-J['nose'][0]);area=(side_*(P[:,0]-eye[0])>-.002)&(P[:,1]<eye[1]-.010)&(P[:,1]>mo[1]-.03)&(P[:,2]>ear[2]-.02)
        for c in np.unique(pc[area]):
            r=pc==c;v=np.median(HL[r&seen&~area],0) if (r&seen&~area).sum()>60 else np.median(HL[r&seen],0) if (r&seen).sum()>60 else None
            if np.linalg.norm(np.median(f[r][:,:3],0)-fq)>22 and (v is None or abs(v[0]-c_[0])>16):continue # skin by the model's own paint, or by the drawing's
            stain|=area&r&(np.linalg.norm((HL-c_)*[1,.7,.7],axis=1)>15)
    stain=stain[nb].mean(1)>.15;w=np.where(stain,0,w);spill|=stain;print('cheek stains',int(stain.sum()))
good=pure&~spill
# ---- fill
out=np.zeros((n,3),np.float32);need=w<.995;mean=np.zeros((K,3));got=np.zeros(K,int)
def fill(a,r):
    med=np.median(hs[r],0);lm=Lab(med)[0];bin_=((P[r,1]+.5)*40).astype(int);off_=sum((bin_==b).sum() for b in np.unique(bin_) if np.linalg.norm((np.median(HL[r][bin_==b],0)-lm)*[.6,1,1])>9);plain=off_<float(os.environ.get('PLAIN','.17'))*len(r) # one colour from top to bottom?
    if len(r)>40000:r=rng.choice(r,40000,replace=False)
    k1,k2=min(25,len(r)),min(int(os.environ.get('WIDE','700')),max(1,len(r)//3));d1,i=cKDTree(np.c_[P[r],Q[r]*.02]).query(np.c_[P[a],Q[a]*.02],k=k1,workers=-1);d1=d1.reshape(len(a),-1);i=i.reshape(len(a),-1);near=mid(hs[r][i],k1)
    sc=np.array([.22,1,.22]);a2=a[rng.choice(len(a),min(len(a),1500),replace=False)];r2=r[rng.choice(len(r),min(len(r),8000),replace=False)];k2=max(1,int(k2*len(r2)/len(r)));_,j=cKDTree(P[r2]*sc).query(P[a2]*sc,k=k2,workers=-1);fa=mid(hs[r2][j.reshape(len(a2),-1)],k2);e_,j=cKDTree(P[a2]*sc).query(P[a]*sc,k=min(6,len(a2)),workers=-1);e_=1/(e_.reshape(len(a),-1)+1e-3);far=(fa[j.reshape(len(a),-1)]*e_[...,None]).sum(1)/e_.sum(1)[:,None];t=(ss(.006,.03,d1[:,0]) if plain else ss(.012,.05,d1[:,0]))[:,None];far=med*.8+far*.2 if plain else far;return near*(1-t)+far*t
# a hidden patch enclosed by one piece is a flaw in the model's paint, not a real part
for _ in range(2):
    for c in range(np_):
        q=np.flatnonzero(pc==c)
        if not len(q) or good[q].sum()>=max(60,.04*len(q)) or P[q,1].mean()<-.43:continue
        o=pc[nb[q]];o=o[o!=c]
        if len(o)<30:o=pc[tree.query(np.c_[P[q],Q[q]*.012],k=60,workers=-1)[1]];o=o[o!=c]
        if not len(o):continue
        t=np.bincount(o,minlength=np_);b=t.argmax()
        if t[b]>.72*t.sum() and (pc==b).sum()>len(q):print('  patch',c,'size',len(q),'joins',b);pc[q]=b;lab[q]=lab[np.flatnonzero(pc==b)[0]]
# threads a texel or two wide, left by single stray triangles, and frayed borders follow whatever is around them in the picture
# (not simply in space, where a hidden layer may touch; and not across to an unrelated texture patch)
from numba import njit
@njit
def around(img,P,Q,ys,xs,pc,r,K,limit,G):
    n=len(ys);new=pc.copy()
    cnt=np.zeros(K)
    for i in range(n):
        cnt[:]=0;t=0;y,x=ys[i],xs[i];l2=(r*.0022)**2
        for v in range(max(0,y-r),min(G,y+r+1)):
            for u in range(max(0,x-r),min(G,x+r+1)):
                j=img[v,u]
                if j<0:continue
                d=(P[i,0]-P[j,0])**2+(P[i,1]-P[j,1])**2+(P[i,2]-P[j,2])**2
                if d>l2 or Q[i,0]*Q[j,0]+Q[i,1]*Q[j,1]+Q[i,2]*Q[j,2]<.3:continue
                cnt[pc[j]]+=1;t+=1
        k=cnt.argmax()
        if t>8 and cnt[pc[i]]<limit*t and k!=pc[i]:new[i]=k
    return new
thread=0;front=(P[:,1]>.5-float(st['HEADF']))&(Q[:,2]>.2);img=np.full((G,G),-1);ys,xs=np.where(m);img[m]=np.arange(n)
for r,limit in((4,.3),(4,.3),(7,.3),(6,.46),(6,.46),(9,.46)):
    new=np.where(front,pc,around(img,P,Q,ys,xs,pc.astype(np.int64),r,np_,limit,G));cand=np.flatnonzero(new!=pc);first=np.zeros(np_,int);first[pc]=np.arange(n)
    lab[cand]=lab[first[new[cand]]];pc=new;w[cand]=0;good[cand]=False;thread+=len(cand)
need=w<.995;print('threads',thread)
cv=np.array([good[pc==c].sum() for c in range(np_)]);cl=np.array([lab[pc==c][0] if (pc==c).any() else 0 for c in range(np_)]);sz=np.bincount(pc)
for c in range(np_):
    a=np.flatnonzero((pc==c)&need)
    if not len(a):continue
    r=np.flatnonzero((pc==c)&good)
    if len(r)<60:
        here=P[pc==c,1];same=np.flatnonzero(good&(lab==cl[c])&(P[:,1]>here.min()-.1)&(P[:,1]<here.max()+.1))
        if len(same)<60: # otherwise whatever it touches
            q=np.flatnonzero(pc==c);o=pc[tree.query(np.c_[P[q],Q[q]*.012],k=60,workers=-1)[1]];o=o[o!=c];o=o[cv[o]>100]
            if len(o):same=np.flatnonzero(good&(pc==np.bincount(o).argmax()))
        if len(same)<60: # nothing of this colour was drawn: use the most similar one
            ok=[k for k in range(K) if (good&(lab==k)).sum()>200];k=min(ok,key=lambda k:np.linalg.norm(C[k]-C[cl[c]]));same=np.flatnonzero(good&(lab==k))
        r=same;print('  hidden piece',c,'size',sz[c],'at',P[pc==c].mean(0).round(2))
    out[a]=fill(a,r)
for _ in range(int(os.environ.get('SOFT','6'))): # soften inside a piece only
    same=(pc[nb]==pc[:,None])&(np.linalg.norm(out[nb]-out[:,None],axis=2)<40)&need[nb];out=np.where(need[:,None],(out[nb]*same[...,None]).sum(1)/np.maximum(same.sum(1),1)[:,None],out)
# ---- back to a picture
def sheet(v):
    v=np.asarray(v,np.float32);v=v[:,None] if v.ndim==1 else v;o=np.zeros((G,G,v.shape[1]),np.float32);o[m]=v;_,lb=cv2.distanceTransformWithLabels((~m).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);y,x=np.where(m);lut=np.zeros((lb.max()+1,2),int);lut[lb[y,x]]=np.stack([y,x],1);return o[lut[lb][...,0],lut[lb][...,1]]
big=lambda a:cv2.resize(a,(TS,TS),interpolation=cv2.INTER_LINEAR);m2,P2,Q2,over2=points(V,F,UV,N,TS,True);W2=big(sheet(w))[...,None];W2[m2]*=~over2[:,None];base=cv2.resize(sheet(out),(TS,TS),interpolation=cv2.INTER_NEAREST)
yy,xx=np.where(m2);lost=~m[yy//2,xx//2];_,i=tree.query(np.c_[P2[lost],Q2[lost]*.012],workers=-1);base[yy[lost],xx[lost]]=out[i];W2[yy[lost],xx[lost]]=w[i][:,None] # texels on a patch border look up their neighbour in space
T=base*(1-W2)+hit2*W2
# Texels just outside a texture patch are sampled too. Grow every triangle a little to learn which
# patch each belongs to, then copy the colour of the nearest painted point on the body.
F=F[np.ptp(UV[F]%1,axis=1).max(1)<.5];px=np.stack([UV[:,0]%1*TS,(1-UV[:,1]%1)*TS],1)[F];cc=px.mean(1,keepdims=True);d_=px-cc;px=cc+d_*(1+2.2/np.maximum(np.linalg.norm(d_,axis=2,keepdims=True),.7));E=np.arange(len(F)*3).reshape(-1,3)
small=-np.linalg.norm(d_,axis=2).max(1);_,fi,ba=raster(px.reshape(-1,2),np.repeat(small,3),E,TS,TS);gap=(fi>=0)&~m2;b=np.c_[ba[gap],1-ba[gap].sum(1)].clip(0,1);b/=b.sum(1,keepdims=True);X=(V[F[fi[gap]]]*b[...,None]).sum(1);Y=(N[F[fi[gap]]]*b[...,None]).sum(1);t2=cKDTree(np.c_[P2,Q2*.012]);T[gap]=T[yy,xx][t2.query(np.c_[X,Y*.012],workers=-1)[1]];done=m2|gap
_,lb=cv2.distanceTransformWithLabels((~done).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);y,x=np.where(done);lut=np.zeros((lb.max()+1,2),int);lut[lb[y,x]]=np.stack([y,x],1);T=T[lut[lb][...,0],lut[lb][...,1]]
Image.fromarray(T.clip(0,255).astype(np.uint8)).save(pre+'_tex.png')
col=np.random.default_rng(5).integers(40,255,(np_,3));Image.fromarray(cv2.resize(sheet(col[pc]),(TS,TS),interpolation=cv2.INTER_NEAREST).astype(np.uint8)).save(pre+'_pieces.png')
