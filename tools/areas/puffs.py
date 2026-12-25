"""puffs.py : soft shapes painted with the drawing: balls, and flat outlines blown up like cushions.
Both face the drawing's viewpoint, so they match it from the front and stay round when turned."""
import numpy as np,cv2,trimesh
SPH=trimesh.creation.icosphere(subdivisions=2);SMALL=trimesh.creation.icosphere(subdivisions=1)
class Soft:
    """P points in space, N normals, T the drawn pixel each point is painted with, F triangles, mid its middle"""
    def __init__(s,P,N,T,F,mid,**k):s.P,s.N,s.T,s.F,s.mid=P,N,T,F,mid;s.__dict__.update(dict(glow=0,alive=1,beat=0,extra=None),**k)
def frame(sin,cos):return np.array([1,0,0.]),np.array([0,cos,-sin]),np.array([0,sin,cos])
def ball(sin,cos,x,y,r,e0=0,lift=0,squash=1.,lumps=0,seed=0,**k):
    """a ball drawn at x,y with radius r, resting on something e0 high (heights as drawn)"""
    R,U,D=frame(sin,cos);b=SPH if r>26 else SMALL;n=b.vertices;h=(r*squash+e0/cos+lift);c=np.array([x,h,(y+h*cos)/sin]);w=n*r*[1,squash,1]
    if lumps:g=np.random.default_rng(seed);q=g.normal(size=(26,3));q/=np.linalg.norm(q,axis=1,keepdims=True);w=w*(1+lumps*((n@q.T).max(1)-.9)*4)[:,None]
    return Soft(c+w,np.asarray(b.vertex_normals),np.stack([x+r*.96*(n@R),y-r*.96*(n@U)],1),b.faces.copy(),c,r=r,**k)
def cushion(sin,cos,poly,thick,e0=0,lift=0,stand=None,step=None,**k):
    """an outline blown up to `thick`. It leans back to face the viewpoint, or stands upright on ground row `stand`"""
    R,U,D=frame(sin,cos);p=np.array(poly,float);x0,y0=np.floor(p.min(0)).astype(int)-2;x1,y1=np.ceil(p.max(0)).astype(int)+3;w,h=x1-x0,y1-y0;step=step or max(5,min(14,int(min(w,h)/9)));m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[np.round(p-[x0,y0]).astype(np.int32)],1)
    d=cv2.distanceTransform(m,cv2.DIST_L2,5);c=max(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=len)[:,0].astype(float);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];n=max(10,int(l[-1]/step));rim=np.stack([np.interp(np.arange(n)/n*l[-1],l,c[:,i]) for i in(0,1)],1)
    gx,gy=np.meshgrid(np.arange(step/2,w,step),np.arange(step/2,h,step*.87));gx[1::2]+=step/2;g=np.stack([gx.ravel(),gy.ravel()],1);g=g[(g[:,0]<w-1)&(g[:,1]<h-1)];g=g[d[g[:,1].astype(int),g[:,0].astype(int)]>step*.55]
    from scipy.spatial import Delaunay
    q=np.concatenate([rim,g]);t=Delaunay(q).simplices;ce=q[t].mean(1);t=t[m[np.clip(ce[:,1],0,h-1).astype(int),np.clip(ce[:,0],0,w-1).astype(int)]>0];e1,e2=q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]];a=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];t=t[np.abs(a)>.5];a=a[np.abs(a)>.5];t[a>0]=t[a>0][:,::-1]
    dq=np.r_[np.zeros(len(rim)),d[g[:,1].astype(int),g[:,0].astype(int)]];top=np.percentile(d[m>0],96);z=thick*np.sqrt(1-(1-np.clip(dq/top,0,1))**2);uv=q+[x0,y0];mid=p.mean(0) if stand is None else np.array([p[:,0].mean(),p[:,1].max()])
    if stand is None:half=(p[:,1].max()-p[:,1].min())/2;yc=(p[:,1].max()+p[:,1].min())/2;H=half*.92+e0/cos+lift;C=np.array([(x0+x1)/2,H,(yc+H*cos)/sin]);B=C+(uv[:,[0]]-C[0])*R+(yc-uv[:,[1]])*U
    else:e=stand-uv[:,1];B=np.stack([uv[:,0],e/cos,np.full(len(uv),stand/sin)],1);C=B.mean(0)
    nn=len(q);P=np.concatenate([B+D*z[:,None],B-D*z[:,None]]);F=np.concatenate([t,t[:,::-1]+nn]);F=np.where((F>=nn)&(F-nn<len(rim)),F-nn,F);v=P[F];f=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);N=np.zeros_like(P);[np.add.at(N,F[:,i],f) for i in range(3)];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9;N[nn:nn+len(rim)]=[0,1,0]
    return Soft(P,N,np.concatenate([uv,uv]),F,C,r=top,**k)
def lay(sin,cos,poly,high,e0=0,mask=None,at=(0,0),step=None,edge=None,round_=1.,**k):
    """something lying on the ground and swelling up to `high`: every point stays on its own pixel of the drawing.
    poly is an outline, or mask an image with its corner `at`. `edge` is how far in it reaches full height."""
    if mask is None:p=np.array(poly,float);x0,y0=np.floor(p.min(0)).astype(int)-2;x1,y1=np.ceil(p.max(0)).astype(int)+3;m=np.zeros((y1-y0,x1-x0),np.uint8);cv2.fillPoly(m,[np.round(p-[x0,y0]).astype(np.int32)],1)
    else:m=np.pad(mask.astype(np.uint8),2);x0,y0=at[0]-2,at[1]-2
    h,w=m.shape;step=step or max(6,min(26,int(np.sqrt(m.sum())/16)));big=m.copy();cut=-y0+1
    if y0<0:big[:cut+1]=big[cut+1:cut+2] if cut+2<h else big[:cut+1]
    if y0<0:big=np.vstack([np.repeat(big[:1],400,0),big]);d=cv2.distanceTransform(big,cv2.DIST_L2,5)[400:]
    else:d=cv2.distanceTransform(m,cv2.DIST_L2,5)
    rims=[]
    for c in cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
        c=c[:,0].astype(float)
        if len(c)<12:continue
        l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(c,axis=0),axis=1))];n=max(8,int(l[-1]/step));rims.append(np.stack([np.interp(np.arange(n)/n*l[-1],l,c[:,i]) for i in(0,1)],1))
    rim=np.concatenate(rims);gx,gy=np.meshgrid(np.arange(step/2,w,step),np.arange(step/2,h,step*.87));gx[1::2]+=step/2;g=np.stack([gx.ravel(),gy.ravel()],1);g=g[(g[:,0]<w-1)&(g[:,1]<h-1)];g=g[d[g[:,1].astype(int),g[:,0].astype(int)]>step*.55]
    from scipy.spatial import Delaunay
    q=np.concatenate([rim,g]);t=Delaunay(q).simplices;ok=np.ones(len(t),bool)
    for a in((1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5)):c=(q[t]*np.array(a)[None,:,None]).sum(1);ok&=m[np.clip(c[:,1],0,h-1).astype(int),np.clip(c[:,0],0,w-1).astype(int)]>0 if a[0]==a[2] and a[0]==1/3 else cv2.dilate(m,np.ones((5,5)))[np.clip(c[:,1],0,h-1).astype(int),np.clip(c[:,0],0,w-1).astype(int)]>0
    t=t[ok];e1,e2=q[t[:,1]]-q[t[:,0]],q[t[:,2]]-q[t[:,0]];a=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];t=t[np.abs(a)>.5];a=a[np.abs(a)>.5];t[a>0]=t[a>0][:,::-1]
    top=edge or np.percentile(d[m>0],96);rise=lambda dd:np.sqrt(1-(1-np.clip(dd/top,0,1))**2)**round_*high;e=e0+rise(np.r_[np.zeros(len(rim)),d[g[:,1].astype(int),g[:,0].astype(int)]])
    if y0<0:e[:len(rim)]=e0+rise(np.minimum(d[np.clip(rim[:,1],0,h-1).astype(int),np.clip(rim[:,0],0,w-1).astype(int)],1e9))*(rim[:,1]<cut+6)
    uv=q+[x0,y0];P=np.stack([uv[:,0],e/cos,(uv[:,1]+e)/sin],1);v=P[t];f=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);N=np.zeros_like(P);[np.add.at(N,t[:,i],f) for i in range(3)];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9;k.setdefault('alive',0)
    s=Soft(P,N,uv,t,P.mean(0),r=top,**k);s.height=lambda x,y:e0+float(rise(d[int(np.clip(y-y0,0,h-1)),int(np.clip(x-x0,0,w-1))]));return s
def nub(sin,cos,x,y,r,e,squash=1.,lumps=0,seed=0,**k):
    """a ball whose middle is at height e where the drawing shows it, half sunk into what it sits on"""
    s=ball(sin,cos,x,y,r,0,0,squash,lumps,seed,**k);c=np.array([x,e/cos,(y+e)/sin]);s.P=s.P-s.mid+c;s.mid=c;return s
def blot(art_lab,box,test,close=9):
    """the biggest patch of matching colour inside a box, as a mask for `lay`"""
    x0,y0,x1,y1=box;m=cv2.morphologyEx(cv2.morphologyEx(test(art_lab[y0:y1,x0:x1]).astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3))),cv2.MORPH_CLOSE,np.ones((close,close)));k,l,st,_=cv2.connectedComponentsWithStats(m);return dict(mask=(l==1+st[1:,4].argmax()).astype(np.uint8),at=(x0,y0))
def spindle(x,y,a,b,turn,n=22):
    """a pointed cell outline"""
    t=np.arange(n)*2*np.pi/n;c,s=np.cos(np.radians(turn)),np.sin(np.radians(turn));p=np.sign(np.cos(t))*np.abs(np.cos(t))**.85*a;q=np.sin(t)*np.abs(np.sin(t))**.35*b;return [(x+i*c-j*s,y+i*s+j*c) for i,j in zip(p,q)]
