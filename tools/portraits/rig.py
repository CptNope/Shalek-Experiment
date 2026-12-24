"""Blender: shrink, skeleton, accessories, compact file.
python3 rig.py <prefix> <out.bin> [faces] [texture size] — reads <prefix>_fit.npz, _tex.png, _joints.json, _extra.json"""
import bpy,bmesh,sys,os,json,io,struct,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image
pre,out=sys.argv[1:3];FACES=int(sys.argv[3]) if len(sys.argv)>3 else 14000;TS=int(sys.argv[4]) if len(sys.argv)>4 else 1024
z=np.load(pre+'_fit.npz');V,F,UV=z['V'],z['F'],z['UV'];J={k:np.array(v) for k,v in json.load(open(pre+'_joints.json')).items()}
try:X=json.load(open(pre+'_extra.json'))
except FileNotFoundError:X={}
img=Image.open(pre+'_tex.png').convert('RGB');T=np.asarray(img).astype(np.float32)/255;S=T.shape[0]
# TRELLIS.2 models the whole shirt inside an open jacket. Shrinking would poke it through, and tiny
# cracks would show it, so drop every triangle that can't be seen from any of 90 directions.
from numba import njit
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'paint.py')).read();ns={'np':np,'njit':njit};exec(src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster']
def outside(V,F,rings=3):
    hits=np.zeros(len(F),int);sc=1000;ctr=(V.max(0)+V.min(0))/2;R=np.linalg.norm(V-ctr,axis=1).max();w=int(2*R*sc)+4
    for k in range(90):
        y=1-(k+.5)/90*1.62;a=k*2.399963;d=np.array([np.cos(a)*np.sqrt(1-y*y),y,np.sin(a)*np.sqrt(1-y*y)]);u=np.cross([0,1,0],d);u/=np.linalg.norm(u);v=np.cross(d,u);q=V-ctr
        _,fi,_=raster(np.stack([(q@u)*sc+w/2,w/2-(q@v)*sc],1),q@d,F,w,w);hits[np.unique(fi[fi>=0])]+=1
    see=hits>=2;_,i=np.unique(np.round(V,5),axis=0,return_inverse=True);G=i.ravel()[F]
    for _ in range(rings):t=np.zeros(G.max()+1,bool);t[G[see]]=True;see=t[G].any(1)
    return see,hits
see,SEEN=outside(V,F);SEEN=SEEN[see];print('hidden triangles removed',int((~see).sum()),'of',len(F));F=F[see]
bpy.ops.wm.read_factory_settings(use_empty=True)
b3=lambda p:Vector((p[0],-p[2],p[1]))  # viewer (y up, facing +z) to Blender (z up, facing -y)
me=bpy.data.meshes.new('body');me.from_pydata([b3(v) for v in V],[],F.tolist());l=me.uv_layers.new(name='uv');l.data.foreach_set('uv',UV[F.ravel()].astype(np.float32).ravel())
ob=bpy.data.objects.new('body',me);bpy.context.scene.collection.objects.link(ob);bpy.context.view_layer.objects.active=ob;ob.select_set(True)
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5);uvl=bm.loops.layers.uv.active
r=bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=12);bmesh.ops.triangulate(bm,faces=r['faces']);print('cracks sealed',len(r['faces']))
def colour(f):
    u=sum(l[uvl].uv.x for l in f.loops)/len(f.loops);v=sum(l[uvl].uv.y for l in f.loops)/len(f.loops);return T[min(S-1,int((1-v%1)*S)),min(S-1,int(u%1*S))]
def lab(c):
    c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92);m=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]])@c/np.array([.9505,1,1.089]);f=np.where(m>.008856,np.cbrt(m),7.787*m+16/116);return np.array([116*f[1]-16,500*(f[0]-f[1]),200*(f[1]-f[2])])
def near(p,a,b):
    t=np.clip((p-a)@(b-a)/max(1e-9,(b-a)@(b-a)),0,1);return np.linalg.norm(p-a-t*(b-a))
pv=lambda v:np.array([v.x,v.z,-v.y])
HAND={}
def free(side):
    """Cut a bare hand loose where it is fused to clothing, and close both openings."""
    el,wr=J['elbow'+side],J['wrist'+side];tip=(J['index'+side]+J['pinky'+side])/2;tip=tip+(tip-wr)*.9;mid=(el+wr)/2
    near_f=[f for f in bm.faces if near(pv(f.calc_center_median()),mid,tip)<.085]
    arm=[lab(colour(f)) for f in near_f if near(pv(f.calc_center_median()),mid,wr)<.03]
    if len(arm)<40:return 0
    ref=np.median(arm,0);HAND[side]=ref;skin=set();other=set()
    for f in near_f:
        d=lab(colour(f))-ref;(skin if abs(d[1])+abs(d[2])<16 and abs(d[0])<30 else other).add(f)
    for _ in range(8): # tidy ragged edges
        for f in near_f:
            n=[g for e in f.edges for g in e.link_faces if g is not f];s=sum(g in skin for g in n)
            if f in skin and s<=1:skin.discard(f);other.add(f)
            elif f in other and s>=2 and len(n)==3 and all(g in skin or g in other for g in n):other.discard(f);skin.add(f)
    # islands: the hand is one patch joined to the forearm, and everything else is clothing
    start=[f for f in skin if near(pv(f.calc_center_median()),mid,wr)<.03];got=set(start);st=start[:]
    while st:
        for e in st.pop().edges:
            for g in e.link_faces:
                if g in skin and g not in got:got.add(g);st.append(g)
    other|=skin-got;skin=got
    rest=other.copy();big=set()
    while rest:
        st=[rest.pop()];p=set(st)
        while st:
            for e in st.pop().edges:
                for g in e.link_faces:
                    if g in rest:rest.discard(g);p.add(g);st.append(g)
        if len(p)<120 and not any(g not in skin and g not in p for f in p for e in f.edges for g in e.link_faces):skin|=p;other-=p
    cut=[e for e in bm.edges if len(e.link_faces)==2 and (e.link_faces[0] in skin)!=(e.link_faces[1] in skin) and (e.link_faces[0] in other or e.link_faces[1] in other)]
    if not cut:return 0
    bmesh.ops.split_edges(bm,edges=cut)
    hole=[e for e in bm.edges if e.is_boundary];r=bmesh.ops.holes_fill(bm,edges=hole,sides=0);r=bmesh.ops.triangulate(bm,faces=r['faces'])
    for f in r['faces']:
        q=[l for e in f.edges for g in e.link_faces if g is not f and g not in r['faces'] for l in g.loops]
        if q:
            for l in f.loops:l[uvl].uv=q[0][uvl].uv
    return len(cut)
print('cuts',{s:free(s) for s in X.get('free','')})
# floating scraps
bm.verts.index_update();seen=set();parts=[]
for v in bm.verts:
    if v.index in seen:continue
    st=[v];seen.add(v.index);c=[]
    while st:
        x=st.pop();c.append(x)
        for e in x.link_edges:
            y=e.other_vert(x)
            if y.index not in seen:seen.add(y.index);st.append(y)
    parts.append(c)
print('pieces',sorted(map(len,parts),reverse=True)[:6]);bmesh.ops.delete(bm,geom=[v for c in parts if len(c)<60 for v in c],context='VERTS')
bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
hx,hz=(J['earL']+J['earR'])[[0,2]]/2;wide=X.get('head',.1)
def headish(p,up=0):return p[1]>chin+up and np.hypot(p[0]-hx,(p[2]-hz)*.8)<wide*(1.25 if p[1]>chin+.05 else 1)
# keep detail where people look
from scipy.spatial import cKDTree
uv_=np.array([l.uv[:] for l in me.uv_layers[0].data])%1;fc=np.array([T[np.clip(((1-uv_[list(p.loop_indices)][:,1].mean())*S).astype(int),0,S-1),np.clip((uv_[list(p.loop_indices)][:,0].mean()*S).astype(int),0,S-1)] for p in me.polygons]);fp=np.array([pv(p.center) for p in me.polygons])
i=cKDTree(fp).query(np.array([pv(v.co) for v in me.vertices]),k=24,workers=-1)[1];border=np.sort(np.abs(fc[i]-np.median(fc[i],1)[:,None]).max(2),1)[:,-5]>.22;print('border vertices',int(border.sum()),'of',len(border)) # where two colours meet, the shape must hold still
g=ob.vertex_groups.new(name='w');chin=J['mouthL'][1]*.5+J['mouthR'][1]*.5-.05
for v in me.vertices:
    p=pv(v.co);d=min(near(p,J['wrist'+s],J['index'+s]) for s in 'LR');g.add([v.index],.2 if headish(p) else .3 if border[v.index] else .45 if d<.045 or min(near(p,J['elbow'+q],J['elbow'+q]) for q in 'LR')<.05 else 1,'REPLACE')
m=ob.modifiers.new('d','DECIMATE');m.ratio=FACES/len(me.polygons);m.use_collapse_triangulate=True;m.vertex_group='w';m.vertex_group_factor=.45;bpy.ops.object.modifier_apply(modifier='d');ob.vertex_groups.clear();me=ob.data
# A fresh unwrap for the small mesh, with more room for the face; colours come from the nearest painted spot.
from numba import njit
from scipy.spatial import cKDTree
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'paint.py')).read();ns={'np':np,'njit':njit};exec(src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns);raster=ns['raster']
def texels(P3,N3,F3,U3,n):
    px=np.stack([U3[:,0]*n,(1-U3[:,1])*n],1)[F3];e=px-px[:,:1];area=np.sqrt(np.abs(e[:,1,0]*e[:,2,1]-e[:,1,1]*e[:,2,0]));_,fi,ba=raster(px.reshape(-1,2),np.repeat(area,3),np.arange(len(F3)*3).reshape(-1,3),n,n);k=fi>=0;t=F3[fi[k]];w=np.c_[ba[k],1-ba[k].sum(1)][...,None];nn=(N3[t]*w).sum(1);nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9;return k,(P3[t]*w).sum(1),nn
import xatlas
me=ob.data;co=np.array([pv(v.co) for v in me.vertices]);vs=np.array([p.vertices[:] for p in me.polygons]);ce_=co[vs].mean(1);nm=np.cross(co[vs[:,1]]-co[vs[:,0]],co[vs[:,2]]-co[vs[:,0]]);nm/=np.linalg.norm(nm,axis=1,keepdims=True)+1e-12
# room on the picture: most for the face, some extra for hands, less for the back of the head and for soles
eye=np.mean([J[k] for k in('mouthL','mouthR','nose') if k in J],0);share=np.ones(len(vs))
for i,p in enumerate(ce_):
    if headish(p):share[i]=2.6 if p[2]>eye[2]-.05 and abs(p[0]-eye[0])<.05 and abs(p[1]-eye[1])<.07 else 1.25
    elif min(near(p,J['wrist'+q],J['index'+q]) for q in 'LR')<.05:share[i]=1.4
i=cKDTree(ce_).query(ce_,k=25)[1];share=np.median(share[i],1)
at=xatlas.Atlas();gr=[np.flatnonzero(share==q) for q in np.unique(share)]
for g_ in gr:
    u_,j_=np.unique(vs[g_],return_inverse=True);at.add_mesh((co[u_]*share[g_[0]]*100).astype(np.float32),j_.reshape(-1,3).astype(np.uint32))
co_=xatlas.ChartOptions();co_.max_cost=float(os.environ.get('CHART','4'));co_.normal_deviation_weight=1.;co_.max_iterations=3;po=xatlas.PackOptions();po.resolution=TS;po.padding=2;po.bilinear=True;po.create_image=False
lo_,hi_=1.,400.;area_=sum((np.linalg.norm(np.cross(co[vs[g_,1]]-co[vs[g_,0]],co[vs[g_,2]]-co[vs[g_,0]]),axis=1)/2).sum()*share[g_[0]]**2*1e4 for g_ in gr);po.texels_per_unit=float(np.sqrt(TS*TS*.78/area_))
for _ in range(8): # the most detail that still fits on one sheet
    at.generate(co_,po)
    if at.atlas_count<=1 and max(at.width,at.height)<=TS:break
    po.texels_per_unit*=.95
print('patches',at.chart_count,'sheet',at.width,at.height,'density',round(po.texels_per_unit,2));wh=max(at.width,at.height)
polys=[p.loop_indices[:] for p in me.polygons]
for k,g_ in enumerate(gr):
    _,idx,uv2=at[k];uv2=uv2*[at.width/wh,at.height/wh]
    for f,tr in zip(g_,idx):
        for li,q in zip(polys[f],tr):me.uv_layers[0].data[li].uv=(float(uv2[q][0]),float(uv2[q][1]))
me=ob.data
# skeleton
c=lambda a,b:(J[a]+J[b])/2
hips=c('hipL','hipR');sh=c('shoulderL','shoulderR');head=c('earL','earR');neck=sh*.55+np.array([head[0],chin,head[2]-.005])*.45
body=np.array([v.co for v in me.vertices]);tor=[pv(Vector(p)) for p in body if abs(p[2]-hips[1]-.08)<.02 and abs(p[0]-hips[0])<.09];hips[2]=(min(q[2] for q in tor)+max(q[2] for q in tor))/2 if tor else hips[2]
top=max([p[2] for p in body if np.hypot(p[0]-hx,-p[1]-hz)<wide] or [chin+.13]);lerp=lambda a,b,t:a+(b-a)*t
sp=lerp(hips,sh,.33);ch=lerp(hips,sh,.66)
B=[('still',None,np.array([0,-.5,0]),np.array([0,-.44,0])),('hips','still',hips,sp),('spine','hips',sp,ch),('chest','spine',ch,neck),('head','chest',neck,np.array([head[0],top,neck[2]]))]
for s in 'LR':
    wr,hand=J['wrist'+s],(J['index'+s]+J['pinky'+s])/2;hand=wr+(hand-wr)*1.9
    B+=[('upper'+s,'chest',J['shoulder'+s],J['elbow'+s]),('fore'+s,'upper'+s,J['elbow'+s],wr),('hand'+s,'fore'+s,wr,hand),
        ('thigh'+s,'hips',J['hip'+s]-[0,.02,0],J['knee'+s]),('shin'+s,'thigh'+s,J['knee'+s],J['ankle'+s]),('foot'+s,'shin'+s,J['ankle'+s],J['toe'+s])]
ad=bpy.data.armatures.new('a');ar=bpy.data.objects.new('a',ad);bpy.context.scene.collection.objects.link(ar);bpy.context.view_layer.objects.active=ar;ob.select_set(False);ar.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
for n,p,a,b in B:
    e=ad.edit_bones.new(n);e.head=b3(a);e.tail=b3(b)
    if p:e.parent=ad.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT');ob.select_set(True);bpy.context.view_layer.objects.active=ar;bpy.ops.object.parent_set(type='ARMATURE_AUTO')
names=[b[0] for b in B];W=np.zeros((len(me.vertices),len(B)),np.float32);gi={g.index:names.index(g.name) for g in ob.vertex_groups if g.name in names}
for v in me.vertices:
    for q in v.groups:
        if q.group in gi:W[v.index,gi[q.group]]=q.weight
P=np.array([pv(v.co) for v in me.vertices]);none=W.sum(1)<1e-4;print('unweighted',none.sum())
D=np.stack([[near(p,b[2],b[3]) for b in B] for p in P]);D[:,0]=9;W[:,0]=0
W[none]=0;W[np.flatnonzero(none),D[none].argmin(1)]=1
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra,connected_components
ed=np.array([e.vertices[:] for e in me.edges]);ln=np.linalg.norm(P[ed[:,0]]-P[ed[:,1]],axis=1);G=coo_matrix((ln,(ed[:,0],ed[:,1])),shape=(len(P),)*2).tocsr()
ix=names.index;loose={};LOW={}
for s_ in 'LR':
    el,wr,sho=J['elbow'+s_],J['wrist'+s_],J['shoulder'+s_];hand=B[ix('hand'+s_)][3];mid=(el+wr)/2;Lf,Lh,Lu=np.linalg.norm(el-wr),np.linalg.norm(hand-wr),np.linalg.norm(sho-el)
    seed=[i for i in range(len(P)) if near(P[i],mid-(wr-el)*.12,mid+(wr-el)*.12)<.035 and D[i].argmin()==ix('fore'+s_)]
    if seed: # only the forearm's own patch, never cloth that happens to be close
        _,cc=connected_components(G[seed][:,seed],directed=False);seed=[q for q,k in zip(seed,cc) if k==np.bincount(cc).argmax()]
    g=dijkstra(G,directed=False,indices=seed,min_only=True) if seed else np.full(len(P),9.)
    low=g<Lf*.5+Lh+.035;up=g<Lf*.5+Lu+.02
    W[~low,ix('fore'+s_)]=0;W[~low,ix('hand'+s_)]=0;W[~up,ix('upper'+s_)]=0
    LOW[s_]=low
    # the lower arm belongs to the arm alone
    along=np.array([(p-el)@(wr-el)/Lf**2 for p in P]);own=low&(along>.12)
    keep=[ix('upper'+s_),ix('fore'+s_),ix('hand'+s_)]
    W[np.ix_(own,[k for k in range(len(B)) if k not in keep])]=0;bad=own&(W.sum(1)<1e-4);W[bad,ix('fore'+s_)]=1
    # is anything that is not arm still attached to the hand?
    far=[i for i in np.flatnonzero(low&(g>Lf*.5)&(along>.6)) if near(P[i],wr,hand)>.06];print('  stray at',np.array([P[i] for i in far[:40:5]]).round(3).tolist(),'wrist',wr.round(3).tolist(),'hand',hand.round(3).tolist(),'Lf',round(float(Lf),3));loose[s_]=len(seed)>8 and len(far)<12;print('arm',s_,'seeds',len(seed),'reaches',low.sum(),'stray',len(far),'free',loose[s_])
# Anything that is not joined to the person rests on the ground: pets, and things they set down.
nc,piece=connected_components(G,directed=False) if True else (1,None);mine=piece[np.argmin(np.linalg.norm(P-ch,axis=1))]
near_head=piece[np.argmin(np.linalg.norm(P-(head+[0,.02,0]),axis=1))]
for k in range(nc):
    q=piece==k
    if k in(mine,near_head) or q.sum()<8:continue
    c0_=P[q];lowest=c0_[:,1].min()
    if lowest<-.3 and q.sum()>60:W[q]=0;W[q,ix('still')]=1;print('  resting piece',q.sum(),c0_.min(0).round(2),c0_.max(0).round(2))
for box in X.get('still',[]): # a pet that is fused to a leg can be boxed off by hand: x0,x1,y0,y1
    q=(P[:,0]>box[0])&(P[:,0]<box[1])&(P[:,1]>box[2])&(P[:,1]<box[3]);W[q]=0;W[q,ix('still')]=1
none=W.sum(1)<1e-4;arms=[0]+[k for k,b in enumerate(B) if b[0][:-1] in('upper','fore','hand')];D2=D.copy();D2[:,arms]=9;W[np.flatnonzero(none),D2[none].argmin(1)]=1;W/=W.sum(1,keepdims=True)
# colours, now that we know which surface is which
# (a triangle with no width in space can still own a wide strip of texture, painted for something else, and one
# whose texture position wraps from 1 to 0 would be drawn right across the sheet)
ab,ac=V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]];long=np.maximum.reduce([np.linalg.norm(q,axis=1) for q in(ab,ac,ab-ac)]);thin=np.linalg.norm(np.cross(ab,ac),axis=1)<.04*long**2;thin|=np.ptp(UV[F]%1,axis=1).max(1)>.5;print('widthless or wrapped',int(thin.sum()))
G0=F[(SEEN>=X.get('seen',7))&~thin];k0,p0,n0=texels(V,z['N'],G0,UV%1,S);tree=cKDTree(np.c_[p0,n0*.012]);c0=T[k0]
# stray texels along the borders of texture patches show up as dashes: outvote them with their neighbours in space
import cv2
rim=cv2.erode(np.pad(k0,1).astype(np.uint8),np.ones((7,7),np.uint8))[1:-1,1:-1][k0]==0;qq=np.c_[p0,n0*.012];it=cKDTree(qq[~rim]);ci=c0[~rim];rim=np.flatnonzero(rim);fix=0
for q in (np.array_split(rim,max(1,len(rim)//40000)) if not X.get('rays') else []):
    d,i=it.query(qq[q],k=24,workers=-1);c=ci[i];m=np.median(c,1);odd=(d[:,0]<.006)&((np.abs(c-c0[q][:,None]).max(2)<.08).mean(1)<.09);c0[q[odd]]=m[odd];fix+=odd.sum()
print('stray border texels',fix,'of',len(rim))
me=ob.data;me.calc_loop_triangles();LV=np.array([l.vertex_index for l in me.loops]);LU=np.array([l.uv[:] for l in me.uv_layers[0].data]);LT=np.array([t.loops[:] for t in me.loop_triangles])
LP=np.array([pv(v.co) for v in me.vertices])[LV];LN=np.array([[v.normal.x,v.normal.z,-v.normal.y] for v in me.vertices])[LV]
k1,p1,n1=texels(LP,LN,LT,LU,TS*2);q0,q1=np.c_[p0,n0*.012],np.c_[p1,n1*.012]
def fetch(tr,cs,q):
    d,i=tr.query(q,k=4,workers=-1);w=1/(d+1e-4);return (cs[i]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
if X.get('rays'):
    # Every spot of the small mesh looks straight at the detailed one and copies what it sees, first from very close, then from further out.
    from embreex import rtcore_scene as rs;from embreex.mesh_construction import TriangleMesh
    sc_=rs.EmbreeScene();TriangleMesh(sc_,V[G0].astype(np.float32));gu=UV[G0]%1;c1=np.zeros((len(p1),3),np.float32);todo=np.arange(len(p1));fn=np.cross(V[G0[:,1]]-V[G0[:,0]],V[G0[:,2]]-V[G0[:,0]]);fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12
    for lift,deep in((.0025,.0025),(.006,.005),(.013,.008)):
        o_=(p1[todo]+n1[todo]*lift).astype(np.float32);h=sc_.run(o_,(-n1[todo]).astype(np.float32),output=1);t_=h['primID'].astype(int);k=(t_>=0)&(h['tfar']<lift+deep)&((fn[t_]*n1[todo]).sum(1)>.2);t_=t_[k];u,v=h['u'][k][:,None],h['v'][k][:,None];q=gu[t_,0]*(1-u-v)+gu[t_,1]*u+gu[t_,2]*v
        x,y=q[:,0]*S-.5,(1-q[:,1])*S-.5;x0=np.clip(np.floor(x).astype(int),0,S-2);y0=np.clip(np.floor(y).astype(int),0,S-2);fx_=np.clip(x-x0,0,1)[:,None];fy_=np.clip(y-y0,0,1)[:,None];c1[todo[k]]=(T[y0,x0]*(1-fx_)+T[y0,x0+1]*fx_)*(1-fy_)+(T[y0+1,x0]*(1-fx_)+T[y0+1,x0+1]*fx_)*fy_;todo=todo[~k]
    print('straight looks',len(p1)-len(todo),'nearest instead',len(todo))
    if len(todo):c1[todo]=fetch(tree,c0,q1[todo])
else:
    c1=fetch(tree,c0,q1)
    # Where two layers are close, shrinking can leave the outer one nearer to the colours beneath it: look straight in from outside instead.
    few=cKDTree(np.c_[p0,n0*.002][::30]);cs_=c0[::30];edge=[]
    for a0 in range(0,len(q1),200000):
        c=cs_[few.query(np.c_[p1[a0:a0+200000],n1[a0:a0+200000]*.002],k=8,workers=-1)[1]];edge.append(np.ptp(c,axis=1).max(1)>.1)
    edge=np.flatnonzero(np.concatenate(edge)&(p1[:,1]<chin));sky=BVHTree.FromPolygons([Vector(v) for v in V],[tuple(int(q) for q in f) for f in G0]);hp,hn,hk=[],[],[]
    LIFT=X.get('lift',.012)
    for k in edge:
        n_=Vector(n1[k]);h=sky.ray_cast(Vector(p1[k])+n_*LIFT,-n_,LIFT+.006)
        if h[0] is not None and h[1].dot(n_)>.25:hp.append(h[0][:]);hn.append(h[1][:]);hk.append(k)
    if hk:c1[hk]=fetch(tree,c0,np.c_[np.array(hp),np.array(hn)*.012])
    print('looked in from outside',len(hk),'of',len(edge))
# Where a hand was cut loose, skin only takes skin colours and cloth only cloth.
if HAND:
    def vlab(c):
        c=np.where(c>.04045,((c+.055)/1.055)**2.4,c/12.92);m=c@np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]).T/np.array([.9505,1,1.089]);f=np.where(m>.008856,np.cbrt(np.maximum(m,1e-9)),7.787*m+16/116);return np.c_[116*f[:,1]-16,500*(f[:,0]-f[:,1]),200*(f[:,1]-f[:,2])]
    _,own1=cKDTree(P).query(p1,workers=-1)
    # texel ownership comes from its own triangle, not from whatever is closest
    _,fi,ba=raster(np.stack([LU[:,0]*TS*2,(1-LU[:,1])*TS*2],1),np.zeros(len(LU)),LT,TS*2,TS*2);tv=LV[LT[fi[k1]]]
    for s_,ref in HAND.items():
        if s_ not in LOW:continue
        wr,tip=J['wrist'+s_],B[ix('hand'+s_)][3];m0=np.linalg.norm(p0-(wr+tip)/2,axis=1)<.11;m1=np.linalg.norm(p1-(wr+tip)/2,axis=1)<.10;arm1=LOW[s_][tv].sum(1)>=2
        d0=vlab(c0[m0])-ref;sk=(np.abs(d0[:,1])+np.abs(d0[:,2])<17)&(np.abs(d0[:,0])<30);deep=~sk&(np.abs(d0[:,1])+np.abs(d0[:,2])>24)
        for want,src_ in((arm1,sk),(~arm1,deep)):
            t=m1&want
            if t.any() and src_.sum()>200:c1[t]=fetch(cKDTree(q0[m0][src_]),c0[m0][src_],q1[t])
if os.environ.get('DBG'):np.savez(os.environ['DBG'],p0=p0,c0=c0,n0=n0,p1=p1,c1=c1,n1=n1,k1=k1)
import cv2
t1=np.zeros((TS*2,TS*2,3),np.float32);t1[k1]=c1;_,lb=cv2.distanceTransformWithLabels((~k1).astype(np.uint8),cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);lut=np.zeros((lb.max()+1,3),np.float32);lut[lb[k1]]=c1;t1=lut[lb]
print('atlas used',round(k1.mean(),2));T=t1;S=TS*2;img=Image.fromarray((t1.clip(0,1)*255).astype(np.uint8))
hd=names.index('head');HD=np.array([headish(p,.03) for p in P]);W[HD]=0;W[HD,hd]=1  # nothing on the face may bend
# An arm must not drag the shirt or shorts, nor the body drag an arm.
adj=[[] for _ in P]
for e in me.edges:a,b=e.vertices;adj[a].append(b);adj[b].append(a)
for _ in range(3):W=np.array([.5*W[i]+.5*W[adj[i]].mean(0) if adj[i] else W[i] for i in range(len(P))])
W[HD]=0;W[HD,hd]=1
if X.get('perch'): # someone's animal on the shoulder rides with the chest
    from mathutils.kdtree import KDTree
    zf=np.load(pre+'_fit.npz');pf=zf['part'];cf=zf['V'][zf['F']].mean(1)
    def tree(q):
        q=q[::max(1,len(q)//40000)];t=KDTree(len(q));[t.insert(Vector(v),i) for i,v in enumerate(q)];t.balance();return t
    ta,tb_=tree(cf[pf>=2]),tree(cf[pf<2]);q=np.array([ta.find(Vector(p))[2]<tb_.find(Vector(p))[2] for p in P]);print('riding along',int(q.sum()));W[q]=0;W[q,names.index('chest')]=1
top4=np.argsort(-W,1)[:,:4];w4=np.take_along_axis(W,top4,1);w4/=w4.sum(1,keepdims=True)
# accessories: vertex-coloured, fixed to one bone
bvh=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get()) if False else BVHTree.FromPolygons([b3(p) for p in P],[tuple(p.vertices) for p in me.polygons])
def front(x,y):
    h=bvh.ray_cast(Vector((x,-1,y)),Vector((0,1,0)));return np.array([x,y,-h[0].y]),np.array([h[1].x,h[1].z,-h[1].y])
EP,EC,EF=[],[],[];EXB='chest'
def add(v,f,col):
    o=sum(map(len,EP));EP.append(np.array(v));EC.append(np.tile(col,(len(v),1)));EF.extend([[i+o for i in t] for t in f])
def tube(pts,r,col,n=6,flat=1):
    pts=np.array(pts,float);v=[];f=[];up=None
    for i,p in enumerate(pts):
        t=pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)];t/=np.linalg.norm(t);u=np.cross(t,[0,0,1] if abs(t[2])<.9 else [0,1,0]);u/=np.linalg.norm(u);w=np.cross(t,u)
        v+=[p+r*(np.cos(a)*u+flat*np.sin(a)*w) for a in np.arange(n)*2*np.pi/n]
    for i in range(len(pts)-1):
        for k in range(n):a,b,c_,d=i*n+k,i*n+(k+1)%n,(i+1)*n+k,(i+1)*n+(k+1)%n;f+=[[a,b,c_],[b,d,c_]]
    v+=[pts[0],pts[-1]];e=len(v)-2
    for k in range(n):f+=[[e,(k+1)%n,k],[e+1,(len(pts)-1)*n+k,(len(pts)-1)*n+(k+1)%n]]
    add(v,f,col)
if 'sunglasses' in X:
    q=X['sunglasses'];x0=q['x'];y=chin-.01
    # collar: the first shirt colour below the throat
    pb=[p.vertices[:] for p in me.polygons];uvd=me.uv_layers[0].data
    def at(x,y):
        h=bvh.ray_cast(Vector((x,-1,y)),Vector((0,1,0)));pl=me.polygons[h[2]];u=np.mean([uvd[i].uv[:] for i in pl.loop_indices],0);return T[min(S-1,int((1-u[1]%1)*S)),min(S-1,int(u[0]%1*S))]
    skin=lab(at(x0,chin-.012));y=chin-.012
    while y>.1:
        k=lab(at(x0,y))
        if abs(k[1]-skin[1])+abs(k[2]-skin[2])>14:break
        y-=.002
    print('collar at',round(x0,3),round(y,3));cy=y
    SZ=q.get('size',.096);dark=np.array([.06,.062,.075]);glass=np.array([.17,.175,.2]);tilt=q.get('tilt',.1)
    a,_=front(x0,cy-.006);b,_=front(x0-tilt*SZ,cy-SZ);down=(b-a)/np.linalg.norm(b-a);out_=np.array([0,0,1.]);side=np.cross(down,out_);side/=np.linalg.norm(side);out_=np.cross(side,down)
    # sit clear of the shirt along the whole length
    lift=max(0,max(front(*(a+down*SZ*t)[:2])[0][2]-(a+down*SZ*t)[2] for t in np.linspace(0,1,9)))+.0065
    pt=lambda s,d,o=0:a+down*d+side*s+out_*(lift+o)
    R_=SZ*.225;wd=SZ*.19
    for cdown in(.27,.76):
        o=SZ*cdown;ang=np.arange(16)*2*np.pi/16;sup=lambda t,p=.75:np.sign(t)*np.abs(t)**p
        ring=[pt(wd*sup(np.cos(t)),o+R_*sup(np.sin(t)),.0008*np.cos(t)**2) for t in ang];tube(ring+[ring[0]],.0026,dark,5)
        add(ring+[pt(0,o,.0004)],[[k,(k+1)%16,16] for k in range(16)]+[[(k+1)%16,k,16] for k in range(16)],glass)
    tube([pt(wd*.35,SZ*.46,.0005),pt(wd*.55,SZ*.515,.002),pt(wd*.35,SZ*.57,.0005)],.0024,dark,5)  # bridge
    hinge=pt(wd*.1,SZ*.045,0);tube([hinge,pt(wd*.35,SZ*.02,.001)],.0028,dark,5)
    rim,_=front(x0,cy);over=rim+np.array([0,.0075,.0035]);inside=rim+np.array([0,-.004,-.007]);tube([pt(wd*.35,SZ*.02,.001),pt(wd*.2,-SZ*.03,.001),over,inside,inside+np.array([0,-.03,-.004])],.0021,dark,5,1.5) # the arm tucked inside the collar
    tube([pt(wd*.6,SZ*.98,-.001),pt(wd*.2,SZ*.62,-.0035),pt(-wd*.1,SZ*.2,-.0035)],.0018,dark,5) # the other arm, folded behind
if 'butterfly' in X: # sits on the highest fingertip of one hand: hand, size, angle it was drawn from
    q=X['butterfly'];near_=np.linalg.norm(P-np.array(J['index'+q['hand']]),axis=1)<.06;tip=P[near_][P[near_][:,1].argmax()]+np.array([0,q.get('drop',-.004),0]);a_=np.radians(q.get('from',27));back=np.array([np.cos(a_),0,-np.sin(a_)]);toward=np.array([np.sin(a_),0,np.cos(a_)]);k_=q.get('size',.042)/190
    o_=np.array([(-2,4),(-30,60),(-38,110),(-25,165),(0,186),(30,165),(50,130),(75,100),(68,86),(95,75),(104,30),(95,4),(50,-4)],float);c_=np.array([32,70.]);i_=c_+(o_-c_)*.88;i_[0]=o_[0];i_[-1]=o_[-1];n_=len(o_);pink=np.array([.93,.42,.56]);dk=np.array([.12,.05,.09])
    for sgn in(1,-1):
        lean=np.radians(24)*sgn;w3=lambda v,e:tip+back*(v[0]*k_)+(np.array([0,1.,0])*np.cos(lean)+toward*np.sin(lean))*(v[1]*k_)+(toward*np.cos(lean)-np.array([0,1.,0])*np.sin(lean))*e
        for e in(.0004,-.0004):
            f=[[i,(i+1)%n_,n_] for i in range(n_)];add([w3(v,e) for v in i_]+[w3(c_,e)],f if e<0 else [t[::-1] for t in f],pink)
            f=[];[f.extend([[i,(i+1)%n_,i+n_],[(i+1)%n_,(i+1)%n_+n_,i+n_]]) for i in range(n_)];add([w3(v,e) for v in o_]+[w3(v,e) for v in i_],f if e<0 else [t[::-1] for t in f],dk)
    at_=lambda x,y,z=0:tip+back*(x*k_)+np.array([0,y*k_,0])+toward*z*k_
    tube([at_(60,2),at_(0,8),at_(-28,16)],.0016,dk,5);[tube([at_(-26,18),at_(-52,34,6*z),at_(-78,46,14*z)],.0005,dk,4) for z in(-1,1)];EXB='hand'+q['hand']
# split corners at texture seams, then pack
me.calc_loop_triangles();uvd=np.empty(len(me.loops)*2,np.float32);me.uv_layers[0].data.foreach_get('uv',uvd);uvd=uvd.reshape(-1,2)%1
VN=np.array([[v.normal.x,v.normal.z,-v.normal.y] for v in me.vertices]);key={};vi=[];vu=[];idx=[]
for t in me.loop_triangles:
    for lp in t.loops:
        v=me.loops[lp].vertex_index;u=np.round(uvd[lp]*65535).astype(int);k=(v,u[0],u[1])
        if k not in key:key[k]=len(vi);vi.append(v);vu.append(u)
        idx.append(key[k])
vi=np.array(vi);print('corners',len(vi),'triangles',len(idx)//3,'accessory triangles',len(EF))
lo=P.min(0);span=float((P.max(0)-lo).max());bio=io.BytesIO();img.resize((TS,TS),Image.LANCZOS).save(bio,'WEBP',quality=86,method=6)
A=[('p',np.round((P[vi]-lo)/span*65535).astype('<u2')),('n',np.round(VN[vi]*127).astype('i1')),('u',np.array(vu).astype('<u2')),('b',top4[vi].astype('u1')),('w',np.round(w4[vi]*255).astype('u1')),('i',np.array(idx).astype('<u2'))]
if EF:
    e=np.concatenate(EP);A+=[('ep',np.round((e-lo)/span*65535).clip(0,65535).astype('<u2')),('ec',np.round(np.concatenate(EC)*255).astype('u1')),('ei',np.array(EF).ravel().astype('<u2'))]
A.append(('t',np.frombuffer(bio.getvalue(),'u1')));off=0;H={'lo':lo.round(5).tolist(),'span':round(span,5),'bones':[[n,names.index(p) if p else -1,*np.round(a,4).tolist(),*np.round(b,4).tolist()] for n,p,a,b in B],'extraBone':names.index(EXB),'view':round(-float(z['p'][0]),4),'hello':X['wave'] if len(X.get('wave',''))>1 or loose.get(X.get('wave')) else 'nod','parts':{}}
blob=b''
for n,a in A:
    while len(blob)%4:blob+=b'\0'
    H['parts'][n]=[len(blob),a.size];blob+=a.tobytes()
h=json.dumps(H,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(out,'wb').write(struct.pack('<I',len(h))+h+blob)
import gzip;print('file',len(h)+len(blob),'zipped',len(gzip.compress(h+blob)),'texture',len(bio.getvalue()))
bpy.ops.wm.save_as_mainfile(filepath=out.replace('.bin','.blend'))
