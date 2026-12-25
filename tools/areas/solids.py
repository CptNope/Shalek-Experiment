"""solids.py : straight-edged buildings read off an isometric drawing.

A roof is always fully visible from above, so its outline, moved down by its height, is the footprint.
Points are pixels on the drawing; heights are pixels too, measured straight up the page.
Every face is painted from the drawing where the drawing shows it. Parts hidden behind something else are filled from the same face,
and walls that face away borrow the paint of the matching wall in front."""
import sys,numpy as np,cv2
from collections import namedtuple
Face=namedtuple('Face','pts tris kind twin')   # pts: (u,v,e) drawn pixel and height
def ears(P):
    P=np.asarray(P,float);n=len(P);i=list(range(n));a=sum(P[k-1][0]*P[k][1]-P[k][0]*P[k-1][1] for k in range(n));i=i if a>0 else i[::-1];out=[];cr=lambda a,b,c:(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);g=0
    while len(i)>3 and g<5000:
        for k in range(len(i)):
            g+=1;a,b,c=i[k-1],i[k],i[(k+1)%len(i)]
            if cr(P[a],P[b],P[c])<=1e-9:continue
            if any(cr(P[a],P[b],P[q])>=-1e-9 and cr(P[b],P[c],P[q])>=-1e-9 and cr(P[c],P[a],P[q])>=-1e-9 for q in i if q not in(a,b,c)):continue
            out.append((a,b,c));i.pop(k);break
        else:break
    return out+[tuple(i)] if len(i)==3 else out
class Solids:
    def __init__(s,sin,cos):s.sin,s.cos,s.faces=sin,cos,[]
    def ground(s,p):return np.array([p[0],(p[1]+p[2])/s.sin])
    def plate(s,pts,back=False):
        """an upright flat shape; `back` closes the far side in the colour of the last front one"""
        t=ears([p[:2] for p in pts])
        if not back:s.front=len(s.faces)
        s.faces.append(Face(list(pts),t,'back' if back else 'wall',s.front if back else None))
    def sign(s,q):
        """a panel read from both sides: corners top left, bottom left, bottom right, top right"""
        i=len(s.faces);s.faces+=[Face(list(q),[(0,1,2),(0,2,3)],'sign',None),Face(list(q),[(0,1,2),(0,2,3)],'back',i)]
    def skin(s,name,a,b):
        """a curved surface between two outlines; its far half borrows the paint of its near half"""
        n=len(a)-1;q=[[a[i],a[i+1],b[i+1],b[i]] for i in range(n)]
        for i in range(n):m=q[n-1-i];s.faces.append(Face(q[i],[(0,1,2),(0,2,3)],'skin',(name,[m[1],m[0],m[3],m[2]])))
    def prism(s,top,E,e0=0,bottom=None,lid='roof'):
        """top: roof outline as drawn, at height E; the solid reaches down to e0. `bottom` is a different outline there, for a flare."""
        T=[(float(u),float(v),float(E)) for u,v in top];B=[(u,v+E-e0,float(e0)) for u,v,_ in T] if bottom is None else [(float(u),float(v),float(e0)) for u,v in bottom];n=len(T)
        g=np.array([s.ground(p) for p in T]);area=sum(g[k-1][0]*g[k][1]-g[k][0]*g[k-1][1] for k in range(n))
        if area<0:T,B,g=T[::-1],B[::-1],g[::-1]      # clockwise on the page's downward axis: outside is to the right of travel
        s.faces.append(Face(T,ears([p[:2] for p in T]),lid,None));walls=[]
        for k in range(n):
            a,b=k,(k+1)%n;d=g[b]-g[a];walls.append((np.array([d[1],-d[0]]),d,[T[a],B[a],B[b],T[b]]))
        seen=[w[0][1]>1e-6 for w in walls];base=len(s.faces);ids={k:base+i for i,k in enumerate(k for k in range(n) if seen[k])}
        s.faces+=[Face(w[2],[(0,1,2),(0,2,3)],'wall',None) for k,w in enumerate(walls) if seen[k]]
        for k,w in enumerate(walls):
            if not seen[k]:
                par=lambda q:abs(np.dot(walls[q][1],w[1]))/np.linalg.norm(walls[q][1])/np.linalg.norm(w[1])+.25*min(1,np.linalg.norm(walls[q][1])/np.linalg.norm(w[1]))
                s.faces.append(Face(w[2],[(0,1,2),(0,2,3)],'back',ids[max(ids,key=par)]))
    def post(s,u,v,h,w=6):s.prism([(u-w,v-h-w*.55),(u,v-h-w*1.1),(u+w,v-h-w*.55),(u,v-h)],h)
    def mesh(s,pts,back=None):
        s.faces.append(Face([tuple(map(float,p)) for p in pts],[(0,i,i+1) for i in range(1,len(pts)-1)],'roof' if back is None else 'back',None if back is None else len(s.faces)-back))
    def lathe(s,u,v,e,prof,n=28):
        """turned shape round an upright axis: (radius, height above e)"""
        ring=lambda r,h:[(u+r*np.sin(a),v-h-(-np.cos(a))*0+r*np.cos(a)*s.sin,e+h) for a in np.arange(n)*2*np.pi/n]
        for (r0,h0),(r1,h1) in zip(prof,prof[1:]):
            A,B=ring(r0,h0),ring(r1,h1)
            for i in range(n):
                j=(i+1)%n;s.faces.append(Face([B[i],A[i],A[j],B[j]] if r1>.01 else [B[i],A[i],A[j]],[(0,1,2),(0,2,3)] if r1>.01 else [(0,1,2)],'turn',None))
    # ---- depth from the drawing's viewpoint
    def depth(s,p):return p[2]/s.cos*s.sin+(p[1]+p[2])/s.sin*s.cos
    def owner(s,raster,W,H,pad=0):
        V,D,F,O=[],[],[],[]
        for i,f in enumerate(s.faces):
            o=len(V);V+=[(p[0]+pad,p[1]+pad) for p in f.pts];D+=[s.depth(p) for p in f.pts];F+=[[o+a for a in t] for t in f.tris];O+=[i]*len(f.tris)
        _,fi,_=raster(np.array(V,float),np.array(D,float),np.array(F),W+2*pad,H+2*pad);return np.where(fi>=0,np.array(O)[np.maximum(fi,0)],-1)
def pack(sizes,width):
    order=sorted(range(len(sizes)),key=lambda i:-sizes[i][1]);x=y=h=0;at=[None]*len(sizes)
    for i in order:
        w,q=sizes[i]
        if x+w>width:x,y,h=0,y+h,0
        at[i]=(x,y);x+=w;h=max(h,q)
    return at,y+h
