"""kit.py : small objects built from plain colours: railings, tires, planes, ducks. Units are drawing pixels, x right, y up, z toward the viewer."""
import numpy as np
from solids import ears
U=np.array([0,1.,0])
class Kit:
    def __init__(s,sin,cos):s.sin,s.cos=sin,cos;s.reset()
    def reset(s):s.P,s.N,s.C=[],[],[]
    def at(s,u,v,e):return np.array([u,e/s.cos,(v+e)/s.sin])
    def tri(s,p,n,c):s.P.append(np.asarray(p,float));s.N.append(np.asarray(n,float));s.C.append(c)
    def face(s,p,c,out=None):
        """flat polygon; `out` is a point it must face away from"""
        p=np.asarray(p,float);q=np.array([p[1]-p[0],p[2]-p[0]]);n=np.cross(*q);k=3
        while np.linalg.norm(n)<1e-9 and k<len(p):n=np.cross(p[k-1]-p[0],p[k]-p[0]);k+=1
        n/=np.linalg.norm(n)+1e-12
        if out is not None and n@(p.mean(0)-out)<0:p=p[::-1];n=-n
        for i in range(1,len(p)-1):s.tri(p[[0,i,i+1]],[n]*3,c)
    def box(s,c,ax,half,col):
        """col: one colour, or (top, side, under)"""
        c=np.asarray(c,float);ax=np.asarray(ax,float);col=col if isinstance(col,tuple) and isinstance(col[0],tuple) else (col,)*3
        for k in range(3):
            i,j=[q for q in range(3) if q!=k]
            for g in(1,-1):
                m=c+ax[k]*half[k]*g;a,b=ax[i]*half[i],ax[j]*half[j];y=(ax[k]*g)[1];s.face([m+a+b,m-a+b,m-a-b,m+a-b],col[0] if y>.6 else col[2] if y<-.6 else col[1],c)
    def ribbon(s,pts,w,h,top,side,every=0,other=None):
        """a flat rail following points along its middle"""
        p=np.asarray(pts,float);d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);r=np.cross(d,U);r/=np.linalg.norm(r,axis=1,keepdims=True);l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        for i in range(1,len(p)-1): # keep the width through sharp corners
            a,b=p[i]-p[i-1],p[i+1]-p[i];a/=np.linalg.norm(a);b/=np.linalg.norm(b);r[i]/=max(.6,np.sqrt(max(.01,(1+a@b)/2)))
        L,R=p-r*w/2,p+r*w/2;dn=U*h
        for i in range(len(p)-1):
            j=i+1;m=(p[i]+p[j])/2-dn/2;t=other if every and int(l[i]//every)%3==1 else top
            s.face([L[i],R[i],R[j],L[j]],t,m);s.face([L[i],L[j],L[j]-dn,L[i]-dn],side,m);s.face([R[i],R[j],R[j]-dn,R[i]-dn],side,m);s.face([L[i]-dn,R[i]-dn,R[j]-dn,L[j]-dn],side,m)
        for i,o in((0,p[1]),(-1,p[-2])):s.face([L[i],R[i],R[i]-dn,L[i]-dn],side,o)
    def slab(s,outline,y0,y1,top,side,frame,under=None):
        """a flat shape with thickness: outline in (forward,right), in a frame (origin,forward,right)"""
        o,f,r=frame;q=np.array([o+f*a+r*b for a,b in outline]);A,B=q+U*y0,q+U*y1;c=(A.mean(0)+B.mean(0))/2
        for t in ears(outline):s.face(B[list(t)],top,c);s.face(A[list(t)],under or side,c)
        for i in range(len(q)):j=(i+1)%len(q);s.face([A[i],A[j],B[j],B[i]],side,(A[i]+A[j])/2*.02+c*.98)
    def loft(s,rings,cols):
        """skin between rings of points; cols picks a colour from the face's normal"""
        mid=np.mean([r.mean(0) for r in rings],0)
        for a,b in zip(rings,rings[1:]):
            m=(a.mean(0)+b.mean(0))/2
            for i in range(len(a)):
                j=(i+1)%len(a);p=np.array([a[i],a[j],b[j],b[i]]);n=np.cross(p[2]-p[0],p[3]-p[1]);n=n/(np.linalg.norm(n)+1e-9);n=n if n@(p.mean(0)-m)>0 else -n;s.face(p,cols(n),m)
        for r,o in((rings[0],mid),(rings[-1],mid)):s.face(r,cols((r.mean(0)-o)/np.linalg.norm(r.mean(0)-o)),o)
    def round(s,c,ax,half,col,n=10,m=6):
        """smooth egg"""
        th=np.linspace(0,np.pi,m+1);ph=np.arange(n+1)*2*np.pi/n;ax=np.asarray(ax,float);half=np.asarray(half,float)
        g=np.array([[[np.sin(t)*np.cos(p),np.cos(t),np.sin(t)*np.sin(p)] for p in ph] for t in th]);P=np.asarray(c)+(g*half)@ax;N=(g/half)@ax;N/=np.linalg.norm(N,axis=2,keepdims=True)
        for i in range(m):
            for j in range(n):
                a,b,c_,d=(i,j),(i,j+1),(i+1,j+1),(i+1,j)
                for t in((a,b,c_),(a,c_,d)):
                    p=np.array([P[k] for k in t]);q=np.array([N[k] for k in t]);f=np.cross(p[1]-p[0],p[2]-p[0])
                    if np.linalg.norm(f)<1e-9:continue
                    if f@q.mean(0)<0:p,q=p[::-1],q[::-1]
                    s.tri(p,q,col)
    def ring(s,c,out,R,r,col,inner,n=14,m=7):
        """a tire hanging on a wall that faces `out`"""
        out=np.asarray(out,float);x=np.cross(U,out);x/=np.linalg.norm(x);G=lambda i,j:(lambda a,b:((np.cos(a)*x+np.sin(a)*U)*(R+r*np.cos(b))+out*r*np.sin(b),(np.cos(a)*x+np.sin(a)*U)*np.cos(b)+out*np.sin(b)))(i*2*np.pi/n,j*2*np.pi/m)
        for i in range(n):
            for j in range(m):
                k=[G(i,j),G(i+1,j),G(i+1,j+1),G(i,j+1)]
                if np.mean([q[1]@out for q in k])<-.55:continue
                for t in((0,1,2),(0,2,3)):
                    p=np.array([k[q][0]+c for q in t]);q=np.array([k[q][1] for q in t]);f=np.cross(p[1]-p[0],p[2]-p[0])
                    if f@q.mean(0)<0:p,q=p[::-1],q[::-1]
                    s.tri(p,q,inner if np.cos((j+.5)*2*np.pi/m)<-.3 else col)
    def take(s,**k):
        r=dict(P=np.array(s.P),N=np.array(s.N),C=list(s.C),**k);s.reset();return r
capsule=lambda half,wide,n=5:[(np.sin(a)*wide,half-wide+np.cos(a)*wide) for a in np.linspace(np.pi/2,-np.pi/2,n+1)]+[(np.sin(a)*wide,-(half-wide)-np.cos(a)*wide) for a in np.linspace(-np.pi/2,np.pi/2,n+1)]
def seaplane(k,u,v,fwd,col,prop,size=1.):
    """a biplane on floats; u,v is the water under its middle"""
    top,mid,side,dark=col;f=np.array([fwd[0],0,fwd[1]]);f/=np.linalg.norm(f);r=np.cross(f,U)*1.;o=k.at(u,v,0);z=size;F=(o,f*z,r*z)
    for y,c,sh in((74,top,0),(30,side,6)):k.slab([(a+sh,b) for a,b in capsule(238,37)],y*z,(y+9)*z,c,dark,F)
    ring=lambda a,w,lo,hi:np.array([o+(f*a+r*(w*np.cos(t)))*z+U*z*((lo+hi)/2+(hi-lo)/2*np.sin(t)) for t in np.arange(8)*2*np.pi/8+np.pi/8])
    k.loft([ring(112,17,30,62),ring(100,30,20,72),ring(60,33,18,76),ring(0,31,20,76),ring(-60,25,28,72),ring(-150,13,40,64),ring(-212,5,48,60)],lambda n:top if n[1]>.45 else side if n[1]>-.5 else dark)
    k.slab([(-160,-14),(-172,-74),(-186,-86),(-206,-82),(-216,-60),(-214,60),(-206,82),(-186,86),(-172,74),(-160,14)],52*z,58*z,mid,dark,F)
    fin=[(-150,60),(-196,140),(-214,150),(-230,144),(-222,60)];q=[[o+(f*a+r*g*3.5)*z+U*b*z for a,b in fin] for g in(1,-1)];c=np.mean(q,(0,1));k.face(q[0],mid,c);k.face(q[1],mid,c)
    for i in range(5):j=(i+1)%5;k.face([q[0][i],q[0][j],q[1][j],q[1][i]],side,c)
    for g in(1,-1):
        k.slab([(118,g*104),(108,g*104-11),(96,g*104-15),(-88,g*104-13),(-106,g*104-5),(-106,g*104+5),(-88,g*104+13),(96,g*104+15),(108,g*104+11)],-5*z,17*z,mid,dark,F)
        for a in(52,-34):k.box(o+(f*a+r*g*70)*z+U*z*26,(f,U,r),(4*z,16*z,5*z),side);k.box(o+(f*a*.7+r*g*150)*z+U*z*56,(f,U,r),(3*z,22*z,3*z),dark)
    h=o+f*118*z+U*46*z;k.round(h,(r,f,U),(9*z,12*z,9*z),prop[1],8,4)
    for a in(.35,.35+np.pi/2):
        d=r*np.cos(a)+U*np.sin(a);e=np.cross(d,f)
        for g in(1,-1):q=np.array([h+(d*g*l+e*w)*z for l,w in((6,-4),(20,-11),(40,-12),(50,-5),(50,5),(40,12),(20,11),(6,4))]);k.face(q+f*3*z,prop[0],h-f*9);k.face(q-f*1*z,prop[0],h+f*9)
def duck(k,u,v,s,fwd,col=((214,183,48),(168,122,26))):
    f=np.array([fwd[0],0,fwd[1]]);f/=np.linalg.norm(f);r=np.cross(f,U);o=k.at(u,v,0);A=(f,U,r)
    k.round(o+U*8*s,A,(27*s,15*s,17*s),col[0],8,5);k.round(o+f*15*s+U*33*s,A,(13*s,13*s,12*s),col[0],8,5);k.round(o-f*26*s+U*17*s,A,(9*s,6*s,8*s),col[0],6,3);k.round(o+f*29*s+U*30*s,A,(8*s,3.5*s,6*s),col[1],6,3)
def bar(k,p,q,w,h,col):
    """a beam between two points"""
    p,q=np.asarray(p,float),np.asarray(q,float);d=q-p;l=np.linalg.norm(d);d/=l;r=np.cross(d,U if abs(d[1])<.98 else np.array([1.,0,0]));r/=np.linalg.norm(r);k.box((p+q)/2,(d,np.cross(r,d),r),(l/2,h/2,w/2),col)
def can(k,c,r,h,col,n=10,r2=None):
    """a drum standing on c"""
    c=np.asarray(c,float);a=np.arange(n)*2*np.pi/n;R=np.stack([np.cos(a),0*a,np.sin(a)],1);A,B=c+R*r,c+R*(r2 or r)+U*h;m=c+U*h/2;top,side=col if isinstance(col[0],tuple) else (col,col)
    k.face(B,top,m)
    for i in range(n):j=(i+1)%n;k.face([A[i],A[j],B[j],B[i]],side,m)
def parasol(k,foot,tip,r,h,cols,pole,n=8):
    foot,tip=np.asarray(foot,float),np.asarray(tip,float);d=(tip-foot)/np.linalg.norm(tip-foot);x=np.cross(d,[0,0,1.]);x/=np.linalg.norm(x);y=np.cross(d,x);bar(k,foot,tip+d*10,7,7,pole)
    ring=lambda q,z:[tip-d*h*z+(x*np.cos(a)+y*np.sin(a))*r*q for a in np.arange(n)*2*np.pi/n]
    A,B,C=ring(.55,.24),ring(.88,.62),ring(1.,1.)
    for i in range(n):
        j=(i+1)%n;c=cols[i%2]
        for f in([tip,A[i],A[j]],[A[i],B[i],B[j],A[j]],[B[i],C[i],C[j],B[j]]):k.face(f,c,tip-d*h*1.5);k.face(f,tuple(int(v*.72) for v in c),tip+d*h*9)
def palm(k,foot,head,size,trunk,leaves,n=7,nuts=True,turn=0.):
    foot,head=np.asarray(foot,float),np.asarray(head,float);T=np.linspace(0,1,6);bend=np.array([(head-foot)[2],0,-(head-foot)[0]])*0;P=[foot+(head-foot)*t+U*0+np.array([np.sin(t*np.pi)*7,0,0])*np.sign(foot[0]-head[0]+.1) for t in T]
    rings=[np.array([p+np.array([np.cos(a),0,np.sin(a)])*(13-5*t)*size/80 for a in np.arange(7)*2*np.pi/7]) for p,t in zip(P,T)]
    for i,(a,b) in enumerate(zip(rings,rings[1:])):k.loft([a,b],lambda q,i=i:trunk[i%2])
    for i in range(n):
        a=turn+i*2*np.pi/n;d=np.array([np.cos(a),0,np.sin(a)]);s=np.cross(d,U);L=size*(1+.12*np.sin(i*2.3));up=.30+.16*np.cos(i*1.9);C=[head+d*L*t+U*L*(up*t*1.9-1.05*t*t) for t in(0,.25,.5,.75,1.)];Wd=[.05,.19,.23,.16,.0];c=leaves[i%len(leaves)];dk=tuple(int(v*.78) for v in c)
        for j in range(4):
            for g in(1,-1):
                q=[C[j],C[j+1],C[j+1]+(s*g-U*.45)*Wd[j+1]*L,C[j]+(s*g-U*.45)*Wd[j]*L];q=q if Wd[j+1]>0 else [q[0],q[1],q[3]];m=np.mean(q,0);k.face(q,c if g>0 else dk,m-U*50);k.face(q,dk,m+U*50)
    if nuts:
        for a in(0.4,2.2,4.3):k.round(head+np.array([np.cos(a),-.9,np.sin(a)])*size*.15,np.eye(3),(size*.14,)*3,trunk[0],7,5)
def pine(k,foot,h,r,greens,snow,seed=0,n=9):
    """a fir in tiers, with snow on its branch tips"""
    g=np.random.default_rng(seed);foot=np.asarray(foot,float);bar(k,foot,foot+U*h*.15,r*.22,r*.22,(84,62,40))
    for t in range(4):
        q=1-t*.235;y0=h*(.08+t*.20);y1=y0+h*(.36 if t<3 else .32);a=np.arange(n)*2*np.pi/n+t*.35;c=foot+U*y0
        rim=np.array([c+np.array([np.cos(x),0,np.sin(x)])*r*q*(1 if i%2 else .80)-U*(h*.035 if i%2 else 0) for i,x in enumerate(a)]);tip=foot+U*y1
        for i in range(n):
            j=(i+1)%n;k.face([tip,rim[i],rim[j]],greens[(i+t)%len(greens)],c);k.face([c+U*h*.05,rim[i],rim[j]],greens[-1],tip)
            if i%2 and g.random()<.82:s=r*(.15+.09*g.random());k.round(rim[i]*.93+tip*.07+U*s*.25,np.eye(3),(s*1.15,s*.72,s),snow,6,4)
    k.round(foot+U*h*.96,np.eye(3),(r*.17,r*.2,r*.17),snow,6,4)
def sheet(k,G,col,wrap=False,inside=None):
    """smooth surface through a grid of points; col is one colour or a function of (row, column)"""
    G=np.asarray(G,float);m,n=G.shape[:2];du=(np.roll(G,-1,1)-np.roll(G,1,1)) if wrap else np.gradient(G,axis=1);dv=np.gradient(G,axis=0);N=np.cross(du,dv);l=np.linalg.norm(N,axis=2,keepdims=True);N=N/np.maximum(l,1e-9);c=G.mean((0,1)) if inside is None else np.asarray(inside,float)
    if ((G-c)*N).sum()<0:N=-N
    bad=l[...,0]<1e-6;N[bad]=[0,1,0]
    for i in range(m-1):
        for j in range(n if wrap else n-1):
            q=(j+1)%n;ix=((i,j),(i,q),(i+1,q),(i+1,j))
            for t in((0,1,2),(0,2,3)):
                p=np.array([G[ix[a]] for a in t]);nn=np.array([N[ix[a]] for a in t]);f=np.cross(p[1]-p[0],p[2]-p[0])
                if np.linalg.norm(f)<1e-7:continue
                if f@nn.mean(0)<0:p,nn=p[::-1],nn[::-1]
                k.tri(p,nn,col(i,j) if callable(col) else col)
class Dome:
    """a rounded cover over an outline: at(a,t) with a round the rim (0..1) and t from the rim (0) to the top (1)"""
    def __init__(s,rim,high,square=1.):s.r=np.asarray(rim,float);s.c=s.r.mean(0);s.h=high;s.q=square
    def at(s,a,t,grow=1.):
        n=len(s.r);x=(a%1)*n;i=int(x);p=s.r[i%n]*(1-x+i)+s.r[(i+1)%n]*(x-i);w=np.cos(t*np.pi/2)**(1/s.q);y=np.sin(t*np.pi/2)**(1/s.q);return s.c+(p-s.c)*w*grow+U*s.h*y*grow
    def patch(s,a0,a1,t0,t1,n=10,m=4,grow=1.006):return [[s.at(a0+(a1-a0)*j/n,t0+(t1-t0)*i/m,grow) for j in range(n+1)] for i in range(m+1)]
    def all(s,n=40,m=10):return [[s.at(j/n,i/m*.999) for j in range(n)] for i in range(m+1)]
def oval(k,u,v,r,e,n=32):
    """points of a level circle; u,v is its middle as drawn at height e"""
    a=np.arange(n)*2*np.pi/n;return k.at(u,v,e)+np.stack([np.cos(a),0*a,np.sin(a)],1)*r
def hoop(k,ring,w,col):
    r=np.asarray(ring)
    for a,b in zip(r,np.roll(r,-1,0)):bar(k,a,b,w,w,col)
def sprout(k,c,r,n,long,wide,col,tip=None,seed=0,knob=0):
    """short stalks all round a ball, evenly spread"""
    g=np.random.default_rng(seed);c=np.asarray(c,float)
    for i in range(n):
        y=1-(i+.5)*2/n;a=i*2.399963+seed;s=np.sqrt(1-y*y);d=np.array([np.cos(a)*s,y,np.sin(a)*s]);x=np.cross(d,[.3,.9,.2]);x/=np.linalg.norm(x);z=np.cross(d,x);L=long*(.8+.4*g.random());q=np.arange(5)*2*np.pi/5;f=lambda h,w:c+d*h+(x*np.cos(q)[:,None]+z*np.sin(q)[:,None])*w
        A,B=f(r*.94,wide*.7),f(r+L,wide*.5);m=c+d*(r+L/2)
        for j in range(5):h=(j+1)%5;k.face([A[j],A[h],B[h],B[j]],col,m)
        if knob:k.round(c+d*(r+L),(x,d,z),(wide*knob,wide*knob*.6,wide*knob),tip or col,6,3)
        else:k.face(B,tip or col,m)
def gem(k,c,s,col,seed=0):
    g=np.random.default_rng(seed);R=np.linalg.qr(g.normal(size=(3,3)))[0];P=np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])*s*.6@R+np.asarray(c)
    for i in range(4):q=np.delete(P,i,0);k.face(q,tuple(int(v*(1-.05*i)) for v in col),P[i])
def worm(k,pts,r,col,n=7):
    """a rounded tube along points"""
    p=np.asarray(pts,float);t=np.linspace(0,1,len(p));s=np.linspace(0,1,9);p=np.stack([np.interp(s,t,p[:,i]) for i in range(3)],1);p[1:-1]=(p[:-2]+2*p[1:-1]+p[2:])/4;d=np.gradient(p,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);x=np.cross(d,[.31,.2,.93]);x/=np.linalg.norm(x,axis=1,keepdims=True);z=np.cross(d,x);w=np.array([.72,.94,1,1,1,1,1,.94,.72])*r;a=np.arange(n)*2*np.pi/n
    sheet(k,[[p[i]+(x[i]*np.cos(b)+z[i]*np.sin(b))*w[i] for b in a] for i in range(9)],col,True);
    for i,g in((0,-1),(8,1)):k.round(p[i],(x[i],d[i],z[i]),(w[i],w[i]*.8,w[i]),col,n,3)
