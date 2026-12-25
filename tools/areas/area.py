"""area.py name number : one of the lab's detailed place drawings as a small 3D scene (src/areas/<number>.bin)

Reads work/<name>/art.png (the drawing) and the measurements in <name>.py. See README.md."""
import sys,io,json,struct,importlib,numpy as np,cv2
from PIL import Image
sys.path.insert(0,'/home/claude/core')
from u import raster
from solids import Solids,pack
from trees import balls,grow,solid
name,num=sys.argv[1],sys.argv[2];W_='/home/claude/areas/'+name+'/';G=importlib.import_module(getattr(sys.modules[__name__],'x',None) or {'hq':'headquarters'}.get(name,name))
art=cv2.cvtColor(cv2.imread(W_+'art.png'),cv2.COLOR_BGR2RGB);H,W=art.shape[:2];EL=np.radians(getattr(G,'EL',33));sin,cos=np.sin(EL),np.cos(EL);unit=16/W
world=lambda p:np.stack([(p[:,0]-W/2)*unit,p[:,2]/cos*unit,(p[:,1]+p[:,2]-H/2)/sin*unit],1)
S=Solids(sin,cos);G.build(S);own=S.owner(raster,W,H);cells=json.load(open(W_+'cells.json'))
# ---- leaves
leaf=np.load(W_+'tm.npy').astype(np.uint8);inb=cv2.erode((own>=0).astype(np.uint8),np.ones((3,3)));k,lb,st,_=cv2.connectedComponentsWithStats(leaf)
for i in range(1,k):
    m=lb==i
    if (inb[m]>0).mean()>.93 and st[i,4]<1500 and st[i,3]<60 and not any(st[i,0]<u<st[i,0]+st[i,2] and st[i,1]<v<st[i,1]+st[i,3] for u,v in getattr(G,'KEEP',[])):leaf[m]=0
k,lb,st,_=cv2.connectedComponentsWithStats(leaf);TP=[];nb=0;tm=[]
for i in range(1,k):
    x,y,w,h,a=st[i];m=lb[y:y+h,x:x+w]==i;big=min(w,h)>150
    B=balls(m,cap=46 if big else 34,small=11 if big else 6.5,cover=.95 if big else .9,most=90 if big else 26);tall=G.tall(x,y,w,h) if hasattr(G,'tall') else (120 if big and (x<20 or y+h>H-12 or x+w>W-12) else 74 if big else 46+.25*min(w,h))
    B=[(x+u,y+v,r) for u,v,r in B];full=lb==i;B=[(u,v,r,e) for u,v,r,e in grow(full,B,sin,cos,tall)];nb+=len(B)
    if B:P,N,T,F=solid(B,sin,cos);P=(P-np.array([W/2,0,H/2/sin]))*unit;TP.append((i,P,N,T,F))
print('trees',len(TP),'balls',nb,'triangles',sum(len(t[4]) for t in TP),'solids',len(S.faces))
# ---- what stands on the ground, and the ground without it
gone=(leaf>0)|(own>=0)
for c in G.CELLS:cv2.circle(q:=np.zeros((H,W),np.uint8),(c[0],c[1]),c[2]+5,1,-1);gone|=q>0
for c in('purple1','purple2'):
    if c in cells:x,y,w,h=cells[c]['box'];l=cv2.cvtColor((art[y:y+h,x:x+w]/255).astype(np.float32),cv2.COLOR_RGB2LAB);m=((l[...,1]>9)&(l[...,2]<5)).astype(np.uint8);cv2.drawContours(m,[(np.array(cells[c]['outline'])-[x,y]).round().astype(np.int32)],-1,1,-1);gone[y:y+h,x:x+w]|=cv2.dilate(m,np.ones((13,13)))>0
if hasattr(G,'SIGN'):x0,y0,x1,y1=G.SIGN['box'];gone[y0-3:y1+4,x0-3:x1+4]=1;u,v=G.SIGN['foot'];gone[y1:v+9,u-9:u+10]=1
gone=gone.astype(np.uint8);l=cv2.cvtColor((art/255).astype(np.float32),cv2.COLOR_RGB2LAB)
for x0,y0,x1,y1 in getattr(G,'SWEEP',[]):q=gone[y0:y1,x0:x1];q|=((l[y0:y1,x0:x1,0]<76)|(l[y0:y1,x0:x1,1]<-4)).astype(np.uint8)
# the thin dark shadow drawn beside each leaf and wall goes with it
edge=((l[...,0]<50)&(cv2.dilate(gone,np.ones((25,25)))>0)&(l[...,1]<14)).astype(np.uint8);gone=cv2.dilate(gone|cv2.morphologyEx(edge,cv2.MORPH_OPEN,np.ones((2,2))),cv2.getStructuringElement(2,(11,11)))
clean=W_+'ground.png'
import os
if os.path.exists(clean):under=cv2.cvtColor(cv2.imread(clean),cv2.COLOR_BGR2RGB)
else:
    under=G.underlay(art,gone)
a=cv2.GaussianBlur(gone.astype(np.float32),(0,0),1.2)[...,None];ground=art*(1-a)+under*a
# soft shadows, away from the light, baked in once
sh=np.zeros((H,W),np.float32);lx,lz=.42,-.10
def cast(P,F):
    q=np.stack([P[:,0]/unit+W/2+P[:,1]/unit*lx,(P[:,2]/unit+P[:,1]/unit*lz)*sin+H/2],1).round().astype(np.int32)
    for t in F:cv2.fillConvexPoly(sh,q[list(t)],1.)
for f in S.faces:cast(world(np.array(f.pts)),f.tris)
b=sh.copy();sh[:]=0
for _,P,N,T,F in TP:cast(P,F)
sh=np.maximum(cv2.GaussianBlur(b,(0,0),3.2)*.30,cv2.GaussianBlur(sh,(0,0),3.)*.26);ground=ground*(1-sh[...,None]*np.array([.80,1.,.92]))
GW=2048;g=cv2.resize(ground.clip(0,255).astype(np.uint8),(GW,round(GW*H/W)),interpolation=cv2.INTER_AREA)
# ---- one sheet of paint: a patch for each visible face, then a patch for each tree
patch=[];key={}
def add(k,rgb,x,y,s=1.):key[k]=len(patch);patch.append((rgb,x,y,s))
for i,f in enumerate(S.faces):
    if f.kind in('back','turn'):continue
    p=np.array([q[:2] for q in f.pts]);x0,y0=np.floor(p.min(0)).astype(int)-2;x1,y1=np.ceil(p.max(0)).astype(int)+3;x0,y0=max(0,x0),max(0,y0);x1,y1=min(W,x1),min(H,y1);c=art[y0:y1,x0:x1].copy();m=np.zeros(c.shape[:2],np.uint8);cv2.fillPoly(m,[(p-[x0,y0]).round().astype(np.int32)],1)
    see=(own[y0:y1,x0:x1]==i)&(leaf[y0:y1,x0:x1]==0);see=cv2.erode(see.astype(np.uint8),np.ones((3,3)))
    if see.sum()<12:see=(own[y0:y1,x0:x1]==i).astype(np.uint8)
    if see.sum()<4:c[:]=np.median(art[y0:y1,x0:x1][m>0],0) if m.any() else 128
    else:
        hole=((see==0)).astype(np.uint8);_,l=cv2.distanceTransformWithLabels(hole,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);yy,xx=np.where(see>0);lut=np.zeros((l.max()+1,3),np.uint8);lut[l[yy,xx]]=c[yy,xx];near=lut[l];d=cv2.distanceTransform(hole,cv2.DIST_L2,5)
        # near an edge the paint carries on; deep inside a hidden part it settles to the face's main colour
        mid=np.median(c[see>0],0);t=np.clip((d-10)/26,0,1)[...,None];c=np.where(hole[...,None]>0,near*(1-t)+mid*t,c).astype(np.uint8)
    add(('f',i),c,x0,y0)
turn=[p[:2] for f in S.faces if f.kind=='turn' for p in f.pts]
if turn:p=np.array(turn);x0,y0=np.floor(p.min(0)).astype(int)-2;x1,y1=np.ceil(p.max(0)).astype(int)+3;add('turn',art[y0:y1,x0:x1].copy(),x0,y0)
spread=lambda c,m:(lambda l:(lambda lut:lut[l])((lambda a:(a.__setitem__(l[m>0],c[m>0]),a)[1])(np.zeros((l.max()+1,3),np.uint8))))(cv2.distanceTransformWithLabels((m==0).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL)[1])
for i,P,N,T,F in TP:
    x,y,w,h,_a=st[i];x0,y0=max(0,x-3),max(0,y-3);x1,y1=min(W,x+w+3),min(H,y+h+3);m=cv2.erode((lb[y0:y1,x0:x1]==i).astype(np.uint8),np.ones((3,3)));m=m if m.any() else (lb[y0:y1,x0:x1]==i).astype(np.uint8);c=spread(art[y0:y1,x0:x1],m);s=.62 if min(w,h)>150 else .8
    add(('t',i),cv2.resize(c,(max(2,round((x1-x0)*s)),max(2,round((y1-y0)*s))),interpolation=cv2.INTER_AREA),x0,y0,s)
if hasattr(G,'SIGN'):x0,y0,x1,y1=G.SIGN['box'];add('sign',art[y0:y1,x0:x1],x0,y0)
AW=2048;at,ah=pack([(p[0].shape[1]+4,p[0].shape[0]+4) for p in patch],AW);AH=int(np.ceil(ah/64)*64);A=np.zeros((AH,AW,3),np.uint8)
for (c,*_),(x,y) in zip(patch,at):q=cv2.copyMakeBorder(c,2,2,2,2,cv2.BORDER_REPLICATE);A[y:y+q.shape[0],x:x+q.shape[1]]=q
def uv(k,p):j=key[k];_,x,y,s=patch[j];ax,ay=at[j];p=np.asarray(p,float);return np.stack([((p[:,0]-x)*s+2+ax)/AW,((p[:,1]-y)*s+2+ay)/AH],1)
# ---- meshes
V,N,U,F=[],[],[],[];o=0;cam=np.array([0,sin,cos])
def put(P,T,n,u):
    global o;V.append(P);N.append(n);U.append(u);F.append(np.asarray(T)+o);o+=len(P)
axis=None
for i,f in enumerate(S.faces):
    p=np.array(f.pts);P=world(p);t=np.array(f.tris);n=np.cross(P[t[0][1]]-P[t[0][0]],P[t[0][2]]-P[t[0][0]]);n/=np.linalg.norm(n)+1e-12
    if f.kind=='turn':
        ax=np.array([[1049,1081,134.]]);ctr=world(ax)[0];out=P.mean(0)-ctr;out[1]=max(out[1],0)*.6
        if n@out<0:t=t[:,::-1];n=-n
        q=p[:,:2].copy()
        if n@cam<.04:
            base=1081-(p[:,2]-134);q[:,1]=2*base-q[:,1]
        q=q.clip([p0+2 for p0 in patch[key['turn']][1:3]],[patch[key['turn']][1]+patch[key['turn']][0].shape[1]-3,patch[key['turn']][2]+patch[key['turn']][0].shape[0]-3]);u=uv('turn',q)
    else:
        away=f.kind=='back'
        if (n@cam<0)!=away:t=t[:,::-1];n=-n
        if away:
            tw=S.faces[f.twin];q=np.array([a[:2] for a in tw.pts]);q=q[[3,2,1,0]] if len(q)==4 and len(p)==4 else q[:1].repeat(len(p),0);u=uv(('f',f.twin),q)
        else:u=uv(('f',i),p[:,:2])
    put(P,t,np.repeat(n[None],len(P),0),u)
solidT=sum(map(len,F))
for i,P,Nn,T,f in TP:put(P,f,Nn,uv(('t',i),T))
models=[];cut=[]
def chunk(ids): # 16-bit indexes
    global models
    v=np.concatenate([V[j] for j in ids]);n=np.concatenate([N[j] for j in ids]);u=np.concatenate([U[j] for j in ids]);off=0;f=[]
    for j in ids:f.append(F[j]-F[j].min()+0 if False else F[j]-base[j]+off);off+=len(V[j])
    f=np.concatenate(f);lo=v.min(0)-.001;span=float((v.max(0)-lo).max())+.001
    models.append(({'lo':lo.round(5).tolist(),'span':round(span,5)},dict(p=np.round((v-lo)/span*65535).astype('<u2'),n=np.round(n*127).astype('i1'),u=np.round(np.stack([u[:,0],1-u[:,1]],1)*65535).astype('<u2'),i=f.astype('<u2'))))
base=np.cumsum([0]+[len(v) for v in V]);cur=[];c=0
for j in range(len(V)):
    if c+len(V[j])>65000:chunk(cur);cur=[];c=0
    cur.append(j);c+=len(V[j])
chunk(cur)
# ---- file
blob=b'';head=dict(size=[W,H],unit=round(unit,8),el=round(float(EL),5),thick=.55,soil='#c9a07f',models=[],pictures=[],riders=[],crawlers=[])
def raw(a):
    global blob
    while len(blob)%4:blob+=b'\0'
    r=[len(blob),a.size];blob+=a.tobytes();return r
webp=lambda im,q=84:(lambda b:(Image.fromarray(im).save(b,'WEBP',quality=q,method=6),np.frombuffer(b.getvalue(),'u1'))[1])(io.BytesIO())
for h,parts in models:head['models'].append({**h,**{k:raw(a) for k,a in parts.items()}})
pics=[webp(g),webp(A,82)];small=lambda n:cv2.cvtColor(cv2.imread(W_+n,cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA if 'shine' in n else cv2.COLOR_BGR2RGB)
for u,v,r,n,path,back,frm,speed in G.CELLS:
    if frm is None: # start where the drawing has it
        from roads import smooth
        q=smooth(path)/[1,sin];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];j=np.linalg.norm(q-[u,(v+r*cos)/sin],axis=1).argmin();frm=round(float(l[j]/l[-1]),4);frm=round(float(np.arccos(1-2*frm)/np.pi),4) if back else frm
    head['riders'].append(dict(map=len(pics),r=round(r*unit,5),path=path,back=back,**{'from':frm},speed=speed));pics+=[webp(small(n+'_body.png'),88),webp(small(n+'_shine.png'),88)]
for c,(side,beat) in getattr(G,'CREEPERS',{}).items():
    q=cells[c];x,y,w,h=q['box'];o_=np.array(q['outline']);m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[(o_-[x,y]).round().astype(np.int32)],1);head['crawlers'].append(dict(map=len(pics),outline=[[round(float(a),1),round(float(b)+7,1)] for a,b in o_],at=[x+w/2,y+h/2+7],box=[x,y+7,w,h],side=side,beat=beat,high=round(8/cos*unit,4),roam=.06));pics.append(webp(spread(art[y:y+h,x:x+w],cv2.erode(m,np.ones((3,3)))),86))
if hasattr(G,'SIGN'):
    x0,y0,x1,y1=G.SIGN['box'];u,v=G.SIGN['foot'];q=uv('sign',[(x0,y0),(x1,y1)]);head['sign']=dict(at=[u,v],w=(x1-x0)*unit,h=(y1-y0)*unit/cos,foot=(v-y1)*unit/cos,uv=[round(float(q[0,0]),5),round(1-float(q[1,1]),5),round(float(q[1,0]),5),round(1-float(q[0,1]),5)])
head['pictures']=[raw(p) for p in pics];h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);out=struct.pack('<I',len(h))+h+blob
open(f'/home/claude/shalek/src/areas/{num}.bin','wb').write(out);cv2.imwrite('/tmp/atlas.jpg',cv2.cvtColor(A,cv2.COLOR_RGB2BGR));cv2.imwrite('/tmp/ground.jpg',cv2.cvtColor(g,cv2.COLOR_RGB2BGR))
print('triangles',sum(map(len,F)),'of which solids',solidT,'atlas',A.shape,'pictures KB',[len(p)//1024 for p in pics],'file KB',len(out)//1024)
