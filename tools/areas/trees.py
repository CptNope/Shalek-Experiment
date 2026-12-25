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
def solid(B,sin,cos):
    """points as drawn (u,v,height), smooth normals, and the pixel each point is painted with"""
    R=np.array([1,0,0.]);U=np.array([0,cos,-sin]);P,N,T,F=[],[],[],[];o=0;C=np.array([(x,e/cos,(y+e)/sin,r) for x,y,r,e in B])
    for x,y,r,e in B:
        n=BALL.vertices;c=np.array([x,e/cos,(y+e)/sin]);w=c+n*r*1.02;px=np.stack([x+r*.97*(n@R),y-r*.97*(n@U)],1);f=BALL.faces;m=w[f].mean(1)
        hid=(m[:,1]<-.5)|((n[f].mean(1)@np.array([0,.27,.96]))<-.80)  # under the ground, or facing where the view never goes
        for q in C:hid|=(((m-q[:3])**2).sum(1)<(q[3]*.93)**2)
        f=f[~hid];u,i=np.unique(f,return_inverse=True)
        if not len(u):continue
        P.append(w[u]);N.append(n[u]);T.append(px[u]);F.append(i.reshape(-1,3)+o);o+=len(u)
    return map(np.concatenate,(P,N,T,F))
