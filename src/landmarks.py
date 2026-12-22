"""Sculpt the tumour, stromal tissue, lava and dendritic cells for the island map.

Run with Blender 5.1 (`blender --background --python src/landmarks.py`) or with
the `bpy` package (`python src/landmarks.py`). Coordinates follow the viewer:
X right, Y up and Z toward the reader. Writes landmarks.json and Landmarks.blend.
"""
from math import sin,cos,pi,sqrt,exp,tau
import base64,json,os,random
import bpy,bmesh
import numpy as np
from mathutils import Vector as V,Matrix,noise
from mathutils.bvhtree import BVHTree

here=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(8616)
R=rng.uniform
up=lambda p:(p[0],-p[2],p[1])          # viewer -> Blender
mix=lambda a,b,t:a+(b-a)*t
def ink(a,b,t):
    t=max(0,min(1,t))
    return tuple(mix(x,y,t) for x,y in zip(a,b))
rgb=lambda h:((h>>16&255)/255,(h>>8&255)/255,(h&255)/255)
def packed(c):
    r,g,b=(max(0,min(255,round(x*255))) for x in c)
    return r<<16|g<<8|b

def mesh_object(name,verts,faces,color):
    me=bpy.data.meshes.new(name);me.from_pydata([up(v) for v in verts],[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);me.materials.append(mat)
    return ob
def fuse(name,blobs,voxel,color,smooth=4,tris=None):
    """Union ellipsoids (centre, radii) and remesh them into one continuous skin."""
    bm=bmesh.new()
    for c,r in blobs:
        r=(r,r,r) if isinstance(r,(int,float)) else r
        m=Matrix.Translation(up(c))@Matrix.Diagonal((r[0],r[2],r[1],1))
        bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1,matrix=m)
    me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    mat=bpy.data.materials.new(name);mat.diffuse_color=(*color,1);me.materials.append(mat)
    m=ob.modifiers.new('Fuse','REMESH');m.mode='VOXEL';m.voxel_size=voxel
    m=ob.modifiers.new('Relax','SMOOTH');m.factor=.5;m.iterations=smooth
    dep=bpy.context.evaluated_depsgraph_get()
    n=sum(len(p.vertices)-2 for p in ob.evaluated_get(dep).data.polygons)
    if tris and n>tris:
        m=ob.modifiers.new('Web density','DECIMATE');m.ratio=tris/n
    return bake(ob)
def bake(ob):
    dep=bpy.context.evaluated_depsgraph_get()
    me=bpy.data.meshes.new_from_object(ob.evaluated_get(dep))
    ob.modifiers.clear();ob.data=me
    me.calc_loop_triangles()
    P=[V((v.co.x,v.co.z,-v.co.y)) for v in me.vertices]
    F=[tuple(t.vertices) for t in me.loop_triangles]
    return ob,P,F
def shrink(P,F,keep):
    """Discard triangles that no camera can see, then compact the vertex list."""
    F=[f for f in F if any(keep[i] for i in f)]
    used=sorted({i for f in F for i in f});at={v:i for i,v in enumerate(used)}
    return used,[tuple(at[i] for i in f) for f in F]
def coded(P,F,**extra):
    p=np.array([tuple(v) for v in P]);lo=p.min(0);span=(p.max(0)-lo).max()
    b64=lambda a:base64.b64encode(a.tobytes()).decode()
    assert len(P)<65536
    out={'lo':[round(float(x),4) for x in lo],'span':round(float(span),5),
         'p':b64(np.round((p-lo)/span*65535).astype('<u2')),'i':b64(np.array(F,dtype='<u2'))}
    for k,a in extra.items():out[k]=b64(np.clip(np.round(np.array(a)*255),0,255).astype('u1'))
    return out

data={}
# ---------------------------------------------------------------- tumour
mass=[((-12.7,1.1,-6.15),1.62),((-11.1,1.5,-6.3),1.95),((-9.4,1.35,-6.35),1.72),((-7.95,.95,-6.1),1.2),((-14.0,.8,-5.75),.92),((-13.2,1,-5.2),1.15)]
lobes=list(mass)
# Florets: short chains of shrinking lobes that break up the skyline.
for i in range(58):
    a=i*2.39996;h=.1+.9*((i+.5)/58)
    s=sqrt(max(0,1-h*h))
    d=V((s*cos(a),h,s*sin(a)))
    p=V((-10.95+3.55*d.x,.75+2.65*d.y,-6.1+1.85*d.z))
    if d.z>.35 and p.x>-10.1 and p.x<-7.9 and p.y<2:continue
    out=V((d.x*.8,.55+d.y*.5,d.z*.7)).normalized()
    r=R(.36,.54)
    for k in range(2+(h>.4)+(i%3==0)):
        lobes.append((tuple(p),r))
        out=(out+V((R(-.45,.45),R(-.15,.35),R(-.35,.35)))).normalized()
        p=p+out*r*1.12;r*=R(.7,.86)
# Two feet and an overhang frame the necrotic hollow at the front.
for c,r in [((-10.5,.75,-4.25),.6),((-10.25,1.55,-4.2),.62),((-9.75,2.3,-4.2),.6),((-8.95,2.55,-4.15),.58),((-8.2,2.3,-4.2),.58),
            ((-7.55,1.7,-4.35),.6),((-7.2,.95,-4.3),.56),((-6.95,1.5,-4.95),.6),((-11.2,.7,-4.3),.5)]:lobes.append((c,r))
core,P,F=fuse('Tumour core',lobes,.11,(.03,.05,.2),3)
tree=BVHTree.FromPolygons(P,F)
def clear(p,n,reach=1.15,count=26):
    """Fraction of the hemisphere above p that is open: baked occlusion."""
    free=0
    for i in range(count):
        z=1-(i+.5)/count;s=sqrt(1-z*z);a=i*2.39996
        d=V((s*cos(a),s*sin(a),z))
        d.rotate(V((0,0,1)).rotation_difference(n))
        hit=tree.ray_cast(p+n*.03,d,reach)
        free+=1 if hit[0] is None else (hit[3]/reach)*.6
    return free/count
pa=np.array([tuple(v) for v in P]);fa=np.array(F)
tri=pa[fa];area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
nr=np.random.default_rng(37)
ids=nr.choice(len(fa),52000,p=area/area.sum());uv=nr.random((52000,2));f=uv.sum(1)>1;uv[f]=1-uv[f]
pts=tri[ids,0]+uv[:,:1]*(tri[ids,1]-tri[ids,0])+uv[:,1:]*(tri[ids,2]-tri[ids,0])
nor=np.cross(tri[ids,1]-tri[ids,0],tri[ids,2]-tri[ids,0]);nor/=np.linalg.norm(nor,axis=1)[:,None]
want=.075+.175*nr.random(52000)**2.3
want[:1500]=np.sort(want[:1500])[::-1]
want[9000:]=.06+.05*nr.random(43000)
alive=pts[:,1]>.36
cells=[]
ST=dict(c=V((-12.75,.95,-4.55)),r=V((2.0,2.05,1.12)))   # stromal mound
def in_stroma(p,k=1.14):
    q=V(((p.x-ST['c'].x)/ST['r'].x,(p.y-ST['c'].y)/ST['r'].y,(p.z-ST['c'].z)/ST['r'].z));return q.length<k
for i in range(52000):
    if not alive[i]:continue
    r=want[i];p=pts[i]
    alive&=np.linalg.norm(pts-p,axis=1)>.74*(r+np.minimum(want,r))
    v,n=V(p),V(nor[i])
    c=v+n*r*R(0,.75)
    if in_stroma(c):continue
    ao=clear(v,n)
    hollow=-10.05<c.x<-7.75 and c.y<1.95 and c.z>-5.5 and c.z<-4.35
    high=min(1,max(0,(c.y-.6)/3.8))
    tone=(ao-.42)*1.75+.2*high+.2*noise.noise(c*1.3)+R(-.17,.17)
    col=ink(ink(rgb(0x101a5c),rgb(0x2743cf),tone*1.15),rgb(0x6f8cff),(tone-.66)*1.5)
    if rng.random()<.11:col=ink(col,rgb(0x7f7ae6),.45)
    if hollow:col=ink(rgb(0x161826),rgb(0x34384f),ao+R(-.2,.2))
    cells.append((c,r,col))
print('tumour cells',len(cells))
_,q=shrink(P,F,[True]*len(P))
dec=core.modifiers.new('Web density','DECIMATE');dec.ratio=min(1,7000/len(F))
_,P2,F2=bake(core)
data['core']=coded(P2,F2)

# Blood cells and activated immune cells resting on the tumour.
rest=lambda x,y,z,o:(lambda h:h[0]+(h[1]+V((0,.2,.7))).normalized()*o)(tree.find_nearest(V((x,y,z))))
data['riders']=[[*(round(v,3) for v in rest(x,y,z,.24)),k] for x,y,z,k in [(-10.65,4.6,-4.9,1),(-9.75,3.0,-3.9,0),(-13.6,3.0,-4.9,0),(-7.75,4.2,-5.2,1)]]
data['germs']=[[*(round(v,3) for v in rest(x,y,z,.26)),r] for x,y,z,r in [(-10.55,3.45,-4.2,.17),(-11.3,2.95,-4,.15),(-10.9,2.45,-4,.17),(-8.75,3.7,-4.4,.13),(-7.9,4.5,-5,.14),(-13.2,4.3,-5.4,.12)]]

# --------------------------------------------------------------- stroma
stroma=[]
def lay(c,n,along,s,w,col):
    """Orient the long axis along the surface and the flat face along n."""
    x=(along-n*along.dot(n)).normalized();y=n.cross(x)
    q=Matrix((x,y,n)).transposed().to_quaternion()
    stroma.append((c,q,s,w,col))
rows=17
for j in range(rows):
    lat=-.18+(j+.5)/rows*1.6
    ring=cos(lat);m=max(3,round(12*ring))
    for i in range(m+1):
        a=(i+.5*(j%2))/m*pi*1.16-.08*pi+R(-.05,.05)
        d=V((-cos(a)*ring,sin(lat)+R(-.025,.025),sin(a)*ring))
        c=ST['c']+V((d.x*ST['r'].x,d.y*ST['r'].y,d.z*ST['r'].z))
        c+=V((0,0,.09*sin(j*2.1+i)))
        n=V((d.x/ST['r'].x,d.y/ST['r'].y,d.z/ST['r'].z)).normalized()
        n=(n+V((-.12,-.3,.05))).normalized()     # shingle: upper edge tucks under
        if c.y<.42:continue
        along=V((1,-.36+R(-.16,.16)-.12*d.x,.1))
        t=.5+.5*sin(i*2.7+j*1.9)*.8+R(-.2,.2)
        col=ink(rgb(0x9b7488),rgb(0xcda9b0),t)
        lay(c,n,along,R(.4,.52),R(.155,.195),col)
for x,y,z,a in [(-11.7,3.75,-4.2,-.4),(-10.6,3.2,-3.9,-.2),(-9.2,3.4,-3.95,.75),(-10.75,2.35,-3.7,-.15),(-14.75,1.1,-4.2,-1.3),(-14.65,.62,-3.5,-1.0)]:
    hit=tree.find_nearest(V((x,y,z)))
    p,n=(hit[0],hit[1]) if x>-14 else (V((x,y,z)),V((-.3,.4,1)).normalized())
    n=(n+V((0,.3,.8))).normalized()
    lay(p+n*.27,n,V((cos(a),sin(a),0)),.42,.17,ink(rgb(0xb08a98),rgb(0xd4b0b4),rng.random()))
print('stroma cells',len(stroma))

# ------------------------------------------------------------- volcano
def slope(a,t):
    r=(1.36+2.34*max(t,0)**1.5)*(1+(.5+.6*t)*(.079*sin(7*a+.5)+.054*cos(12*a)+.026*sin(19*a+t*7)))
    return V((10.715+.028*t+r*cos(a)*(.968-.094*cos(a)),.5+5.337*(1-t)+(.152*sin(5*a)+.104*sin(13*a))*(1-t),-5.118-.166*t+(.49-.086*t)*r*sin(a)))
def spline(pts,n):
    pts=[V(p) for p in pts];pts=[pts[0]*2-pts[1]]+pts+[pts[-1]*2-pts[-2]]
    out=[]
    m=len(pts)-3
    for i in range(n+1):
        u=min(i/n*m,m-1e-6);k=int(u);t=u-k;a,b,c,d=pts[k:k+4]
        out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    return out
def cone(a0,a1,t0,t1,wig=.05,ph=0,n=26):
    out=[]
    for i in range(n+1):
        q=i/n;t=mix(t0,t1,q)
        out.append(slope(mix(a0,a1,q)+wig*sin(q*7+ph)+wig*.45*sin(q*17+ph*2),t))
    return out
G=.5
ground=lambda *xz:[V((x,G,z)) for x,z in xz]
flows=[]                                 # path, start width, end width
def flow(path,w0,w1,n=70):
    # Even spacing by distance keeps long ground runs as smooth as the cone.
    fine=spline(path,900);run=[0]
    for a,b in zip(fine,fine[1:]):run.append(run[-1]+(b-a).length)
    m=max(20,round(run[-1]/.055));p=[fine[int(np.searchsorted(run,run[-1]*i/m*.9999))] for i in range(m+1)]
    flows.append((p,w0,w1));return p
flow(cone(3.12,3.0,0,.97,.07,.4)+ground((6.85,-4.95),(6.35,-4.6)),.2,.15)
flow(cone(2.32,2.42,0,1,.085,1.2)+ground((8.55,-3.35),(8.0,-3.02),(7.35,-2.86),(6.85,-2.72)),.24,.25,96)
flow(cone(1.8,1.92,.02,1,.06,2.6)+ground((9.5,-3.14),(8.9,-3.0),(8.2,-2.98)),.17,.2)
flow(cone(1.13,1.12,0,1,.085,.2)+ground((12.55,-2.75)),.23,.17)
flow(ground((12.45,-2.95),(12.35,-2.2),(12.05,-1.75),(11.85,-1.1),(11.75,-.45)),.24,.2)
flow(ground((12.5,-2.8),(12.42,-1.9),(12.32,-1.2),(12.4,-.4)),.16,.15)
flow(ground((12.55,-2.85),(12.95,-2.35),(13.35,-1.75),(13.62,-1.2),(13.62,-.75)),.23,.2)
flow(cone(.28,.2,0,.8,.06,1.5),.17,.07)
flow(cone(-.5,-.62,0,1,.08,2.),.2,.17)
flow(cone(-1.35,-1.25,0,1,.08,.9),.21,.18)
flow(cone(-2.2,-2.35,0,.95,.08,3.1),.2,.15)
flow(cone(2.62,2.72,.33,.8,.09,1.),.1,.05)
flow(cone(-2.75,-2.9,.0,.7,.07,.5),.13,.06)
blobs=[];heat=[]                         # heat samples: position, radius, distance along flow
for k,(path,w0,w1) in enumerate(flows):
    run=0
    for i,p in enumerate(path):
        q=i/len(path)
        if i:run+=(p-path[i-1]).length
        w=mix(w0,w1,q)*.62*(1+.2*sin(run*2.3+k*2)+.13*sin(run*5.7+k)+.55*exp(-((q-1)/.12)**2));p.y=max(p.y,.56)
        blobs.append((tuple(p),(w,w*.55,w)));blobs.append((tuple(p),(w*1.42,w*.3,w*1.42)));heat.append((p,w,run,k))
# Lava drapes over the rim: long tongues at each channel, short arcs between.
mouths=[3.12,2.32,1.8,1.13,.28,-.5,-1.35,-2.2,-2.75]
for i in range(150):
    a=i/150*tau
    reach=.035+.13*max(exp(-((((a-m+pi)%tau)-pi)/.17)**2) for m in mouths)+.012*sin(a*23)
    for j in range(5):
        t=reach*j/4;p=slope(a,t);w=.125-.045*j/4
        blobs.append((tuple(p),(w,w*.8,w)));heat.append((p,w*1.1,t*6+.2*sin(a*9),20))
# Pools where lava meets the sea. where lava meets the sea.
def pool(cx,cz,sx,sz,n,s,turn=0):
    for i in range(n):
        a=i*2.39996;d=sqrt((i+.5)/n);x,z=d*sx*cos(a),d*sz*sin(a)
        p=V((cx+x*cos(turn)-z*sin(turn),.47-.06*d,cz+x*sin(turn)+z*cos(turn)))
        w=s*(1.12-.35*d)*R(.8,1.2);blobs.append((tuple(p),(w,w*.52,w)));heat.append((p,w,2+d,21))
pool(6.75,-2.55,.62,.5,24,.28,.5)
pool(12.2,-.38,.95,.24,28,.24,.03)
pool(13.55,-.72,.42,.24,12,.2,-.5)
lava,P,F=fuse('Lava',blobs,.036,(.9,.25,.04),3,30000)
def under(p):
    """Depth below the cone surface, by the cone's own height at this angle."""
    from math import atan2
    if p.y<.53:return .3-p.y
    t=1-(p.y-.5)/5.337;c=slope(0,t);best=9
    a=atan2((p.z+5.118+.166*t)/(.49-.086*t),p.x-10.715)
    s=slope(a,max(0,min(1,t)))
    rs=sqrt((s.x-10.715)**2+(s.z+5.118+.166*t)**2);rp=sqrt((p.x-10.715)**2+(p.z+5.118+.166*t)**2)
    return rs-rp
used,F=shrink(P,F,[under(p)<.09 for p in P]);P=[P[i] for i in used]
hp=np.array([tuple(h[0]) for h in heat]);hw=np.array([h[1] for h in heat]);hs=np.array([h[2] for h in heat])
H=[];S=[]
# Measure heat across each channel, ignoring depth along the local surface normal.
def face(p):
    if p.y<.6:return (0,1,0)
    from math import atan2
    t=1-(p.y-.5)/5.337;a=atan2((p.z+5.118+.166*t)/(.49-.086*t),p.x-10.715);t=max(.02,min(.97,t))
    n=(slope(a,t+.02)-slope(a,t-.02)).cross(slope(a-.03,t)-slope(a+.03,t)).normalized()
    return tuple(n if n.y>0 else -n)
hn=np.array([face(h[0]) for h in heat])
for p in P:
    q=np.array(tuple(p))-hp;q-=hn*(q*hn).sum(1)[:,None]*.9
    d=np.linalg.norm(q,axis=1)/hw
    k=int(d.argmin());H.append(max(0,min(1,1.2-.98*float(d[k]))));S.append((hs[k]/9)%1)
data['lava']=coded(P,F,heat=H,run=S)
print('lava',len(P),len(F))
data['paths']=[[[round(x,3) for x in p] for p in path[::6]] for path,w0,w1 in flows[:11]]
# Cells carried by the flows
warm=[0xf4701a,0xff9b28,0xffc84a,0xe2401a,0xffb638]
for k,(path,w0,w1) in enumerate(flows):
    if k>10:continue
    n=round(len(path)/5.5)
    for j in range(n):
        q=(j+R(0,.8))/n
        if q>.98:continue
        p=path[int(q*(len(path)-1))];w=mix(w0,w1,q)
        r=(R(.035,.07) if rng.random()<.62 else R(.09,.155))*(.62+w*1.5)
        o=V((R(-.7,.7)*w,w*.3,R(-.4,.7)*w))
        cells.append((p+o,r,rgb(rng.choice(warm))))
for cx,cz,sx,sz,n in [(6.75,-2.5,.75,.5,24),(12.2,-.36,1.1,.2,20),(13.55,-.66,.42,.2,9)]:
    for i in range(n):
        a=i*2.4;d=sqrt((i+.5)/n);r=R(.06,.17)
        cells.append((V((cx+d*sx*cos(a),.56+r*.35,cz+d*sz*sin(a))),r,rgb(rng.choice(warm))))
# A heaped eruption: pale and largest at the heart, deeper orange outside
for i in range(104):
    h=(i+.5)/104;a=i*2.39996
    d=1.2*sqrt(1-h**1.35);r=R(.1,.22)*(1.2+.35*h)
    if i%6==0:r*=1.35
    p=V((10.715+d*cos(a)*1.02,5.66+1.15*h+R(-.04,.1),-5.118+d*sin(a)*.5))
    col=ink(rgb(0xffee6a),rgb(0xff7d1a),1.15-1.5*h+R(-.3,.3))
    cells.append((p,r,col))

# ------------------------------------------------- dendritic cells
arms=[]
def limb(path,r0,r1,n=48):
    p=spline(path,n)
    for i,v in enumerate(p):arms.append((tuple(v),mix(r0,max(r1,.024),(i/n)**.7)))
nuclei=[]
for a,t,k in [(2.06,.5,1.),(1.5,.5,1.05),(.42,.38,.9)]:
    at=lambda da,dt:slope(a+da*k,t+dt*k)+V((0,.035,.05))
    for j in range(-4,5):arms.append((tuple(at(.012*sin(j),j*.017)),.105*k*sqrt(1-(j/5.5)**2)))
    limb([at(0,-.05),at(.02,-.13),at(-.015,-.2),at(.03,-.27)],.062,.02)
    limb([at(.02,-.12),at(.07,-.17),at(.09,-.22)],.04,.016)
    limb([at(0,.05),at(-.02,.12),at(.02,.19),at(.05,.27),at(.03,.33)],.06,.018)
    limb([at(-.02,.11),at(-.09,.17),at(-.11,.24),at(-.15,.3)],.05,.016)
    limb([at(.02,.19),at(-.02,.24),at(-.03,.3)],.036,.014)
    nuclei.append((at(0,0)+V((0,.05,.085)),.052*k))
hold=lambda x,y,z:(lambda h:h[0]+(h[1]+V((0,.3,.6))).normalized()*.2)(tree.find_nearest(V((x,y,z))))
for x,y,z in [(-7.35,3.35,-4.7),(-6.75,2.15,-4.6)]:
    for j in range(-3,4):arms.append((tuple(hold(x+.05*j,y+.012*j,z)),.15*sqrt(1-(j/4.6)**2)))
    limb([hold(x-.12,y-.03,z),hold(x-.45,y-.12,z),hold(x-.8,y-.3,z),hold(x-1.2,y-.38,z)],.085,.022)
    limb([hold(x-.4,y-.1,z),hold(x-.62,y-.38,z),hold(x-.7,y-.7,z)],.055,.02)
    limb([hold(x-.45,y-.1,z),hold(x-.8,y+.02,z),hold(x-1.15,y+.14,z)],.055,.018)
    limb([hold(x-.8,y-.3,z),hold(x-1.0,y-.55,z)],.04,.016)
    nuclei.append((hold(x,y,z)+V((0,.05,.11)),.08))
_,P,F=fuse('Dendritic cells',arms,.018,(.95,.4,.07),2,9000)
data['nerves']=coded(P,F);print('nerves',len(P),len(F))
data['nuclei']=[[*(round(x,3) for x in p),round(r,3)] for p,r in nuclei]

# ------------------------------------------------------ reusable forms
def ico(name,n,fn=lambda v:v):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=n,radius=1)
    vs=[fn(v.co.copy()) for v in bm.verts];fs=[tuple(v.index for v in f.verts) for f in bm.faces];bm.free()
    data[name]=coded(vs,fs);return vs,fs
def lens(v):
    w=max(0,1-abs(v.x)**1.7)
    s=sqrt(max(1e-6,1-v.x*v.x))
    return V((v.x*1.04,v.y/s*w+.13*sin(v.x*2.6),v.z*(.62 if v.z>0 else .4)))
def crown():
    # Overlapping rounded clumps. Hidden undersides are left out.
    vs=[];fs=[]
    lobes=[((0,.34,0),.62)]+[((.56*cos(a),.02+.16*sin(i*2.1),.56*sin(a)),.5+.07*cos(i*3)) for i in range(5) for a in [i*tau/5+.3]]+[((.3*cos(2.2),.58,.3*sin(2.2)),.4)]
    for k,(c,r) in enumerate(lobes):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=1);o=len(vs)
        bm.verts.ensure_lookup_table()
        C=V(c)
        def buried(p):return any(j!=k and (p-V(d)).length<q*.9 for j,(d,q) in enumerate(lobes))
        P=[C+V((v.co.x*r,v.co.y*r*1.05,v.co.z*r)) for v in bm.verts]
        use={};
        for f in bm.faces:
            q=[P[v.index] for v in f.verts]
            if sum(q,V())[1]/3<-.36 or all(buried(p) for p in q):continue
            fs.append(tuple(use.setdefault(v.index,o+len(use)) for v in f.verts))
        for i,_ in sorted(use.items(),key=lambda z:z[1]):vs.append(P[i])
        bm.free()
    data['crown']=coded(vs,fs);print('crown',len(vs),len(fs))
crown()
round_=ico('sphere',2);leaf=ico('lens',2,lens)
data['cells']=[[round(c.x*1e3),round(c.y*1e3),round(c.z*1e3),round(r*1e3),packed(k)] for c,r,k in cells]
data['stroma']=[[*(round(x,3) for x in c),*(round(x,3) for x in (q.x,q.y,q.z,q.w)),round(s,3),round(w,3),packed(k)] for c,q,s,w,k in stroma]
with open(os.path.join(here,'landmarks.json'),'w') as f:json.dump(data,f,separators=(',',':'))

# Editable copy: linked instances so one sculpt updates every cell.
def scatter(name,shape,items):
    base=mesh_object(name,shape[0],shape[1],(1,1,1)).data
    bpy.data.objects.remove(bpy.data.objects[name])
    for p in base.polygons:p.use_smooth=True
    col=bpy.data.collections.new(name);bpy.context.scene.collection.children.link(col)
    base.materials[0].use_nodes=False
    for i,(m,k) in enumerate(items):
        o=bpy.data.objects.new(f'{name} {i}',base);o.matrix_world=m;o.color=(*k,1);col.objects.link(o)
Z=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
scatter('Cell',round_,[(Matrix.Translation(up(c))@Matrix.Scale(r,4),k) for c,r,k in cells])
scatter('Stromal cell',leaf,[(Z@Matrix.Translation(c)@q.to_matrix().to_4x4()@Matrix.Diagonal((s,w,.15,1))@Z.inverted(),k) for c,q,s,w,k in stroma])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here,'Landmarks.blend'),compress=True)
