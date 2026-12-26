"""touches.py : small repairs for one person at a time, used by neckfit.py.  shape(n,s) edits the mesh or adds pieces, paint(n,s,part,P,NN,x,lab) edits colours.
s holds the builder's own variables: oV oF hF bF hV (points and triangles), C_ L_ m (colour, Lab and middle of each triangle), base, axis, chin, SK"""
import numpy as np
from scipy.spatial import cKDTree
n3=np.linalg.norm
def ribbon(path,side,w,t):
    """a flat strap: a box swept along a path; `side` is the direction of its width at each point"""
    path=np.asarray(path,float);d=np.gradient(path,axis=0);d/=n3(d,axis=1,keepdims=True);s=side-d*(side*d).sum(1,keepdims=True);s/=n3(s,axis=1,keepdims=True);o=np.cross(d,s)
    V=np.concatenate([path+s*w/2*a+o*t/2*b for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]);k=len(path);F=[]
    for e in range(4):
        f=(e+1)%4
        for i in range(k-1):F+=[[e*k+i,f*k+i,f*k+i+1],[e*k+i,f*k+i+1,e*k+i+1]]
    F+=[[0,2*k,k],[0,3*k,2*k],[k-1,2*k-1,3*k-1],[k-1,3*k-1,4*k-1]];F=np.array(F)
    c=path.mean(0);n=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);i=F[:,0]%k;q=(V[F].mean(1)-path[i]);
    if (n*q).sum()<0:F=F[:,::-1]
    return V,F
def flat(col,s):return lambda P,N:s['shadow'](np.array(col,float),N)
def racket(s):
    m,L=s['m'],s['L_'];g=(L[:,1]<-6)&(L[:,2]>1)&(m[:,0]<.02)&(m[:,1]>.2)&(m[:,2]<.07);q=m[g];c=np.median(q,0);q=q[n3(q-c,axis=1)<.14];c=q.mean(0);W=np.linalg.svd(q-c,full_matrices=False)[2]
    if W[2][0]>0:W[2]=-W[2] # the third axis points away from his head
    p=(q-c)@W.T;lo,hi=np.percentile(p[:,:2],.7,axis=0),np.percentile(p[:,:2],99.3,axis=0);c=c+((lo+hi)/2)@W[:2];return c,W,(hi-lo)/2
def shape(n,s):
    oV,hV=s['oV'],s['hV'];add=[]
    if n==22: # two straps over the shoulder, down into the bag
        bV=oV[np.unique(s['bF'])]
        for x0,x1 in((-.108,-.070),(-.126,-.086)):
            ys=np.array([.150,.262]);xs=lambda y:np.interp(y,ys,[x0,x1]);z=(np.abs(bV[:,0]-xs(bV[:,1]))<.012)&(bV[:,1]>.13)&(bV[:,1]<.30);q=bV[z];cz=(np.percentile(q[:,2],3)+np.percentile(q[:,2],97))/2;c=np.array([.165,cz]);a=np.arctan2(q[:,1]-c[0],q[:,2]-c[1]);r=n3(q[:,1:]-c,axis=1);A=np.linspace(-.35,np.pi+.35,34)
            rr=np.array([np.percentile(r[np.abs(a_-(np.where(a<-1.5,a+2*np.pi,a)))<.16],88) if (np.abs(a_-(np.where(a<-1.5,a+2*np.pi,a)))<.16).sum()>3 else np.nan for a_ in A]);ok=~np.isnan(rr);rr=np.interp(A,A[ok],rr[ok])
            for _ in range(3):rr=np.convolve(np.pad(rr,1,'edge'),[.25,.5,.25],'valid')
            rr=rr+.0035;y=c[0]+np.sin(A)*rr;h_=np.cos(A)*rr;h_[A<.42]=np.minimum(h_[A<.42],np.interp(.42,A,h_));h_[A>2.75]=np.maximum(h_[A>2.75],np.interp(2.75,A,h_));path=np.c_[xs(y),y,c[1]+h_];path=path[y>.148];add.append(('strap',*ribbon(path,np.tile([1.,.25,0],(len(path),1)),.0125,.0032),'body',flat((233,194,150),s)))
    if n==22: # one leash all the way to the dog, instead of an end hanging in the air
        F=s['bF'];m=oV[F].mean(1);L=s['LAB'](s['TINT'](F));s['bF']=F[~((m[:,1]<-.024)&(m[:,1]>-.14)&(m[:,2]>.050)&(m[:,0]<.045)&(L[:,0]<56))]
        d=oV[np.unique(s['bF'])];z=(np.hypot(d[:,0]+.070,d[:,2]-.100)<.014)&(d[:,1]<-.2);e=np.array([-.070,d[z][:,1].max()-.002,.100]);a=np.array([.040,-.016,.106]);k=np.array([.010,e[1]+.020,.128]);u=np.linspace(0,1,20)[:,None];path=(1-u)**2*a+2*u*(1-u)*k+u*u*e;print('leash to',e.round(3));V_,F_=ribbon(path,np.tile([1.,0,.3],(20,1)),.0052,.0040);add.append(('leash',V_,F_,'body',flat((106,60,70),s),np.tile(u[:,0],4)))
    if n==14: # the back of the bob ends in one clean line
        u=np.unique(s['hF']);v=hV[u];z=v[:,2]<s['c'].get('trim_z',-.030);yl=np.percentile(v[z][:,1],1)+s['c'].get('trim',.024);cl=z&(v[:,1]<yl);t=np.clip((s['c'].get('trim_z',-.030)-v[:,2])/.02,0,1);hV[u[cl],1]=(v[:,1]+(yl-v[:,1])*t)[cl];F=s['hF'];y=hV[F][:,:,1];s['hF']=F[~((np.ptp(y,axis=1)<1e-6)&(hV[F][:,:,2].max(1)<s['c'].get('trim_z',-.030)))];print('trim',round(yl,3),int(cl.sum()))
    if n==34: # an open racket with a whole rim and strings, in place of a green sheet
        c,W,_=racket(s);c=c+.021*W[0];h=np.array([.0885,.068]);loc=lambda P:(P-c)@W.T
        for k in('bF','hF'):
            F=s[k];p=loc(oV[F].mean(1));r=n3(p[:,:2]/h,axis=1);L=s['LAB'](s['TINT'](F));nk_=p[:,0]<-.052;s[k]=F[~((r<np.where(nk_,1.0,1.28))&(np.abs(p[:,2])<np.where(nk_,.034,.05))&(L[:,1]<np.where(nk_,-2,-1))&(L[:,2]>np.where(nk_,-3.5,-4.5))&(L[:,0]<48))]
        u=np.unique(s['hF']);p=loc(hV[u]);r=n3(p[:,:2]/h,axis=1);e=np.maximum(p[:,2],0);k=(e-.007*(1-np.exp(-e/.007)))*np.clip((1.2-r)/.12,0,1)*(p[:,2]<.06);hV[u]-=k[:,None]*W[2];c=c+.0095*W[2]
        th=np.linspace(0,2*np.pi,49)[:-1];ph=np.arange(7)*2*np.pi/7;d=np.stack([np.cos(th)*h[0],np.sin(th)*h[1]],1);o=np.stack([np.cos(th)/h[0],np.sin(th)/h[1]],1);o/=n3(o,axis=1,keepdims=True)
        V=np.concatenate([c+(d+o*.0062*np.cos(f))@W[:2]+.0085*np.sin(f)*W[2] for f in ph]);F=[]
        for a in range(7):
            for b in range(48):A_,B_,C_,D_=a*48+b,a*48+(b+1)%48,((a+1)%7)*48+(b+1)%48,((a+1)%7)*48+b;F+=[[A_,B_,C_],[A_,C_,D_]]
        F=np.array(F);N=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]);ctr=c+np.tile(d,(7,1))@W[:2]
        if (N*(V[F].mean(1)-ctr[F].mean(1))).sum()<0:F=F[:,::-1]
        add.append(('rim',V,F,'body',flat((40,62,48),s)));V_=[];F_=[];o=0
        for ax,num in((0,14),(1,11)):
            for e in np.linspace(-.88,.88,num):
                l=np.sqrt(max(.97**2-e*e,0));a=np.zeros((2,3));a[:,ax]=e*h[ax];a[:,1-ax]=np.array([-l,l])*h[1-ax];a[:,2]=.0006*(1 if ax else -1);P=c+a@W;v,f=ribbon(P,np.tile(W[ax],(2,1)),.0012,.0009);V_.append(v);F_.append(f+o);o+=len(v)
        add.append(('strings',np.concatenate(V_),np.concatenate(F_),'body',flat((222,226,222),s)))
    return add
def paint(n,s,part,p,nn,x,l):
    sh=s['shadow'];rad=n3((p-s['axis'](np.maximum(p[:,1],s['base'])))[:,[0,2]],axis=1);skin=(np.abs(l[:,1]-s['SKL'][1])<12)&(l[:,2]>5)&(l[:,0]>s['SKL'][0]-38)
    def put(z,col):x[z]=sh(np.array(col,float),nn[z])
    if part=='body':
        if n==22:
            tan=(l[:,2]>6)&(l[:,0]>35);put(tan&(p[:,0]<-.034)&(p[:,1]>.158)&(p[:,1]<.30)&~((p[:,1]<.166)&(p[:,2]>.0)),(97,160,217));put((p[:,1]<-.05)&(p[:,1]>-.40)&(l[:,1]>3)&(l[:,0]<45)&(p[:,2]<.075)&(p[:,0]<.03)&(p[:,0]>-.12),(41,41,41))
        if n==34:put(skin&(rad<.10)&(p[:,1]>s['base']-.06)&(p[:,2]<s['axis'](p[:,1])[:,2]+.01),(47,60,70))
        if n==36:put(skin&(p[:,1]>s['base']-.05)&(l[:,2]>7)&(rad<.09)&(nn[:,2]<.35),(222,122,150))
        if n==37:
            white=(np.abs(l[:,1])<9)&(np.abs(l[:,2])<12)&(l[:,0]>52)&(p[:,1]>-.02)&(p[:,1]<s['base']+.03);put(white&(nn[:,2]<.15),(238,240,243))
            put(skin&(rad<.11)&(p[:,1]>s['base']-.06)&(nn[:,2]<.25),(238,240,243))
            pd=(l[:,0]<62)&(np.abs(p[:,0]-s['pend'][0])<.02)&(np.abs(p[:,1]-s['pend'][1])<.024)&(p[:,2]>.06) if s.get('pend') is not None else np.zeros(len(p),bool);put(pd,(112,190,168))
            limb=(l[:,1]>6)&(l[:,2]>8)&(l[:,0]>35)&(l[:,0]<s['SKL'][0]-8)&(p[:,1]<s['base']-.05);k=np.where(limb)[0];x[k]=.2*x[k]+.8*sh(s['SK'],nn[k])
    return x
