"""crowd.py [number ...] : the team of each place, made light enough to stand in it together.

Every person comes from the finished portrait file (src/people/<n>.bin): the same face, clothes, pets and joints, with about 1,400
triangles in place of 20,000 and a small share of one picture. One file per place, src/crowds/<0-5>.bin; the page draws it in one go.
crowd.py map : all 38 people once, lighter still, for the islands seen from afar (src/crowds/map.bin)."""
import sys,io,json,struct,os,cv2,xatlas,numpy as np,fast_simplification as fs
from PIL import Image
from scipy.spatial import cKDTree
from multiprocessing import Pool
sys.path.insert(0,'/home/claude/core')
from u import raster,normals
from dress import weld
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'../..'));n3=np.linalg.norm
TILE=320;WANT=(1450,2300,140);STEP=.0052;OFF=.0042;VOTE=(8,.42,.12);PETS={6,8,17,21,22,23,25,33}
# person: (across, down) on the drawing, turned by (radians); a third number is the height of the floor there, in drawing pixels
from places import SPOTS,HIGH,RUN
KIND=dict(p='<u2',n='i1',u='<u2',b='u1',w='u1',i='<u2',ep='<u2',ec='u1',ei='<u2',t='u1')
def load(n):
    d=open(f'{ROOT}/src/people/{n}.bin','rb').read();k=struct.unpack('<I',d[:4])[0];H=json.loads(d[4:4+k]);return H,{x:np.frombuffer(d[4+k+o:],KIND[x],c) for x,(o,c) in H['parts'].items()}
AX=np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]],float)
TOP=[0,0]
def flatten(v,f,nn):
    """cut into a few flat pieces: every triangle joins the side it faces, then its neighbours vote"""
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);ar=n3(fn,axis=1);fn/=ar[:,None]+1e-12;e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);who=np.tile(np.arange(len(f)),3);k=e@np.array([len(v),1]);o=np.argsort(k);same=k[o][1:]==k[o][:-1];a,b=who[o][1:][same],who[o][:-1][same]
    s0=fn@AX.T*np.array([1,1,.72,.72,1.12,1.12]);s=s0.copy();G=coo_matrix((np.ones(len(a)*2),(np.r_[a,b],np.r_[b,a])),shape=(len(f),)*2).tocsr()
    for _ in range(VOTE[0]):l=s.argmax(1);H=np.eye(6)[l];s=s0+VOTE[1]*(G@H);s[(fn@AX.T)<VOTE[2]]=-9;s[np.arange(len(f)),s0.argmax(1)]=np.maximum(s[np.arange(len(f)),s0.argmax(1)],-1)
    l=s.argmax(1);z=l[a]==l[b];cc=connected_components(coo_matrix((np.ones(z.sum()),(a[z],b[z])),shape=(len(f),)*2),directed=False)[1]
    key=(cc[:,None]*len(v)+f).ravel();u,i=np.unique(key,return_inverse=True);vi=u%len(v);ch=u//len(v);P=v[vi];ax=np.zeros(ch.max()+1,int);ax[cc]=l;ax=ax[ch];top=(P[:,1]>TOP[0])&(np.abs(P[:,0]-TOP[1])<.12);uv=np.where((ax<2)[:,None],P[:,[2,1]],np.where((ax<4)[:,None],P[:,[0,2]],P[:,[0,1]]));big=np.bincount(ch,top)/np.bincount(ch)>.55;return uv*np.where(big[ch],1.9,1.)[:,None],i.reshape(-1,3),ch,vi
def pack_uv(ms):
    """lay the pieces out in rows, tallest first, as large as they fit"""
    B=[]
    for j,(uv,f,ch) in enumerate(ms):
        for c in np.unique(ch):q=uv[ch==c];lo=q.min(0);w=q.max(0)-lo;t=w[0]>w[1];B.append((j,c,lo,w[::-1] if t else w,t))
    B.sort(key=lambda b:-b[3][1]);pad=2.6/TILE
    def lay(k):
        x=y=h=0.;R=[]
        for b in B:
            w=b[3]*k+pad
            if x+w[0]>1:x=0.;y+=h;h=0.
            R.append((x+pad/2,y+pad/2));x+=w[0];h=max(h,w[1])
            if w[0]>1 or y+h>1:return None
        return R
    lo,hi=.05,8.
    for _ in range(30):
        k=(lo+hi)/2
        if lay(k):lo=k
        else:hi=k
    R=lay(lo);out=[np.zeros_like(uv) for uv,_,_ in ms]
    for b,r in zip(B,R):
        j,c,o,_,t=b;m=ms[j][2]==c;q=(ms[j][0][m]-o)*lo;out[j][m]=(q[:,::-1] if t else q)+r
    return out
def skin(P,h=.0052,off=.0042):
    """one clean outer surface round everything: what is folded away inside a figure is left out"""
    from scipy.ndimage import label,gaussian_filter
    from skimage.measure import marching_cubes
    lo=P.min(0)-4*h;k=np.ceil((P.max(0)+4*h-lo)/h).astype(int)+1;g=np.stack(np.meshgrid(*[np.arange(a) for a in k],indexing='ij'),-1).reshape(-1,3)*h+lo;d=cKDTree(P).query(g,distance_upper_bound=3*h,workers=1)[0].reshape(k);d[~np.isfinite(d)]=3*h
    free,_=label(d>off);out=free==free[0,0,0];D=np.where(out|(d<=off),d-off,-(off+.5*h));D=gaussian_filter(D,.55);v,f,_,_=marching_cubes(D,0.,spacing=(h,)*3);v=v+lo;f=f[:,::-1];nn=normals(v,f)
    if ((v-v.mean(0))*nn).sum()<0:f=f[:,::-1];nn=-nn
    return v-nn*off*.8,f
def light(n):
    H,q=load(n);V=q['p'].reshape(-1,3)/65535*H['span']+np.array(H['lo']);N=q['n'].reshape(-1,3)/127;U=q['u'].reshape(-1,2)/65535;F=q['i'].reshape(-1,3).astype(int);nb=len(H['bones']);W=np.zeros((len(V),nb));np.add.at(W,(np.arange(len(V))[:,None],q['b'].reshape(-1,4)),q['w'].reshape(-1,4)/255)
    T=np.array(Image.open(io.BytesIO(q['t'].tobytes())).convert('RGB').resize((1024,1024),Image.BOX));s=1024;_,fi,ba=raster(np.stack([U[:,0]*s,(1-U[:,1])*s],1),np.zeros(len(U)),F,s,s);k=fi>=0;t=F[fi[k]];w=np.c_[ba[k],1-ba[k].sum(1)][...,None];P=(V[t]*w).sum(1);PN=(N[t]*w).sum(1);PC=T[k].astype(float)
    parts=[(V,F,W,WANT[n in PETS],0)]
    if 'ep' in q: # glasses and the like come as a piece of their own
        eV=q['ep'].reshape(-1,3)/65535*H['span']+np.array(H['lo']);eF=q['ei'].reshape(-1,3).astype(int);eC=q['ec'].reshape(-1,3).astype(float);eW=np.zeros((len(eV),nb));eW[:,H['extraBone']]=1;parts.append((eV,eF,eW,WANT[2],1));eT=cKDTree(eV)
    head=[b[0] for b in H['bones']].index('head');neck=H['bones'][head][3];TOP[:]=[neck+.02,H['bones'][head][2]];out=[]
    for V_,F_,W_,want,kind in parts:
        v,f=skin(P,STEP,OFF) if not kind else weld(V_,F_)
        if not kind: # the head keeps more of its shape than the clothes do
            v=v.copy();up=np.clip((v[:,1]-neck)/.02,0,1)[:,None]*1;c=np.array([H['bones'][head][2],neck,H['bones'][head][4]]);big=1+.8*up;v=c+(v-c)*big
        for a in(4,6,8):
            if len(f)>want*1.08:v,f=fs.simplify(np.ascontiguousarray(v,np.float32),np.ascontiguousarray(f,np.int32),target_count=want,agg=a)
        v=np.asarray(v,float)
        if not kind:up=np.clip((v[:,1]-neck)/.034,0,1)[:,None];v=c+(v-c)/(1+.8*up)
        d,i=cKDTree(V_).query(v,k=4);x=1/(d+1e-4);ww=(W_[i]*x[...,None]).sum(1)/x.sum(1,keepdims=True);out.append((v,f.astype(int),ww,normals(v,f.astype(int)),kind))
    out=[(v,f,w,n_,k_)+flatten(v,f,n_) for v,f,w,n_,k_ in out];at=pack_uv([(o[5]*(1. if not o[4] else .5),o[6],o[7]) for o in out])
    rv,rn,ru,rw,rf=[],[],[],[],[];o=0;pic=np.zeros((TILE,TILE,3),np.float32);have=np.zeros((TILE,TILE),bool);tr=cKDTree(np.c_[P,PN*.02])
    flat_=[(o[8],o[6]) for o in out]
    for j,(v,f,ww,nn,kind,*_) in enumerate(out):
        vi,ff,uv=flat_[j][0],flat_[j][1],at[j];_,fi,ba=raster(uv*TILE,np.zeros(len(uv)),ff,TILE,TILE);k=fi>=0;t=ff[fi[k]];x=np.c_[ba[k],1-ba[k].sum(1)][...,None];p=(v[vi][t]*x).sum(1)
        if kind:c=eC[eT.query(p)[1]]
        else:pn=(nn[vi][t]*x).sum(1);pn/=n3(pn,axis=1,keepdims=True)+1e-9;d,i=tr.query(np.c_[p,pn*.02],k=6);g=1/(d+.0015)**2;c=(PC[i]*g[...,None]).sum(1)/g.sum(1,keepdims=True)
        pic[k]=c;have|=k;rv.append(v[vi]);rn.append(nn[vi]);ru.append(uv);rw.append(ww[vi]);rf.append(ff+o);o+=len(vi)
    _,lb=cv2.distanceTransformWithLabels((~have).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);lut=np.zeros((lb.max()+1,3),np.float32);lut[lb[have]]=pic[have];return n,H,*map(np.concatenate,(rv,rn,ru,rw,rf)),lut[lb].clip(0,255).astype(np.uint8)
def pack(k,L):
    who=list(SPOTS[k]) if k!='map' else sorted(L);cols=int(np.ceil(np.sqrt(len(who))));rows=int(np.ceil(len(who)/cols));A=np.zeros((rows*TILE,cols*TILE,3),np.uint8);P={x:[] for x in'pnubwi'};people=[];o=0
    for j,n in enumerate(who):
        _,H,V,N,U,W,F,pic=L[n];x,y=j%cols,j//cols;A[y*TILE:(y+1)*TILE,x*TILE:(x+1)*TILE]=pic;lo=V.min(0);span=float((V-lo).max());u=np.stack([(x+U[:,0].clip(.002,.998))/cols,1-(y+U[:,1].clip(.002,.998))/rows],1);t=np.argsort(-W,1)[:,:4 if k!='map' else 2];w=np.take_along_axis(W,t,1);w/=w.sum(1,keepdims=True)
        P['p'].append(np.round((V-lo)/span*65535).astype('<u2'));P['n'].append(np.round(N*127).astype('i1'));P['u'].append(np.round(u*65535).astype('<u2'));P['b'].append(t.astype('u1'));P['w'].append(np.round(w*255).astype('u1'));P['i'].append((F+o).astype('<u4'))
        s=SPOTS[k][n] if k!='map' else 0;people.append(dict(id=n,**(dict(at=[s[0],s[1]],turn=s[2],floor=s[3] if len(s)>3 else 0) if s else dict(view=round(H['view'],3))),count=len(V),lo=lo.round(5).tolist(),span=round(span,5),bones=H['bones'],hello=H['hello'],**({'run':RUN[k]} if H['hello']=='run' and k in RUN else {})));o+=len(V)
    assert o<65536;b=io.BytesIO();Image.fromarray(A).save(b,'WEBP',quality=84,method=6);P={x:np.concatenate(v).ravel() for x,v in P.items()};P['i']=P['i'].astype('<u2');P['t']=np.frombuffer(b.getvalue(),'u1');blob=b'';head=dict(high=HIGH.get(k),people=people,parts={})
    for x,a in P.items():
        while len(blob)%4:blob+=b'\0'
        head['parts'][x]=[len(blob),a.size];blob+=a.tobytes()
    h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);os.makedirs(f'{ROOT}/src/crowds',exist_ok=True);open(f'{ROOT}/src/crowds/{k}.bin','wb').write(struct.pack('<I',len(h))+h+blob);print(k,len(who),'people',P['i'].size//3,'triangles',o,'points',round((len(h)+len(blob))/1024),'KB',A.shape,flush=True)
if __name__=='__main__':
    far=sys.argv[1:]==['map']
    if far:TILE,WANT,OFF,VOTE=160,(480,720,36),.0078,(30,.9,.02)
    ks=['map'] if far else [int(a) for a in sys.argv[1:]] or list(range(6));need=sorted({n for k in range(6) if far or k in ks for n in SPOTS[k]});cache='/tmp/crowd-map' if far else '/tmp/crowd';os.makedirs(cache,exist_ok=True);import pickle
    todo=[n for n in need if not(os.path.exists(f'{cache}/{n}.pkl') and os.path.getmtime(f'{cache}/{n}.pkl')>max(os.path.getmtime(f'{ROOT}/src/people/{n}.bin'),os.path.getmtime(__file__)))]
    with Pool(2) as p:
        for r in p.imap_unordered(light,todo):pickle.dump(r,open(f'{cache}/{r[0]}.pkl','wb'))
    L={n:pickle.load(open(f'{cache}/{n}.pkl','rb')) for n in need}
    for k in ks:pack(k,L)
