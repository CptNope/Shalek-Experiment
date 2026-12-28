"""shrink.py : smaller copies of the portrait, place and team files for the web, in src/small/.

The files in src/people, src/areas and src/crowds stay the originals. Browsers get the small copies, and fall back to an
original if they cannot read AVIF pictures. Run it again after changing an original; `npm test` checks that none is stale."""
import sys,os,io,json,struct,hashlib,zlib,glob,numpy as np,meshoptimizer as mo
from multiprocessing import Pool
from PIL import Image
ROOT=os.path.abspath(os.path.join(os.path.dirname(__file__),'..'))
K=dict(p='<u2',n='i1',u='<u2',b='u1',w='u1',i='<u2',c='u1',ep='<u2',ec='u1',ei='<u2',t='u1');PER=dict(p=3,n=3,u=2,b=4,w=4,c=1);NAME={'<u2':'u16','i1':'i8','u1':'u8','<u4':'u32'}
class Box:
    def __init__(s):s.list=[];s.blob=b''
    def put(s,entry,b):s.list.append([entry[0],len(s.blob),*entry[1:]]);s.blob+=b;return len(s.list)-1
def raw(box,a,dt):
    while len(box.blob)%4:box.blob+=b'\0'
    return box.put(('raw',int(a.size),1,NAME[dt],0),a.astype(dt).tobytes())
def points(box,A,dt,shift):
    """steps between neighbours, folded so small steps either way are small numbers"""
    n,k=A.shape;full=65536 if dt=='<u2' else 256;A=A.astype(int)
    if shift:A=np.minimum((A+(1<<shift-1))>>shift,(full>>shift)-1)
    D=np.diff(A,axis=0,prepend=0);D=(D+full//2)%full-full//2;Z=np.where(D<0,-2*D-1,2*D).T.ravel();b=(Z&255).astype('u1').tobytes()
    if dt=='<u2':b+=(Z>>8).astype('u1').tobytes()
    return box.put(('points',n,k,NAME[dt],shift),b)
def order(idx,nv):
    """triangles in strips, points in the order they are first used"""
    out=np.zeros(len(idx),np.uint32);mo.optimize_vertex_cache_strip(out,idx.astype(np.uint32),len(idx),nv);u,f=np.unique(out,return_index=True);o=u[np.argsort(f)];ren=np.full(nv,-1);ren[o]=np.arange(len(o));return ren[out],o
def corners(box,I,wide=False):
    nxt=np.maximum.accumulate(np.r_[-1,I])[:-1]+1;c=nxt-I;assert (c>=0).all();b=(c&255).astype('u1').tobytes()+((c>>8)&255).astype('u1').tobytes()
    if wide:b+=((c>>16)&255).astype('u1').tobytes()
    return box.put(('corners',len(I),1,'u32' if wide else 'u16',0),b)
def picture(box,b,q):
    im=Image.open(io.BytesIO(bytes(b)));best=bytes(b)
    if im.width*im.height>4e4:
        o=io.BytesIO();im.save(o,'AVIF',quality=q,speed=5)
        if len(o.getvalue())<len(best)*.93:best=o.getvalue()
    return raw(box,np.frombuffer(best,'u1'),'u1')
SHIFT=dict(p=3,u=3,n=0,b=0,w=0,c=0)
def mesh(box,q,shift,groups=None):
    """`groups` are point ranges that must stay together and in order"""
    nv=len(q['p'])//3;idx=q['i'].astype(int);I=[];O=[];base=0
    for a,b in groups or [(0,nv)]:
        f=idx.reshape(-1,3);m=(f[:,0]>=a)&(f[:,0]<b);i,o=order((f[m]-a).ravel(),int(b-a));assert len(o)==b-a or not groups,'unused points';I.append(i+base);O.append(o+a);base+=len(o)
    I=np.concatenate(I);O=np.concatenate(O);out={'i':corners(box,I,len(O)>65535)}
    for k in 'pnubwc':
        if k in q:n=len(q[k])//nv;out[k]=points(box,q[k].reshape(nv,n)[O],K[k],shift[k])
    return out
def read(f):
    d=open(f,'rb').read();k=struct.unpack('<I',d[:4])[0];return d,json.loads(d[4:4+k]),4+k
def save(f,d,head,box):
    o=json.dumps({'small':box.list,'head':head},separators=(',',':')).encode();o+=b' '*(-len(o)%4);g=f'{ROOT}/src/small/{os.path.relpath(f,ROOT+"/src")}';os.makedirs(os.path.dirname(g),exist_ok=True);b=struct.pack('<I',len(o))+o+box.blob;c=zlib.compressobj(9,zlib.DEFLATED,-15);b=b'TINY'+c.compress(b)+c.flush();open(g,'wb').write(b);return os.path.relpath(f,ROOT+'/src'),len(zlib.compress(d,6)),len(b)
def one(f):
    d,H,at=read(f);box=Box();H=dict(H);H['of']=hashlib.sha256(d).hexdigest()[:12]
    if '/areas/' in f:
        get=lambda e,dt:np.frombuffer(d[at+e[0]:],dt,e[1]);H['models']=[{**{k:v for k,v in m.items() if k not in 'pnuic'},**mesh(box,{k:get(m[k],K[k]) for k in 'pnuic' if k in m},dict(SHIFT,p=2,u=2))} for m in H['models']];H['pictures']=[picture(box,get(e,'u1'),66) for e in H['pictures']]
    else:
        q={k:np.frombuffer(d[at+o:],K[k],c) for k,(o,c) in H['parts'].items()};g=None
        if '/crowds/' in f:c=np.cumsum([0]+[p['count'] for p in H['people']]);g=list(zip(c[:-1],c[1:]))
        P=mesh(box,{k:v for k,v in q.items() if k in 'pnubwi'},SHIFT,g)
        for k in ('ep','ec','ei'):
            if k in q:P[k]=raw(box,q[k],K[k])
        P['t']=picture(box,q['t'],62 if '/people/' in f else 66);H['parts']=P
    return save(f,d,H,box)
if __name__=='__main__':
    want=sys.argv[1:] or ['people','areas','crowds'];F=[f for w in want for f in sorted(glob.glob(f'{ROOT}/src/{w}/*.bin'))];T={}
    with Pool(2) as p:
        for f,a,b in p.imap_unordered(one,F):k=f.split('/')[0];x=T.setdefault(k,[0,0,0]);x[0]+=1;x[1]+=a;x[2]+=b
    for k,(n,a,b) in T.items():print(k,n,'files, sent as',round(a/n/1024),'KB before and',round(b/n/1024),'KB now, on average')
