"""area.py name number : one of the lab's detailed place drawings as a small 3D scene (src/areas/<number>.bin)

Reads work/<name>/art.png (the drawing), its leaf mask and cells, and the measurements in <module>.py. See README.md."""
import os,sys,io,json,struct,importlib,numpy as np,cv2
from PIL import Image
sys.path.insert(0,'/home/claude/core')
from u import raster
from solids import Solids,pack
from trees import balls,grow,solid
from roads import underlay,smooth,fill
from kit import Kit
import puffs
name,num=sys.argv[1],sys.argv[2];W_='/home/claude/areas/'+name+'/';G=importlib.import_module({'hq':'headquarters','beach':'communal'}.get(name,name));opt=lambda k,d=None:getattr(G,k,d)
art=cv2.cvtColor(cv2.imread(W_+'art.png'),cv2.COLOR_BGR2RGB);H,W=art.shape[:2];lab=cv2.cvtColor((art/255).astype(np.float32),cv2.COLOR_RGB2LAB)
EL=np.radians(opt('EL',33));sin,cos=np.sin(EL),np.cos(EL);unit=16/W;LIFT=opt('HIGH',0);PAD=200
flat=lambda P:(P-np.array([W/2,0,H/2/sin]))*unit                                   # drawing pixels in space -> the scene's units
place=lambda p:np.stack([p[:,0],p[:,2]/cos,(p[:,1]+p[:,2])/sin],1)                  # (u,v,height) -> drawing pixels in space
S=Solids(sin,cos)
if opt('LAND'):
    e=np.array(G.EDGE,float);g=np.stack([e[:,0],(e[:,1]+LIFT)/sin],1);d=np.gradient(g,axis=0);n=np.stack([-d[:,1],d[:,0]],1);n/=np.linalg.norm(n,axis=1,keepdims=True);n[0]=n[-1]=0;b=g+n*opt('SLOPE',34);b=[(x,z*sin) for x,z in b]
    S.prism(G.LAND,LIFT,0,b+[(u,v+LIFT) for u,v in G.LAND[len(e):]],lid='land')
G.build(S);NF=len(S.faces);kit=Kit(sin,cos);G.LAB=lab;SOFT=G.soft(sin,cos) if opt('soft') else [];EX=G.extras(kit) if opt('extras') else [];AUTO=opt('AUTO')
def pix(P):P=np.asarray(P);e=P[:,1]*cos;return np.stack([P[:,0],P[:,2]*sin-e],1)
if AUTO: # everything takes part in deciding which pixels show what
    v_,d_,f_,o_=[],[],[],[];off=0
    def take(q,d,t,i):
        global off;v_.append(q+PAD);d_.append(d);f_.append(np.asarray(t)+off);o_.append(np.full(len(t),i));off+=len(q)
    for i,f in enumerate(S.faces):q=np.array(f.pts);P=place(q);take(q[:,:2],P@[0,sin,cos],f.tris,i)
    for i,q in enumerate(SOFT):take(pix(q.P),q.P@[0,sin,cos],q.F,NF+i)
    for x in EX:
        if 'glass' not in x:P=x['P'].reshape(-1,3);take(pix(P),P@[0,sin,cos],np.arange(len(P)).reshape(-1,3),NF+len(SOFT))
    _,fi,_=raster(np.concatenate(v_),np.concatenate(d_),np.concatenate(f_),W+2*PAD,H+2*PAD);ownA=np.where(fi>=0,np.concatenate(o_)[np.maximum(fi,0)],-1);ownP=np.where(ownA<NF,ownA,-1)
else:ownP=ownA=S.owner(raster,W,H,PAD)
allown=ownA[PAD:-PAD,PAD:-PAD];own=ownP[PAD:-PAD,PAD:-PAD];kind=np.array([f.kind for f in S.faces]);onland=(own>=0)&(kind[np.maximum(own,0)]=='land') if LIFT else np.zeros((H,W),bool)
stands=(allown>=0)&~onland;cover=G.cover(art,lab) if opt('cover') else np.zeros((H,W),np.uint8)
if AUTO:cover=cover|cv2.dilate((allown==NF+len(SOFT)).astype(np.uint8),np.ones((9,9)))
issign=(own>=0)&(kind[np.maximum(own,0)]=='sign')
# ---- leaves
from round_cells import disc,circle,flat as flatcell
if opt('BALLS'):
    G.CELLS=[]
    for c,n_,path,back,frm,speed,spikes in G.BALLS:
        c=circle(art,*c);a,b=disc(art,*c);cv2.imwrite(W_+n_+'_body.png',a);cv2.imwrite(W_+n_+'_shine.png',b);G.CELLS.append((*c,n_,path,back,frm,speed,spikes));print(n_,c)
cells={k:flatcell(art,v) for k,v in G.CREEP.items()} if opt('CREEP') else json.load(open(W_+'cells.json')) if os.path.exists(W_+'cells.json') else {}
sm=cv2.cvtColor(cv2.bilateralFilter(art,7,30,7).astype(np.float32)/255,cv2.COLOR_RGB2LAB)
kindof=G.leaves(art,sm,cover,stands) if opt('leaves') else np.load(W_+'tm.npy').astype(np.uint8);leaf=(kindof>0).astype(np.uint8);inb=cv2.erode(stands.astype(np.uint8),np.ones((3,3)));k,lb,st,_=cv2.connectedComponentsWithStats(leaf)
for i in range(1,k):
    m=lb==i
    if (inb[m]>0).mean()>.93 and st[i,4]<1500 and st[i,3]<60:leaf[m]=0
kindof[leaf==0]=0;lb=np.zeros((H,W),np.int32);st=[[0]*5];style=[None]
for q in np.unique(kindof[kindof>0]):
    n_,l,t,_=cv2.connectedComponentsWithStats((kindof==q).astype(np.uint8));lb[l>0]=l[l>0]+len(st)-1;st+=t[1:].tolist();style+=[opt('STYLE',{1:{}}).get(int(q),{})]*(n_-1)
k=len(st);TP=[];nb=0
for i in range(1,k):
    x,y,w,h,a=st[i];full=lb==i;big=min(w,h)>150;R=opt('ROUND',(34,46))
    z={**(opt('BIG',{}) if big else {}),**style[i]};B=balls(full[y:y+h,x:x+w],cap=z.get('cap',R[1] if big else R[0]),small=z.get('small',11 if big else 6.5),cover=z.get('cover',.95 if big else .9),most=z.get('most',90 if big else 26),open_top=bool(LIFT) and y==0);tall=z['tall'] if 'tall' in z else 120 if big and (x<20 or y+h>H-12 or x+w>W-12) else 74 if big else 46+.25*min(w,h)
    if z.get('fixed'):B=[(*q,q[2]*cos) for q in z['fixed']]
    else:B=[(u,v,r,e+LIFT) for u,v,r,e in grow(full,[(x+u,y+v,r) for u,v,r in B],sin,cos,tall)];nb+=len(B)
    if B:P,N,T,F=solid(B,sin,cos);T=T.clip([x+1,y+1],[x+w-2,y+h-2]);TP.append((i,P,N,T,F))
print('trees',len(TP),'balls',nb,'triangles',sum(len(t[4]) for t in TP),'solids',len(S.faces),'small things',sum(len(x['C']) for x in EX),'soft',len(SOFT),sum(len(q.F) for q in SOFT))
# ---- what stands on the ground, and the ground without it
gone=(leaf>0)|stands|(cover>0)
if AUTO:q=allown-NF;q[(q<0)|(q>=len(SOFT))]=-1;gone|=cv2.dilate((np.array([z.glow for z in SOFT]+[0])[q]>0).astype(np.uint8),np.ones((37,37)))>0
for c in G.CELLS:cv2.circle(q:=np.zeros((H,W),np.uint8),(c[0],c[1]),round(c[2]*(1.3 if c[8:] and c[8] else 1))+5,1,-1);gone|=q>0
for c in opt('CREEPERS',{}):x,y,w,h=cells[c]['box'];l=lab[y:y+h,x:x+w];m=((l[...,1]>9)&(l[...,2]<5)).astype(np.uint8);cv2.drawContours(m,[(np.array(cells[c]['outline'])-[x,y]).round().astype(np.int32)],-1,1,-1);gone[y:y+h,x:x+w]|=cv2.dilate(m,np.ones((13,13)))>0
if opt('SIGN'):x0,y0,x1,y1=G.SIGN['box'];gone[y0-3:y1+4,x0-3:x1+4]=1;u,v=G.SIGN['foot'];gone[y1:v+9,u-9:u+10]=1
gone=gone.astype(np.uint8)
for q in opt('ERASE',[]):cv2.fillPoly(gone,[np.array(q,np.int32)],1)
for x0,y0,x1,y1 in opt('SWEEP',[]):q=gone[y0:y1,x0:x1];q|=((lab[y0:y1,x0:x1,0]<76)|(lab[y0:y1,x0:x1,1]<-4)).astype(np.uint8)
edge=((lab[...,0]<(0 if opt('DARK') else 50))&(cv2.dilate(gone,np.ones((25,25)))>0)&(lab[...,1]<14)).astype(np.uint8) # the thin dark shadow drawn beside each leaf and wall goes with it
gone=cv2.dilate(gone|cv2.morphologyEx(edge,cv2.MORPH_OPEN,np.ones((2,2))),cv2.getStructuringElement(2,(11,11)))
roadish=lambda l:(l[...,1]>14)&(l[...,2]>14);mix=lambda m,u:(lambda a:art*(1-a)+u*a)(cv2.GaussianBlur(m.astype(np.float32),(0,0),1.2)[...,None])
if LIFT:
    inland=cv2.erode(np.where(onland,1,0).astype(np.uint8),np.ones((9,9)));land=np.zeros((H,W),np.uint8);cv2.fillPoly(land,[np.round(G.LAND).astype(np.int32)],1)
    top=mix(gone|(1-inland),underlay(art,gone|(1-inland),G.ROADS,roadish,land));wet=1-cv2.dilate(((own>=0)|(cover>0)).astype(np.uint8),np.ones((13,13)));wet&=(lab[...,2]<4).astype(np.uint8);ground=mix(1-wet,cv2.medianBlur(fill(art,1-wet),31))
else:ground=mix(gone,G.underlay(art,gone) if opt('underlay') else underlay(art,gone,G.UNDER,roadish))
# soft shadows, away from the light, baked in once
lx,lz=.42,-.10
def cast(P,F,e=0):
    m=np.zeros((H,W),np.float32);y=P[:,1]-e/cos;q=np.stack([P[:,0]+y*lx,(P[:,2]+y*lz)*sin-e],1).round().astype(np.int32)
    for t in F:
        if y[list(t)].max()>1:cv2.fillConvexPoly(m,q[list(t)],1.)
    return m
def shade(img,hard,soft):return img*(1-np.maximum(cv2.GaussianBlur(hard,(0,0),3.2)*.30,cv2.GaussianBlur(soft,(0,0),3.)*.26)[...,None]*np.array([.80,1.,.92]))
none=np.zeros((H,W),np.float32);many=lambda fs,e:np.maximum.reduce([cast(place(np.array(f.pts)),f.tris,e) for f in fs]) if fs else none
def pile(gen):
    m=none
    for x in gen:m=np.maximum(m,x)
    return m
if LIFT:
    ground=shade(ground,pile(cast(place(np.array(f.pts)),f.tris) for f in S.faces if f.kind!='land'),none)
    top=shade(top,pile(cast(place(np.array(f.pts)),f.tris,LIFT) for f in S.faces if f.kind!='land'),np.maximum(pile(cast(P,F,LIFT) for _,P,N,T,F in TP),pile(cast(x['P'].reshape(-1,3),np.arange(len(x['P'])*3).reshape(-1,3),LIFT) for x in EX if 'float' not in x)))
else:ground=shade(ground,pile(cast(place(np.array(f.pts)),f.tris) for f in S.faces),pile([cast(P,F) for _,P,N,T,F in TP]+[cast(x['P'].reshape(-1,3),np.arange(len(x['P'])*3).reshape(-1,3)) for x in EX if 'float' not in x and 'quiet' not in x and 'glass' not in x]+[cast(q.P,q.F) for q in SOFT if not q.glow]))
u8=lambda a:a.clip(0,255).astype(np.uint8);GW=opt('WIDE',2048);g=cv2.resize(u8(ground),(GW,round(GW*H/W)),interpolation=cv2.INTER_AREA)
# ---- one sheet of paint: a patch for each visible face, then a patch for each tree
patch=[];key={}
def add(k,rgb,x,y,s=1.):key[k]=len(patch);patch.append((rgb,x,y,s))
def spread_(c,m):return fill(c,(m==0).astype(np.uint8))
for i,q in enumerate(SOFT):
    x0,y0=np.maximum(np.floor(q.T.min(0)).astype(int)-2,0);x1,y1=np.minimum(np.ceil(q.T.max(0)).astype(int)+3,[W,H]);c=art[y0:y1,x0:x1];o=(allown[y0:y1,x0:x1]==NF+i);m=(o&(cover[y0:y1,x0:x1]==0)).astype(np.uint8);z=cv2.erode(m,np.ones((5,5)));m=z if z.sum()>30 else m if m.sum()>12 else o.astype(np.uint8)
    if not m.any():m[:]=1
    h=(m==0).astype(np.uint8);f=fill(c,h);d=cv2.distanceTransform(h,cv2.DIST_L2,5);t=np.clip((d-8)/22,0,1)[...,None];f=(f*(1-t)+np.median(c[m>0],0)*t).astype(np.uint8);f=np.where(h[...,None]>0,cv2.GaussianBlur(f,(0,0),2.2),f)
    s=1. if max(x1-x0,y1-y0)<420 else .7;add(('q',i),cv2.resize(f,(round((x1-x0)*s),round((y1-y0)*s)),interpolation=cv2.INTER_AREA) if s<1 else f,x0,y0,s)
artP=cv2.copyMakeBorder(art,PAD,PAD,PAD,PAD,cv2.BORDER_REFLECT);wipe=((leaf>0)|(cover>0)).astype(np.uint8)
if AUTO:
    q=allown-NF;q[(q<0)|(q>=len(SOFT))]=-1;g_=np.array([z.glow for z in SOFT]+[0])[q]>0;wipe|=cv2.dilate((q>=0).astype(np.uint8),np.ones((17,17)))|cv2.dilate(g_.astype(np.uint8),np.ones((41,41)))
wipe[issign]=0
if opt('mend'):q,d=G.mend(art,cv2.dilate(wipe,np.ones((9,9))));q[issign]=art[issign];artP[PAD:-PAD,PAD:-PAD]=q;wipe[(d>0)&~issign]=0;m=np.zeros((H,W),np.uint8);[cv2.fillPoly(m,[np.array(z,np.int32)],1) for z in opt('SIDES',[])];wipe|=(m&cv2.dilate((lab[...,0]>62).astype(np.uint8),np.ones((5,5))))
wipeP=cv2.copyMakeBorder(wipe,PAD,PAD,PAD,PAD,cv2.BORDER_REFLECT)
def crop(a,x0,y0,x1,y1):return a[y0+PAD:y1+PAD,x0+PAD:x1+PAD]
def paint(pts,ids,wide=26,trim=3):
    wide=8 if AUTO else wide;p=np.asarray(pts);x0,y0=np.maximum(np.floor(p.min(0)).astype(int)-2,-PAD);x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+3,[W+PAD,H+PAD]);c=crop(artP,x0,y0,x1,y1).copy();o=np.isin(crop(ownP,x0,y0,x1,y1),ids);see=cv2.erode((o&(crop(wipeP,x0,y0,x1,y1)==0)).astype(np.uint8),np.ones((trim,trim)))
    if see.sum()<12:see=o.astype(np.uint8)
    if see.sum()<4:m=np.zeros(c.shape[:2],np.uint8);cv2.fillPoly(m,[(p-[x0,y0]).round().astype(np.int32)],1);c[:]=np.median(c[m>0],0) if m.any() else 128
    else:
        hole=(see==0).astype(np.uint8);near=fill(c,hole);d=cv2.distanceTransform(hole,cv2.DIST_L2,5)
        mid=np.median(c[see>0],0);t=np.clip((d-10)/wide,0,1)[...,None];c=np.where(hole[...,None]>0,near*(1-t)+mid*t,c).astype(np.uint8) # near an edge the paint carries on; deep inside it settles to the main colour
    return c,x0,y0
skins={}
for i,f in enumerate(S.faces):
    if f.kind=='skin':skins.setdefault(f.twin[0],[]).append(i)
    elif f.kind not in('back','turn','land'):c,x,y=paint([q[:2] for q in f.pts],[i]);z=.72 if c.shape[1]>500 and f.kind=='roof' else 1.;add(('f',i),c if z==1 else cv2.resize(c,(round(c.shape[1]*z),round(c.shape[0]*z)),interpolation=cv2.INTER_AREA),x,y,z)
for n_,ids in skins.items():add(('s',n_),*paint([q[:2] for i in ids for q in S.faces[i].pts],ids,400,11))
turn=[p[:2] for f in S.faces if f.kind=='turn' for p in f.pts]
if turn:p=np.array(turn);x0,y0=np.floor(p.min(0)).astype(int)-2;x1,y1=np.ceil(p.max(0)).astype(int)+3;add('turn',art[y0:y1,x0:x1].copy(),x0,y0)
spread=lambda c,m:fill(c,(m==0).astype(np.uint8))
for i,P,N,T,F in TP:
    x,y,w,h,_a=st[i];x0,y0=max(0,x-3),max(0,y-3);x1,y1=min(W,x+w+3),min(H,y+h+3);m=((lb[y0:y1,x0:x1]==i)&(cover[y0:y1,x0:x1]==0)).astype(np.uint8);q=cv2.erode(m,np.ones((3,3)));m=q if q.any() else m if m.any() else (lb[y0:y1,x0:x1]==i).astype(np.uint8);s=.62 if min(w,h)>150 else .8
    add(('t',i),cv2.resize(spread(art[y0:y1,x0:x1],m),(max(2,round((x1-x0)*s)),max(2,round((y1-y0)*s))),interpolation=cv2.INTER_AREA),x0,y0,s)
if opt('SIGN'):x0,y0,x1,y1=G.SIGN['box'];add('sign',art[y0:y1,x0:x1],x0,y0)
for c in sorted({c for x in EX+[q.extra for q in SOFT if q.extra] for c in x['C']}):add(('c',c),np.full((12,12,3) if AUTO else (4,4,3),c,np.uint8),0,0)
AW=2048;at,ah=pack([(p[0].shape[1]+4,p[0].shape[0]+4) for p in patch],AW);AH=int(np.ceil(ah/64)*64);A=np.zeros((AH,AW,3),np.uint8)
for (c,*_),(x,y) in zip(patch,at):q=cv2.copyMakeBorder(c,2,2,2,2,cv2.BORDER_REPLICATE);A[y:y+q.shape[0],x:x+q.shape[1]]=q
def uv(k,p):j=key[k];_,x,y,s=patch[j];ax,ay=at[j];p=np.asarray(p,float);return np.stack([((p[:,0]-x)*s+2+ax)/AW,1-((p[:,1]-y)*s+2+ay)/AH],1)
# ---- meshes
parts=[];cam=np.array([0,sin,cos])
for i,f in enumerate(S.faces):
    p=np.array(f.pts);P=place(p);t=np.array(f.tris);n=np.cross(P[t[0][1]]-P[t[0][0]],P[t[0][2]]-P[t[0][0]]);n/=np.linalg.norm(n)+1e-12
    if f.kind=='land':continue
    if f.kind=='turn':
        u,v,e=G.TURN;ctr=place(np.array([[u,v,e]],float))[0];out=P.mean(0)-ctr;out[1]=max(out[1],0)*.6
        if n@out<0:t=t[:,::-1];n=-n
        q=p[:,:2].copy()
        if n@cam<.04:q[:,1]=2*(v-(p[:,2]-e))-q[:,1]
        c,x,y,_=patch[key['turn']];u=uv('turn',q.clip([x+2,y+2],[x+c.shape[1]-3,y+c.shape[0]-3]))
    elif f.kind=='skin':
        ids=skins[f.twin[0]];ctr=np.mean([place(np.array(S.faces[j].pts)).mean(0) for j in ids],0);ctr[1]-=60
        if n@(P.mean(0)-ctr)<0:t=t[:,::-1];n=-n
        u=uv(('s',f.twin[0]),(p if n@cam>.04 else np.array(f.twin[1]))[:,:2])
    else:
        away=f.kind=='back'
        if (n@cam<0)!=away:t=t[:,::-1];n=-n
        if away:tw=S.faces[f.twin];q=np.array([a[:2] for a in tw.pts]);q=q[[3,2,1,0]] if len(q)==4 and len(p)==4 else q[[1,0,2]] if len(q)==3 and len(p)==3 else np.repeat(q[:1]*.7+q.mean(0)[None]*.3,len(p),0);u=uv(('f',f.twin),q)
        else:u=uv(('f',i),p[:,:2])
    parts.append((flat(P),np.repeat(n[None],len(P),0),u,t))
solidT=sum(len(p[3]) for p in parts)
for i,P,N,T,f in TP:parts.append((flat(P),N,uv(('t',i),T),f))
models=[]
def model(ps,**more):
    v,n,u=[np.concatenate([p[j] for p in ps]) for j in range(3)];o=np.cumsum([0]+[len(p[0]) for p in ps]);f=np.concatenate([p[3]+k for p,k in zip(ps,o)]);lo=v.min(0)-.001;span=float((v.max(0)-lo).max())+.001
    models.append(({'lo':lo.round(5).tolist(),'span':round(span,5),**more},dict(p=np.round((v-lo)/span*65535).astype('<u2'),n=np.round(n*127).astype('i1'),u=np.round(u.clip(0,1)*65535).astype('<u2'),i=f.astype('<u2'))))
def thing(x):
    P=x['P'].reshape(-1,3);u=np.repeat(np.concatenate([uv(('c',c),[(6,6) if AUTO else (2,2)]) for c in x['C']]),3,0);N=x['N'].reshape(-1,3);k=np.concatenate([np.round(P,2),np.round(N,2),np.round(u,5)],1);_,a,b=np.unique(k,axis=0,return_index=True,return_inverse=True);return P[a],N[a],u[a],b.reshape(-1,3)
for x in EX:
    if 'float' not in x and 'glass' not in x and 'glow' not in x:P,N,u,f=thing(x);parts.append((flat(P),N,u,f))
cur=[];c=0
for p in parts:
    if c+len(p[0])>65000:model(cur);cur=[];c=0
    cur.append(p);c+=len(p[0])
model(cur)
live,glow=[],[];BT=[]
for i,q in enumerate(SOFT):
    p=(flat(q.P),q.N,uv(('q',i),q.T.clip([1,1],[W-2,H-2])),q.F);(glow if q.glow else live if q.alive else parts and live).append(p)
    if not q.glow:BT.append(np.full(len(q.P),int(q.beat*37.7)%256 if q.alive else 0))
    if q.extra:P,N,u,f=thing(q.extra);live.append((flat(P),N,u,f));BT.append(np.full(len(P),int(q.beat*37.7)%256))
if live:
    cur=[];cb=[];c=0
    for p,b in zip(live,BT):
        if c+len(p[0])>65000:model(cur,alive=1);models[-1][1]['c']=np.concatenate(cb).astype('u1');cur=[];cb=[];c=0
        cur.append(p);cb.append(b);c+=len(p[0])
    model(cur,alive=1);models[-1][1]['c']=np.concatenate(cb).astype('u1')
if glow:model(glow,glow=.92)
for x in EX:
    if 'glow' in x and 'float' not in x:P,N,u,f=thing(x);model([(flat(P),N,u,f)],glow=x['glow'])
    if 'glass' in x:P,N,u,f=thing(x);model([(flat(P),N,u,f)],glass=x['glass'],**({'glow':1} if x.get('lit') else {}))
for x in EX:
    if 'float' in x:P,N,u,f=thing(x);o=place(np.array([[*x['float'],0]],float));at0=flat(o)[0];model([((P-o)*unit,N,u,f)],float=dict(at=at0.round(5).tolist(),beat=x['beat'],sway=x['sway'],rise=x['rise']),**({'glow':x['glow']} if 'glow' in x else {}))
# ---- file
blob=b'';head=dict(size=[W,H],unit=round(unit,8),el=round(float(EL),5),thick=.55,soil=opt('SOIL','#c9a07f'),models=[],pictures=[],riders=[],crawlers=[])
if opt('SEA') or opt('WATER'):head['water']=opt('WATER',1)
def raw(a):
    global blob
    while len(blob)%4:blob+=b'\0'
    r=[len(blob),a.size];blob+=a.tobytes();return r
webp=lambda im,q=84:(lambda b:(Image.fromarray(im).save(b,'WEBP',quality=q,method=6),np.frombuffer(b.getvalue(),'u1'))[1])(io.BytesIO())
pics=[webp(g),webp(A,82)];small=lambda n:cv2.cvtColor(cv2.imread(W_+n,cv2.IMREAD_UNCHANGED),cv2.COLOR_BGRA2RGBA if 'shine' in n else cv2.COLOR_BGR2RGB)
if LIFT: # the top of the land has a picture of its own
    f=next(f for f in S.faces if f.kind=='land');p=np.array(f.pts);x1,y1=int(p[:,0].max()),int(p[:,1].max());y0=int(p[:,1].min());q=cv2.copyMakeBorder(u8(top),-y0,0,0,0,cv2.BORDER_REPLICATE)[:y1-y0,:x1];pw=1664;q=cv2.resize(q,(pw,round(pw*q.shape[0]/q.shape[1])),interpolation=cv2.INTER_AREA)
    P=place(p);t=np.array(f.tris);n=np.cross(P[t[0][1]]-P[t[0][0]],P[t[0][2]]-P[t[0][0]]);t=t if n[1]>0 else t[:,::-1]
    model([(flat(P),np.repeat([[0,1.,0]],len(P),0),np.stack([p[:,0]/x1,1-(p[:,1]-y0)/(y1-y0)],1),t)],map=len(pics));pics.append(webp(q,84));cv2.imwrite('/tmp/land.jpg',cv2.cvtColor(q,cv2.COLOR_RGB2BGR))
for h,ps in models:head['models'].append({**h,**{k:raw(a) for k,a in ps.items()}})
for u,v,r,n,path,back,frm,speed,*spikes in G.CELLS:
    if frm is None: # start where the drawing has it
        q=smooth(path)/[1,sin];l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))];j=np.linalg.norm(q-[u,(v+r*cos)/sin],axis=1).argmin();frm=round(float(l[j]/l[-1]),4);frm=round(float(np.arccos(1-2*frm)/np.pi),4) if back else frm
    head['riders'].append(dict(map=len(pics),r=round(r*unit,5),path=path,back=back,**{'from':frm},speed=speed,**({'spikes':spikes[0]} if spikes and spikes[0] else {})));pics+=[webp(small(n+'_body.png'),88),webp(small(n+'_shine.png'),88)]
for c,(side,beat) in opt('CREEPERS',{}).items():
    q=cells[c];x,y,w,h=q['box'];o_=np.array(q['outline']);m=np.zeros((h,w),np.uint8);cv2.fillPoly(m,[(o_-[x,y]).round().astype(np.int32)],1);dy=7+LIFT;head['crawlers'].append(dict(map=len(pics),outline=[[round(float(a),1),round(float(b)+dy,1)] for a,b in o_],at=[x+w/2,y+h/2+dy],box=[x,y+dy,w,h],side=side,beat=beat,high=round(8/cos*unit,4),lift=round(LIFT/cos*unit,5),roam=.06));pics.append(webp(spread(art[y:y+h,x:x+w],cv2.erode(m,np.ones((3,3)))),86))
if opt('SIGN'):
    x0,y0,x1,y1=G.SIGN['box'];u,v=G.SIGN['foot'];q=uv('sign',[(x0,y0),(x1,y1)]);head['sign']=dict(at=[u,v],w=(x1-x0)*unit,h=(y1-y0)*unit/cos,foot=(v-y1)*unit/cos,uv=[round(float(q[0,0]),5),round(float(q[1,1]),5),round(float(q[1,0]),5),round(float(q[0,1]),5)])
head['pictures']=[raw(p) for p in pics];h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);out=struct.pack('<I',len(h))+h+blob
open(f'/home/claude/shalek/src/areas/{num}.bin','wb').write(out);cv2.imwrite('/tmp/atlas.jpg',cv2.cvtColor(A,cv2.COLOR_RGB2BGR));cv2.imwrite('/tmp/ground.jpg',cv2.cvtColor(g,cv2.COLOR_RGB2BGR))
print('triangles',sum(len(m[1]['i'])//3 if m[1]['i'].ndim==1 else len(m[1]['i']) for m in models),'of which solids',solidT,'models',len(models),'atlas',A.shape,'pictures KB',[len(p)//1024 for p in pics],'file KB',len(out)//1024)
