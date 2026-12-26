"""trees.py : leafy blobs as clusters of balls that fill the drawn outline exactly, painted with the drawing itself"""
import numpy as np,cv2,trimesh
BALL=trimesh.creation.icosphere(subdivisions=1);LOW=trimesh.creation.icosphere(subdivisions=1)
def balls(mask,cap,small=6.,cover=.72,most=60,open_top=False):
    top=50 if open_top else 1;q=np.pad(mask,1).astype(np.uint8);q=np.vstack([np.repeat(q[1:2],top-1,0),q]) if open_top else q;d=cv2.distanceTransform(q,cv2.DIST_L2,5)[top:-1,1:-1];out=[];d=d.copy();full=d.copy();yy,xx=np.mgrid[:mask.shape[0],:mask.shape[1]]
    while len(out)<most:
        y,x=np.unravel_index(d.argmax(),d.shape);r=full[y,x]
        if d[y,x]<small:break
        r=min(r,cap);out.append((x,y,r));d[(xx-x)**2+(yy-y)**2<(r*cover)**2]=0
    return out
def grow(mask,B,sin,cos,tall):
    """height of each ball: as far up as the leaves below it reach, but no taller than `tall`; the rest goes into depth"""
    H=mask.shape[0];out=[]
    for x,y,r in B:
        q=int(y)
        while q+1<H and mask[q+1,int(x)]:q+=1
        e=min(q-y,tall);out.append((x,y,r,max(e,r*cos*.72)))
    return out
def _mc(D,h):
    from skimage.measure import marching_cubes
    v,f,_,_=marching_cubes(D,0.,spacing=(h,h,h));return v,f[:,::-1]
def solid(B,sin,cos,per=52,rough=.13):
    """one leafy crown: the balls melted together, with tufts on the surface. Points as drawn, smooth normals, and the pixel each point is painted with"""
    import fast_simplification as fs
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    C=np.array([(x,e/cos,(y+e)/sin,r) for x,y,r,e in B],float);C[:,3]*=1.0;md=float(np.median(C[:,3]));sm=max(1.2,.17*md);h=max(1.6,md/5.2)
    # balls that touch belong together; each group gets a grid of its own
    n=len(C);d=np.linalg.norm(C[:,None,:3]-C[None,:,:3],axis=2)<(C[:,None,3]+C[None,:,3])*1.04;g=connected_components(coo_matrix(d),directed=False)[1];P,N,T,F=[],[],[],[];o=0
    for q in range(g.max()+1):
        c=C[g==q];lo=(c[:,:3]-c[:,3:]).min(0)-3*h;hi=(c[:,:3]+c[:,3:]).max(0)+3*h;lo[1]=max(lo[1],-4*h);k=np.ceil((hi-lo)/h).astype(int)+1;S=np.zeros(k,np.float32);ax=[lo[i]+np.arange(k[i])*h for i in range(3)]
        for x,y,z,r in c:
            w=r+4.5*sm;a=[slice(max(0,int((p-w-l)/h)),int((p+w-l)/h)+2) for p,l in zip((x,y,z),lo)];X,Y,Z=np.meshgrid(*[ax[i][a[i]] for i in range(3)],indexing='ij',sparse=True);S[tuple(a)]+=np.exp(-(np.sqrt((X-x)**2+(Y-y)**2+(Z-z)**2)-r*.985)/sm)
        X,Y,Z=np.meshgrid(*ax,indexing='ij',sparse=True);D=-sm*np.log(S+1e-9);l=2*np.pi/(md*1.25);tuft=np.sin(X*l+1.3*np.sin(Z*l*.7))*np.sin(Y*l*1.1+1.1*np.sin(X*l*.6))*np.sin(Z*l+1.2*np.sin(Y*l*.8));D=D+rough*md*(tuft.astype(np.float32)+.15);D=np.maximum(D,-(Y+1.2*h))
        D=np.pad(D,1,constant_values=9.)
        if D.min()>=0:continue
        v,f=_mc(D,h);v=v+lo-h;m=max(40,int(per*len(c)**.93))
        for agg in(5,7,9): # some shapes need a firmer hand to get down to the number asked for
            if len(f)>m*1.15:v,f=fs.simplify(np.ascontiguousarray(v,np.float32),np.ascontiguousarray(f,np.int32),target_count=m,agg=agg)
        v=v.astype(float);fn=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);
        if (fn*(v[f].mean(1)-c[:,:3].mean(0))).sum()<0:f=f[:,::-1];fn=-fn
        nn=np.zeros_like(v);[np.add.at(nn,f[:,i],fn) for i in range(3)];nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
        f=f[v[f][:,:,1].max(1)>-.6*h];u,i=np.unique(f,return_inverse=True)
        if not len(u):continue
        w=v[u];w[:,1]=np.maximum(w[:,1],-.4);P.append(w);N.append(nn[u]);T.append(np.stack([w[:,0],w[:,2]*sin-w[:,1]*cos],1));F.append(i.reshape(-1,3)+o);o+=len(u)
    return map(np.concatenate,(P,N,T,F))
