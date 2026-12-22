"""Model the campus, field labs and sample stations from the illustration.

Run with Blender 5.1 (`blender --background --python src/buildings.py`) or with
the `bpy` package (`python src/buildings.py`). Coordinates follow the viewer:
X right, Y up, Z toward the reader. Writes buildings.json and Buildings.blend.
"""
from math import sin,cos,pi,sqrt,tau
import base64,json,os,random
import bpy,bmesh
import numpy as np
from mathutils import Vector as V,Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon

here=os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(41);R=rng.uniform
sites={};beads=[];viruses=[];pads=[]
M=Matrix();site=None
G=.49
WHITE,CREAM,STONE,GREY,DARK,INK=0xf4efe3,0xe9dfca,0xd9d2c2,0xa9a8ac,0x62616b,0x2b2d38
GLASS,BLUE,TEAL,BRICK,ROOF,BROWN,LEAF=0x3f5668,0x5b93c4,0x5e918b,0x9d4b3c,0x6d6b6c,0x7b6552,0x659339

def place(name,x,z,rot=0,s=1,pad=None,y=G):
    global M,site
    site=sites.setdefault(name,{})
    M=Matrix.Translation((x,y,z))@Matrix.Rotation(rot,4,'Y')@Matrix.Scale(s,4)
    if pad:pads.append([x,z,round(pad[0]*s,3),round(pad[1]*s,3),rot])
class at:
    """Temporary local transform."""
    def __init__(self,x=0,y=0,z=0,ry=0,rz=0,rx=0,s=1):
        self.m=Matrix.Translation((x,y,z))@Matrix.Rotation(ry,4,'Y')@Matrix.Rotation(rz,4,'Z')@Matrix.Rotation(rx,4,'X')@Matrix.Scale(s,4)
    def __enter__(self):
        global M;self.old=M;M=M@self.m
    def __exit__(self,*_):
        global M;M=self.old
def emit(kind,color,verts,faces):
    v,f,c=site.setdefault(kind,([],[],[]))
    o=len(v);v.extend(M@V(p) for p in verts);c.extend([color]*len(verts));f.extend(tuple(i+o for i in t) for t in faces)
def flat(kind,color,polys):
    """Separate vertices per face keep hard edges."""
    vs=[];fs=[]
    for p in polys:
        o=len(vs);vs+=p;fs+=[(o,o+i,o+i+1) for i in range(1,len(p)-1)]
    emit(kind,color,vs,fs)
def box(x,y,z,w,h,d,c,kind='solid',bevel=0):
    """Centre x/z, base y."""
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
    for v in bm.verts:v.co=(x+v.co.x*w,y+(v.co.y+.5)*h,z+v.co.z*d)
    if bevel:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=1,affect='EDGES')
    flat(kind,c,[[tuple(v.co) for v in f.verts] for f in bm.faces]);bm.free()
def extrude(poly,to3,a,b,c,kind='solid',smooth=False,cap=None):
    """Extrude a counter-clockwise outline between a and b. to3 maps (u,v,t) to space."""
    n=len(poly);area=sum(poly[i][0]*poly[(i+1)%n][1]-poly[(i+1)%n][0]*poly[i][1] for i in range(n))
    if area<0:poly=poly[::-1]
    A=[to3(u,v,a) for u,v in poly];B=[to3(u,v,b) for u,v in poly]
    e=(V(A[1])-V(A[0])).cross(V(B[0])-V(A[0]));mid=(V(A[0])+V(A[1]))/2
    # Outline orientation fixes which way the sides face.
    u0,v0=poly[0];u1,v1=poly[1];out=V(to3(u0+(v1-v0),v0-(u1-u0),a))-V(A[0]);flip=e.dot(out)<0
    side=lambda p:p[::-1] if flip else p
    if smooth:
        vs=A+B;fs=[]
        for i in range(n):
            j=(i+1)%n;q=side([i,j,n+j,n+i]);fs+=[(q[0],q[1],q[2]),(q[0],q[2],q[3])]
        emit(kind,c,vs,fs)
    else:flat(kind,c,[side([A[i],A[(i+1)%n],B[(i+1)%n],B[i]]) for i in range(n)])
    tris=tessellate_polygon([[V((u,v,0)) for u,v in poly]])
    axis=V(B[0])-V(A[0])
    for ring,sgn in ((A,-1),(B,1)):
        fs=[]
        for t in tris:
            nrm=(V(ring[t[1]])-V(ring[t[0]])).cross(V(ring[t[2]])-V(ring[t[0]]))
            fs.append(tuple(t) if nrm.dot(axis)*sgn>0 else tuple(t[::-1]))
        emit(kind,cap if cap is not None and sgn>0 else c,ring,fs)
plan=lambda poly,y0,y1,c,**k:extrude(poly,lambda u,v,t:(u,t,v),y0,y1,c,**k)          # footprint x,z
alongx=lambda poly,x0,x1,c,**k:extrude(poly,lambda u,v,t:(t,v,u),x0,x1,c,**k)        # profile z,y
alongz=lambda poly,z0,z1,c,**k:extrude(poly,lambda u,v,t:(u,v,t),z0,z1,c,**k)        # profile x,y
def ring(n,rx,ry=None,a0=0,a1=tau,cx=0,cy=0):
    ry=rx if ry is None else ry;full=abs(a1-a0-tau)<1e-6
    return [(cx+rx*cos(a0+(a1-a0)*i/(n if full else n-1)),cy+ry*sin(a0+(a1-a0)*i/(n if full else n-1))) for i in range(n)]
def cyl(x,y,z,r,h,c,n=14,kind='solid',cap=None):
    with at(x,y,z):plan(ring(n,r),0,h,c,smooth=True,kind=kind,cap=cap)
def dome(x,y,z,rx,ry,rz,c,kind='solid',n=20,m=7,open_=None):
    vs=[(x+rx*cos(j/m*pi/2)*cos(i/n*tau),y+ry*sin(j/m*pi/2),z+rz*cos(j/m*pi/2)*sin(i/n*tau)) for j in range(m+1) for i in range(n)]
    fs=[]
    for j in range(m):
        for i in range(n):
            if open_ and open_(i/n*tau,j/m):continue
            a,b=j*n+i,j*n+(i+1)%n;fs+=[(a,a+n,b),(b,a+n,b+n)]
    emit(kind,c,vs,fs)
def rod(a,b,r,c,n=6,kind='solid'):
    a,b=V(a),V(b);d=b-a;q=V((0,1,0)).rotation_difference(d).to_matrix().to_4x4()
    global M;old=M;M=M@Matrix.Translation(a)@q
    plan(ring(n,r),0,d.length,c,smooth=True,kind=kind);M=old
def ball(x,y,z,r,c,ry=None,rz=None,n=1,kind='solid'):
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=n,radius=1)
    emit(kind,c,[(x+v.co.x*r,y+v.co.y*(ry or r),z+v.co.z*(rz or r)) for v in bm.verts],[tuple(v.index for v in f.verts) for f in bm.faces]);bm.free()
def scale_of():return M.to_scale().x
def bead(x,y,z,r,c):
    p=M@V((x,y,z));beads.append([round(p.x*1e3),round(p.y*1e3),round(p.z*1e3),round(r*scale_of()*1e3),c])
def virus(x,y,z,r,c):
    p=M@V((x,y,z));viruses.append([round(p.x*1e3),round(p.y*1e3),round(p.z*1e3),round(r*scale_of()*1e3),c])
def panes(side,W,D,us,y,w,h,c=GLASS,t=.012,kind='glass'):
    """Windows on the front (+z) or on the left / right end."""
    for u in us:
        if side=='z':box(u,y,D/2,w,h,t,c,kind)
        else:box(W/2*side,y,u,t,h,w,c,kind)
def spread(n,span):return [(-.5+(i+.5)/n)*span for i in range(n)]
def parapet(W,D,H,c,roof,t=.03,h=.035):
    box(0,H,0,W-.02,.006,D-.02,roof)
    for s in (-1,1):
        box(s*(W-t)/2,H,0,t,h,D,c);box(0,H,s*(D-t)/2,W-2*t,h,t,c)
def bush(x,z,r):
    ball(x,r*.8,z,r,rng.choice([0x5d8a35,0x7ba43a,0x47762f]),ry=r*1.1)
    ball(x-.3*r,r*1.35,z+.2*r,r*.6,0x9cbf48)

# ------------------------------------------------------------ headquarters
def long_hall():
    W,D,H=.84,.42,.5
    box(0,0,0,W,H,D,0xd3cbb6,bevel=.008);parapet(W,D,H,0xe6e0d0,ROOF)
    for u in spread(9,W-.1):box(u,H+.006,0,.008,.008,D-.07,0x868483)
    for j in range(3):panes('z',W,D,[.13],.1+j*.125,.5,.062)
    for u in (-.19,-.27):box(u,.05,D/2,.028,H-.09,.02,0x5b5a55)
    box(-.33,0,D/2,.05,H,.05,0xe6e0d0)
    panes(-1,W,D,[0],.05,D-.07,H-.1,BLUE)
    for u in spread(4,D-.07)[:3]:box(-W/2-.008,.05,u+.044,.01,H-.1,.01,WHITE)
    box(-W/2-.008,.25,0,.01,.012,D-.07,WHITE)
def brick_hall():
    W,D,H=.68,.42,.55
    box(0,0,0,W,H,D,BRICK,bevel=.006);parapet(W,D,H,WHITE,ROOF,h=.045)
    box(.05,H+.006,0,W*.6,.03,D*.5,0x575659)
    for j in range(3):panes('z',W,D,spread(6,W-.2)[0:6],.2+j*.115,.052,.062)
    for u in spread(6,W-.2):box(u+.05,0,D/2+.012,.022,.13,.03,WHITE)
    box(.05,.13,D/2+.012,W-.14,.028,.036,WHITE)
    for j in range(3):panes(-1,W,D,spread(3,D-.12),.2+j*.115,.05,.062)
    # Pale stair tower on the corner nearest the reader
    box(-.27,0,D/2,.12,H+.07,.1,0xe7e3da,bevel=.006);box(-.27,.07,D/2+.052,.03,H-.1,.008,GREY)
    box(-W/2-.02,0,.05,.05,H+.05,.1,0xdcd7cc)
def library():
    W,D,H=.68,.36,.27
    box(0,0,0,W+.08,.03,D+.08,STONE);box(0,.03,0,W,H,D,WHITE,bevel=.006)
    parapet(W,D,H+.03,WHITE,0xd8d8cf,t=.045,h=.03)
    box(0,H+.036,0,W-.16,.028,D-.16,0x7cbab1);
    for u in spread(6,W-.16)[:5]:box(u+.043,H+.064,0,.008,.006,D-.16,0xb9ddd4)
    panes('z',W,D,[-.22,.22],.1,.15,.12);panes(1,W,D,[0],.1,.17,.12)
    for u in (-.22,.22):
        for k in (-.025,.025):box(u+k,.1,D/2+.008,.006,.12,.008,WHITE)
    box(0,.03,D/2+.04,.2,H+.02,.08,WHITE);panes('z',W,D+.17,[0],.07,.05,.15,INK)
    for u in (-.075,-.035,.035,.075):cyl(u,.05,D/2+.1,.012,.2,WHITE,8)
    alongz([(-.12,H+.05),(.12,H+.05),(0,H+.11)],D/2-.02,D/2+.12,WHITE)
    box(0,.245,D/2+.09,.22,.035,.06,WHITE)
    for i in range(4):box(0,0,D/2+.13+i*.028,.17,.055-.013*i,.03,WHITE)
    for u in (-.33,-.27,-.2,-.14,.15,.21,.28,.34):bush(u,D/2+.07+.02*sin(u*40),.032)
def institute():
    W,D,H=.94,.6,.76
    box(0,0,0,W+.12,.03,D+.12,STONE);box(.06,.03,0,W-.12,H,D,WHITE,bevel=.008)
    with at(.06,0,0):parapet(W-.12,D,H+.03,WHITE,0xe7e2d6)
    box(.1,H+.036,0,.46,.07,.3,0xf6f2e8,bevel=.006)
    for j in range(5):
        with at(.06):panes('z',W-.12,D,[0],.13+j*.128,W-.18,.056,0x4a7096)
    # Terraces step down toward the west lawn above a colonnade.
    for j in range(4):
        box(-W/2+.0+.03*j,.2+j*.09,0,.24-.045*j,.05,D-.06,WHITE);box(-W/2+.02+.03*j,.25+j*.09,0,.2-.04*j,.04,D-.1,0x4a7096,'glass')
    box(-W/2+.02,.03,0,.17,.17,D-.1,0x77828c)
    for u in spread(7,D-.08):box(-W/2-.09,.03,u,.026,.18,.026,WHITE)
def tower():
    W,D,H=.42,.42,.86
    box(-.03,0,-.03,W,H,D,WHITE,bevel=.006)
    for j in range(5):panes('z',W,D-.06,[-.17,-.09,0],.12+j*.14,.045,.075,INK)
    box(.13,0,.13,.17,H-.05,.19,BRICK,bevel=.006)
    box(.1,.5,.228,.09,.09,.01,GLASS,'glass');box(.1,.16,.228,.05,.1,.01,GLASS,'glass')
    box(.19,0,-.08,.05,H-.04,.28,0xd5e0e6)
    for j in range(6):
        for u in (-.17,-.08,.01):box(.218,.06+j*.125,u,.012,.085,.068,BLUE,'glass')
    # Undulating roof slab
    p=[(r*cos(a),r*sin(a)) for i in range(28) for a in [i/28*tau] for r in [.265+.032*sin(a*5)+.02*cos(a*3)]]
    plan(p,H,H+.06,CREAM,smooth=True);plan([(u*.82,v*.82) for u,v in p],H+.06,H+.085,WHITE,smooth=True)
def courtyard():
    H=.44
    def block(x,z,w,d,h):
        box(x,0,z,w,h,d,0xbcd0c8)
        for j in range(4):
            y=.045+j*h*.235
            box(x,y,z,w+.012,h*.13,d+.012,TEAL,'glass')
        box(x,h,z,w,.03,d,WHITE);box(x,h+.03,z,w-.05,.004,d-.05,BROWN)
    block(-.21,0,.3,.5,H);block(.23,.0,.26,.5,H+.03);block(.03,.14,.2,.2,H-.12)
    box(.02,0,-.1,.18,.05,.3,0x92a59c);box(.02,.05,-.1,.1,.24,.06,WHITE)
def towers():
    # Folded and curved volumes leaning against one another
    base=0xd9d8da
    box(0,0,.02,.5,.13,.46,WHITE,bevel=.006);box(0,.13,.02,.51,.028,.47,0x33608c)
    def fold(x,z,w,d,h,rz,rx,c,cap):
        with at(x,.12,z,rz=rz,rx=rx):
            box(0,0,0,w,h,d,c,bevel=.008);box(0,h,0,w+.02,.02,d+.02,cap)
            for j in range(int(h/.13)):box(0,.06+j*.13,d/2,w*.6,.045,.012,GLASS,'glass');box(w/2,.06+j*.13,0,.012,.045,d*.5,GLASS,'glass')
    fold(-.14,.1,.17,.18,.3,.1,.04,WHITE,BROWN)
    fold(-.05,-.08,.18,.18,.52,-.07,0,base,0x8b8a92)
    fold(.1,-.1,.15,.17,.6,.09,-.05,WHITE,BROWN)
    fold(-.18,-.1,.13,.14,.4,.16,0,base,BROWN)
    for x,z,r,h in ((.19,.16,.115,.36),(.2,-.04,.085,.5)):
        cyl(x,0,z,r,h,0xe4e2e4,20);cyl(x,h,z,r+.012,.02,WHITE,20);cyl(x,h+.02,z,r-.012,.01,BROWN,20)
        for k in range(3):
            a=.35+k*.5;box(x+(r)*cos(a),h*.25,z+(r)*sin(a),.02,h*.5,.02,GLASS,'glass')
    # Crumpled metal hoods
    for x,y,z,r,rz in ((.02,.66,-.08,.085,.5),(.12,.73,-.1,.07,-.4),(-.07,.62,.0,.06,.9)):
        with at(x,y,z,rz=rz):alongz(ring(9,r,r*.8,0,pi),-.075,.075,0x9a9ca8,smooth=True)
def great_dome():
    W,D,H=.94,.34,.32
    box(0,0,0,W+.05,.035,D+.06,STONE);box(0,.035,-.02,W-.1,H,D-.06,0xddd4c2)
    for x,w in ((-.39,.2),(.33,.24)):
        box(x,.035,.01,w,H+.03,D+.02,0xe8dfcd,bevel=.006);box(x,H+.065,.01,w-.05,.012,D-.04,BROWN)
        for u in (-.05,.05):box(x+u,.1,D/2+.02,.03,.17,.01,GLASS,'glass')
    box(-.04,H+.035,-.01,.44,.012,D-.12,BROWN);box(-.04,H+.0,.12,.5,.045,.05,0xf0e8d6)
    box(-.04,.05,D/2-.055,.48,H-.05,.012,0x8b8276)
    for u in spread(9,.48):cyl(-.04+u,.035,D/2-.025,.0155,H-.03,0xf3ebda,8)
    # Drum, dome and oculus
    with at(.08,0,-.17):
        box(0,0,0,.34,H+.09,.26,0xddd4c2);cyl(0,H+.09,0,.148,.06,0xeee6d5,22)
        for i in range(12):
            a=i/12*tau;box(.148*cos(a),H+.1,.148*sin(a),.014,.04,.014,0xb9ae9c)
        dome(0,H+.15,0,.135,.105,.135,0xd9d2c4,n=22);cyl(0,H+.245,0,.034,.022,0x8fc3c4,12)
    for u in (-.42,.2,.38):bush(u,D/2+.09,.034)
def wedge():
    # A V in plan with a rounded prow, vertical fins and planted roof
    outer=[(-.38,-.17),(-.24,-.27),(.0,.05),(.26,-.33),(.4,-.23)]
    prow=[(.1*cos(a)+.02,.2+.1*sin(a)) for a in [pi*(.15+.7*i/7) for i in range(8)]]
    p=outer+prow
    cx,cz=.01,-.02
    plan([(cx+(u-cx)*1.05,cz+(v-cz)*1.05) for u,v in p],0,.03,INK)
    def shell(k,y0,y1,c,**q):plan([(cx+(u-cx)*k,cz+(v-cz)*k) for u,v in p],y0,y1,c,**q)
    shell(1,.03,.5,WHITE)
    shell(.985,.5,.53,WHITE)
    inner=[(-.335,-.165),(-.245,-.225),(.0,.1),(.26,-.28),(.355,-.22),(.075,.215),(-.025,.215)]
    plan(inner,.53,.536,0x7d9b4a)
    for a,b in (((-.29,-.17),(-.02,.16)),((.3,-.23),(.05,.16))):
        for t in (.2,.5,.8):ball(mix(a[0],b[0],t),.55,mix(a[1],b[1],t),.03,0x5d8a35,ry=.018)
    for a,b in (((-.38,-.17),(-.07,.245)),((.4,-.23),(.11,.245))):
        d=V((b[0]-a[0],b[1]-a[1]));nx,nz=(-d.y,d.x) if a[0]<0 else (d.y,-d.x);L=d.length;nx/=L;nz/=L
        for i in range(8):
            t=(i+.5)/8;x,z=mix(a[0],b[0],t)+nx*.004,mix(a[1],b[1],t)+nz*.004
            with at(x,0,z,ry=-__import__('math').atan2(d.y,d.x)):
                box(0,.06,0,.02,.44,.016,0xe2dccf)
                if i in(1,2,5):box(.024,.1,0,.022,.34,.01,0x2f5a5e,'glass')
def mix(a,b,t):return a+(b-a)*t
def clinic():
    W,D,H=.54,.56,.44
    box(0,0,0,W,H,D,WHITE,bevel=.006)
    alongz([(-W/2-.02,H),(W/2+.02,H),(W/2+.02,H+.13),(-W/2-.02,H+.04)],-D/2-.02,D/2+.02,0xf7f3ea)
    box(W/2+.012,.03,-.05,.03,H+.09,.34,0x5b84ab,'glass');box(-W/2-.02,0,.1,.05,H,.18,0xe6e0d4)
    for j,(u,w) in enumerate(((.05,.3),(-.03,.34),(.07,.26),(0,.36),(.05,.22))):panes('z',W,D,[u],.06+j*.075,w,.032,0x2f6f70)
    for u in spread(5,D-.2):box(-W/2-.05,.12,.1+u*.35,.01,.22,.012,GREY)
    for u in (-.2,-.12,-.03,.08,.2):bush(u,D/2+.06,.034)
place('hq',-2.42,2.12,.51,pad=(.45,.24));long_hall()
place('hq',-1.61,1.63,.46,pad=(.37,.24));brick_hall()
place('hq',-.78,1.01,-.55,pad=(.38,.24));library()
place('hq',.45,1.82,.52,.9,pad=(.54,.36));institute()
place('hq',1.17,1.32,-.55,1.16,pad=(.25,.25));tower()
place('hq',1.04,3.36,.32,pad=(.38,.28));courtyard()
place('hq',1.86,3.2,-.56,1.12,pad=(.29,.27));towers()
place('hq',-1.73,3.86,-.61,pad=(.5,.24));great_dome()
place('hq',.02,4.32,-.24,1.08,pad=(.36,.29));wedge()
place('hq',-2.59,3.39,.17,pad=(.3,.31));clinic()

# ------------------------------------------------------- pier terminal
place('pier',5.12,3.79,.68,pad=(.66,.31),y=.45)
W,D=1.26,.5;arc=lambda r,ry,n=15:ring(n,r,ry,0,pi,cy=.27)
box(0,0,0,W+.08,.03,D+.08,STONE);box(.02,.03,0,W-.1,.24,D-.04,0xe3e7e8)
alongx(arc(.25,.24),-W/2+.06,W/2-.03,0x24527f,smooth=True)
for x in spread(5,W-.1)+[-W/2+.03,W/2-.02]:
    e=x<-.5 or x>.55
    a=ring(15,.262,.252,0,pi,cy=.27);b=ring(15,.235,.225,0,pi,cy=.27)[::-1]
    alongx(a+b,x-(.03 if e else .007),x+(.03 if e else .007),WHITE if e else 0xbcd3e4)
box(0,.505,0,W-.1,.012,.014,0xbcd3e4);box(0,.44,.18,W-.1,.012,.014,0xbcd3e4)
box(.06,.05,D/2,W-.3,.17,.05,0xcfd6da);box(.06,.075,D/2+.022,W-.36,.12,.012,0x5b8fc4,'glass')
for u in spread(6,W-.36)[:5]:box(.06+u+.075,.075,D/2+.03,.01,.12,.008,WHITE)
for s in (-1,1):box(-W/2+.0,.03,s*.235,.07,.27,.07,WHITE)
alongx([(-.13,.03),(.13,.03)]+ring(9,.13,.13,0,pi,cy=.24),-W/2-.0,-W/2+.05,0x4d5a66)
with at(-W/2-.005,.36,0,rz=pi/2):cyl(0,0,0,.055,.012,WHITE,14);cyl(0,.012,0,.043,.004,0x4a5661,14)

# -------------------------------------------------------- cancer base
def cutaway():
    """Two-storey teaching lab with open sides, sloping glazing and a planted roof."""
    W,D,H=.8,.74,.82;c=DARK;p=.05
    box(0,0,0,W+.04,.04,D+.04,c);box(0,.04,0,W-.04,.01,D-.04,0xe8e6ec)
    box(-W/2+.02,.04,0,.02,H-.06,D,0xf6f5f8);box(0,.04,-D/2+.02,W,H-.06,.02,0xfdfcff)
    for x in (-1,1):
        for z in (-1,1):
            h=.55 if z>0 else H-.04
            box(x*(W-p)/2,.0,z*(D-p)/2,p,h,p,c)
    for y in (.38,):
        box(0,y,0,W-.03,.036,D-.06,0xf4f3f7);box(0,y-.005,(D-p)/2,W,.05,p,c);box((W-p)/2,y-.005,0,p,.05,D,c)
    # The front storey tilts back to meet the roof
    top=H-.02
    for x in (-1,1):rod((x*(W-p)/2,.54,(D-p)/2),(x*(W-p)/2,top,D/2-.2),.026,c)
    rod((-(W-p)/2,.545,(D-p)/2),((W-p)/2,.545,(D-p)/2),.022,c)
    rod((0,.545,(D-p)/2),(0,top,D/2-.2),.013,c)
    box(0,top,-.1,W,.045,D-.2,c);box(0,top+.045,-.1,W-.07,.02,D-.27,WHITE)
    box(0,top+.06,-.1,W-.1,.022,D-.3,LEAF)
    for i in range(26):ball((W-.16)*(i*.618%1-.5),top+.085,-.1+(D-.36)*(i*.367%1-.5),R(.025,.045),[0x5d8a35,0x7ba43a,0x89b545][i%3],ry=.018)
    box(.14,.04,(D-p)/2,.022,.34,.022,c);box(-.16,.04,(D-p)/2,.022,.34,.022,c)
    flat('vault',0xcfe2ee,[[(-W/2+p,.55,D/2-.02),(W/2-p,.55,D/2-.02),(W/2-p,top,D/2-.2),(-W/2+p,top,D/2-.2)]])
    def scope(x,y,z,s):
        with at(x,y,z,s=s):
            box(0,0,0,.2,.03,.16,INK);box(-.06,.03,0,.05,.22,.07,0x4a4a55);cyl(.03,.03,0,.055,.02,GREY,10)
            with at(0,.2,0,rz=-.6):cyl(0,0,0,.035,.1,INK,10)
            cyl(.02,.09,0,.022,.09,INK,8)
    for a in ((-.24,.42,.12,1.),(.05,.42,.1,1.1),(.24,.42,-.12,.9)):scope(*a)
    for x,z,w in ((-.22,.12,.22),(.2,.0,.24)):
        box(x,.05,z,w,.11,.2,0xb9b7c4);box(x,.16,z,w+.02,.015,.22,WHITE)
    scope(-.22,.175,.12,.9);box(.2,.175,0,.2,.12,.12,0x4a4a55);box(.2,.2,.062,.14,.07,.006,0x9fc4dc,'glass')
    box(-.02,.05,-.24,.3,.26,.12,0x8c8a98);box(.24,.42,.14,.12,.05,.12,0xb9b7c4)
place('cancer',-10.6,-.42,-.571,.92,pad=(.44,.41));cutaway()

place('cancer',-11.12,-1.98,-.5,.78,pad=(.36,.27))
W,D,H=.7,.52,.2
box(0,0,0,W,.03,D,0xe9dcdc);box(0,.03,-D/2+.02,W,.36,.03,0xe6d8da)
for s in (-1,1):box(s*(W/2-.02),0,0,.04,H,D,0xeee4e4)
n=9;zs=5;pt=lambda i,k:(-(W/2+.02)*cos(i/n*pi),H+.27*sin(i/n*pi)+.012*sin(i*3+k*5),-D/2-.01+(D+.04)*k/zs)
for i in range(n):
    for k in range(zs):
        a,b,c,d=pt(i,k),pt(i+1,k),pt(i+1,k+1),pt(i,k+1);t=(i*7+k*5)
        flat('solid',[0xe89a94,0xd97a78,0xf0b3aa,0xc96566][t%4],[[a,d,c]]);flat('solid',[0xd97a78,0xf0b3aa,0xe38a86,0xcf6f70][(t+i)%4],[[a,c,b]])
        flat('solid',0xe9d9d9,[[tuple(V(q)-V((0,.012,0))) for q in (b,c,d,a)]])
for i in range(n):rod(pt(i,zs),pt(i+1,zs),.012,0x8d3f3e,5)
box(-.1,0,D/2+.05,.36,.12,.16,0xd9cccb);box(-.1,.12,D/2+.05,.36,.012,.16,WHITE)
for x,y,z,c in ((-.2,.15,.28,0xe07fa6),(-.08,.17,.3,0xe598b6),(.02,.16,.27,0x6fa3da),(-.02,.27,.05,0xe07fa6),(.12,.22,.0,0x6fa3da),(-.2,.24,.02,0x9ccf7c),(.2,.13,.14,0xf0c152)):
    for a in (.6,2.5,4.1,5.4):rod((x,y,z),(x+.055*cos(a),y+.055*sin(a),z),.018,c,6)

place('cancer',-12.05,-1.32,.45,.8,pad=(.2,.07))
box(0,0,0,.46,.03,.14,0xb7ae9f);box(0,.03,0,.4,.3,.018,WHITE)
for j,(u,w) in enumerate(((.05,.2),(.08,.12),(.02,.22))):box(u,.28-j*.03,.011,w,.01,.004,0x4a78bf)
for x in (-.03,.09):
    a=ring(14,.05,.05);b=ring(14,.036,.036)[::-1]
    with at(x,.13,.011):
        for i in range(14):rod((a[i][0],a[i][1],0),(a[(i+1)%14][0],a[(i+1)%14][1],0),.006,0x4a78bf,4)
for j in range(5):box(-.16,.07+j*.05,.011,.03,.014,.004,0x4a78bf)

# Upright sequencing panels
place('cancer',-11.8,-.56,-.5,1,pad=(.3,.2))
for i,(x,z,h) in enumerate(((-.24,-.1,.34),(-.08,-.14,.42),(.1,-.12,.36),(.24,-.04,.3),(-.18,.08,.33),(0,.05,.4),(.15,.12,.31))):
    with at(x,0,z,ry=.08*sin(i*5)):
        box(0,0,0,.15,.014,.05,0x9b9186);box(0,.014,0,.13,h,.014,0x2f9dbd,bevel=.003)
        for j in range(int(h/.045)):
            for k in range(3):
                if (i*7+j*5+k*3)%4:box(-.04+k*.04,.03+j*.045,.008,.026,.022,.004,0x9be3ee if (i+j+k)%3 else 0x1c6f92,'glow')

# Bead sorter with a sunken hopper and striped ramps
place('cancer',-9.32,-1.1,.72,.92,pad=(.38,.34))
with at(0,0,.03):box(0,0,0,.62,.05,.5,0x59657a,bevel=.006)
o,i_,y1,y0=.3,.19,.42,.1
flat('solid',0xe3e6e6,[[(-o,y1,-o),(-o,y1,o),(-i_,y1,i_),(-i_,y1,-i_)],[(-o,y1,o),(o,y1,o),(i_,y1,i_),(-i_,y1,i_)],[(o,y1,o),(o,y1,-o),(i_,y1,-i_),(i_,y1,i_)],[(o,y1,-o),(-o,y1,-o),(-i_,y1,-i_),(i_,y1,-i_)]])
for a in range(4):
    with at(ry=a*pi/2):
        flat('solid',0xc3cacd,[[(-o,y1-.035,o),(o,y1-.035,o),(o,y1,o),(-o,y1,o)],[(-.2,y0-.05,.2),(.2,y0-.05,.2),(.27,y1-.035,.27),(-.27,y1-.035,.27)],[(-o,y1-.035,o),(-.27,y1-.035,.27),(.27,y1-.035,.27),(o,y1-.035,o)]])
        flat('solid',0x8a9199,[[(-i_,y1,i_),(i_,y1,i_),(.12,.3,.12),(-.12,.3,.12)]])
for i in range(46):
    a=i*2.4;d=.17*sqrt((i+.5)/46);bead(d*1.05*cos(a),.37+.03*(1-d/.17)+R(-.01,.01),d*1.05*sin(a),.03,[0xf29bb8,0x9fd8e2,0xf7c9d6,0x74bfd6,0xf2b39a][i%5])
for i in range(9):
    t=i/8;box(-o-.02-.17*t,y1-.03-.36*t,.12+.02*t,.035,.03,.17,WHITE if i%2 else INK)
    a=t*1.7;box(.12+.0+.2*sin(a)*1.1,y1-.03-.36*t,o+.02+.16*(1-cos(a)),.1,.03,.032,WHITE if i%2 else INK)
for i in range(4):box(-.05,.2-.045*i,.29+.05*i,.09,.008,.06,0xf7f5ee)

# Kidney-shaped culture dish
place('cancer',-9.66,-2.78,.1,.92,pad=(.42,.34))
kid=[((.4+.07*cos(2*a)-.1*exp_)*cos(a),(.33-.17*exp_)*sin(a)) for i in range(36) for a in [i/36*tau] for exp_ in [2.718281828**(-((((a-2.2+pi)%tau)-pi)/.55)**2)]]
plan(kid,0,.05,0x8996a5,smooth=True)
inner=[(u*.9,v*.9) for u,v in kid]
def band(outer,inn,y0,y1,c,kind='solid'):
    n=len(outer);q=[]
    for i in range(n):
        j=(i+1)%n;a,b,d,e=outer[i],outer[j],inn[i],inn[j]
        q+=[[(a[0],y0,a[1]),(a[0],y1,a[1]),(b[0],y1,b[1]),(b[0],y0,b[1])],[(d[0],y1,d[1]),(d[0],y0,d[1]),(e[0],y0,e[1]),(e[0],y1,e[1])],[(a[0],y1,a[1]),(d[0],y1,d[1]),(e[0],y1,e[1]),(b[0],y1,b[1])]]
    flat(kind,c,q)
band(kid,inner,.05,.24,0xa6b4c2);band([(u*1.02,v*1.02) for u,v in kid],inner,.235,.255,0xdfe7ec)
plan(inner,.05,.09,0xc3ccd3)
for i in range(74):
    a=i*2.4;d=sqrt((i+.5)/74);u,v=kid[int((a%tau)/tau*36)%36]
    bead(u*.8*d,.12+.06*(1-d)+R(0,.03),v*.8*d,R(.032,.055),[0x5fbf7f,0xe2595f,0xf0a04a,0xf4cf5e,0x8fd6a4,0xef8a86][(i*5+i//7)%6])

# --------------------------------------------- inflammatory disease base
place('volcano',13.72,-3.12,.26,.95,pad=(.36,.32))
box(0,0,0,.72,.07,.6,0xc9bfba,bevel=.006);box(0,.07,0,.56,.07,.46,0xd8cfca,bevel=.006)
box(-.1,0,.33,.3,.045,.08,0xb7ada8);box(0,.14,0,.4,.13,.33,0xbab0ad,bevel=.006);box(0,.27,0,.46,.03,.38,0xe5deda,bevel=.006)
box(0,.3,0,.4,.004,.32,0x9b7f88)
for i in range(58):
    a=i*2.4;d=sqrt((i+.5)/58);bead(.185*d*cos(a),.31+.07*(1-d*d)+R(0,.012),.145*d*sin(a),R(.02,.032),[0xf08fae,0xe56f97,0xf7b6c9,0xf08fae,0x9fc4e8,0xd6e27a][i%6 if i<14 else i%4])
for u in (-.16,.16):box(u,.2,.167,.03,.03,.01,0x6f6664)

place('volcano',10.27,-2.52,.24,.9,pad=(.42,.26))
with at(-.14):
    box(0,0,0,.52,.1,.46,0xd6d2cf,bevel=.006)
    for j in range(4):
        for k in range(4):
            x,z=-.18+k*.12,-.15+j*.1;cyl(x,.1,z,.034,.06,0xb9bcc9,9);cyl(x,.16,z,.037,.02,0xe9e9ee,9);ball(x,.19,z,.032,0xc93a2c,ry=.026)
with at(.24,0,0):
    box(0,0,0,.035,.46,.46,0xdedad6)
    for j in range(3):
        for k in (-.13,0,.13):box(-.018,.07+j*.125,k,.012,.085,.085,INK,'glass')
    alongz([(.02,0),(.22,0),(.22,.07),(.02,.3)],-.19,.19,0xc3bfbd)

for x,z,k in ((11.0,-1.02,1),(11.42,-.96,1.12)):
    place('volcano',x,z,.3,.8*k,pad=(.12,.1))
    q=[(-.09,-.09),(.09,-.09),(.09,.09),(-.09,.09)]
    box(0,0,0,.2,.13,.17,0xc9c2bd,bevel=.008);box(0,.13,0,.16,.008,.13,0x5a4238)
    rod((0,.12,0),(.01,.32,0),.016,0x7a5a3c)
    for i in range(11):
        a=i*2.4;ball(.085*cos(a),.34+.021*i,.075*sin(a),R(.045,.075),[0xa9d636,0x86bd2f,0xc9e84e][i%3])

place('volcano',12.87,-1.42,0,.95,pad=(.42,.4))
cyl(0,0,0,.4,.05,0x6d7f8d,26);cyl(0,.05,0,.375,.03,0xdfe6e8,26)
for i in range(40):
    a=i*2.4;d=sqrt((i+.5)/40);bead(.31*d*cos(a),.12+.15*(1-d*d)*R(.5,1),.31*d*sin(a),R(.035,.06),[0xe96f9e,0x5fbf8f,0x5b9fd8,0xb8d65a,0xf3c78a,0x4f9a72][i%6])
dome(0,.06,0,.4,.33,.4,0xe6f4f8,'vault',26,8,open_=lambda a,h:abs(a-pi/2)<.35 and h<.4)

# --------------------------------------------- infectious disease base
place('infect',-8.6,7.5,-.615,1,pad=(.8,.42))
W,D=1.5,.74;prof=lambda r,ry,n=17:ring(n,r,ry,0,pi,cy=.06)
box(0,0,0,W,.05,D,0x9a9aa6,bevel=.008);box(0,.05,0,W-.06,.012,D-.06,0xf2f1f4)
for x,t in ((-W/2+.03,.03),(W/2-.03,.03)):
    a=ring(17,.365,.56,0,pi,cy=.05);b=ring(17,.32,.51,0,pi,cy=.05)[::-1];alongx(a+b,x-t,x+t,0xa9a9b6)
    box(x,.03,0,.06,.04,D,0xa9a9b6)
alongx(ring(15,.32,.51,0,pi,cy=.05),-W/2+.0,-W/2+.02,0xd5d5dd)
rod((-W/2,.61,0),(W/2,.61,0),.01,0xe9eef2)
n=16;vs=[];fs=[]
for i in range(n+1):
    a=i/n*pi
    for x in (-W/2+.05,W/2-.05):vs.append((x,.06+.545*sin(a),-.355*cos(a)))
for i in range(n):a=2*i;fs+=[(a,a+1,a+2),(a+2,a+1,a+3)]
emit('vault',0xdceaf2,vs,fs)
with at(-.27,.06,-.02):
    box(0,0,0,.76,.34,.42,0xc3c1c6,bevel=.008);box(0,.34,0,.72,.01,.38,0xdcdade)
    for u in (-.33,-.29,-.25,.25,.29,.33):box(u,.02,.212,.014,.29,.012,0x9d9ba4)
    box(0,.05,.212,.36,.23,.008,0xb1afb7)
    box(.382,.06,0,.012,.22,.33,0xe8e8ec);box(.39,.075,0,.008,.19,.3,0x14161f)
    for j in range(4):
        for k in range(5):
            if (j*3+k*5)%4!=1:box(.396,.09+j*.043,-.115+k*.056,.004,.022,.03,0xf1f4f8,'glow')
with at(.3,.06,.16):
    box(0,0,0,.2,.09,.13,0x6e6f86);box(0,.09,0,.22,.012,.15,WHITE);box(-.03,.1,0,.05,.06,.05,0xe6e8f0);box(.05,.1,0,.05,.045,.05,0xe6e8f0)
with at(.54,.06,-.04):
    box(0,0,0,.18,.03,.18,0x5f6b93);box(0,.27,0,.2,.03,.2,0x5f6b93)
    for x in (-.08,.08):
        for z in (-.08,.08):box(x,.03,z,.012,.24,.012,0x8f9cc4)
    for i in range(9):bead(.05*cos(i*2.4),.07+.02*i,.05*sin(i*2.4),.035,[0xf1f4fb,0xcfdcf2][i%2])
box(.2,.06,-.26,.7,.13,.1,0xd7d6de);box(.2,.19,-.26,.72,.012,.12,WHITE)

def glass_plate(rx,rz,h,body=0xb4b6bf):
    plan(ring(30,rx,rz),0,.05,body,smooth=True);plan(ring(30,rx*.94,rz*.94),.05,.075,0xe9e9ec,smooth=True)
    dome(0,.05,0,rx,h,rz,0xf2f7fa,'vault',30,8)
pinks=[0xe886ad,0xf0a9c4,0xd9699a]
place('infect',-9.256,10.16,-.57,1,pad=(.95,.7))
glass_plate(.88,.6,.36)
for i in range(30):
    a=i*2.4;d=sqrt((i+.5)/30);x,z=.74*d*cos(a),.47*d*sin(a)
    c,r=[(pinks[i%3],.115),(0x3f74d8,.075),(0xf0a65a,.08),(pinks[(i+1)%3],.13),(0x5b8ce6,.07),(0x8e9a62,.07)][i%6]
    virus(x,.075+r*.85+.04*(1-d),z,r*R(.85,1.15),c)
place('infect',-6.77,8.766,0,1,pad=(.42,.4))
glass_plate(.5,.48,.4,0xd9d2c6);cyl(0,.075,0,.36,.05,0x4c5563,24);cyl(0,.125,0,.34,.012,0xe9e9ec,24)
for i in range(17):
    a=i*2.4;d=sqrt((i+.5)/17);r=R(.055,.085);virus(.3*d*cos(a),.15+r*.7+.05*(1-d),.3*d*sin(a),r,[0x3fae9f,0xf0a04a,0xe2595f,0xf4cf5e,0x57c2b4,0xef8a86][i%6])
# Specimen jar
place('infect',-7.72,9.55,0,1,pad=(.17,.16))
cyl(0,0,0,.15,.07,0x5f6f8d,18);cyl(0,.07,0,.13,.012,0xe9e9ec,18)
for i in range(7):
    a=i*1.1;rod((.05*cos(a),.12+.03*i,.05*sin(a)),(.05*cos(a+1.1),.15+.03*i,.05*sin(a+1.1)),.024,[0x2f8f6b,0x57c2a0][i%2],6)
plan(ring(18,.128),.08,.38,0xeaf6f6,smooth=True,kind='vault');cyl(0,.38,0,.13,.02,0xf4f4f0,18)
# Projected anatomy on a dark plinth
place('infect',-7.35,10.72,.1,1.05,pad=(.3,.26))
cyl(0,0,0,.29,.1,0x46546b,24);cyl(0,.1,0,.27,.01,0x6f8bab,24)
C1,C2=0x36bfe0,0x9beaf5
limb=lambda a,b,r,c=C1:rod(a,b,r,c,7,'glow')
ball(0,.66,0,.045,C1,ry=.055,n=2,kind='glow');limb((0,.59,0),(0,.62,0),.018)
for s in (-1,1):
    limb((s*.03,.36,0),(s*.045,.58,0),.036);limb((s*.035,.36,0),(s*.05,.12,.01),.027)
    limb((s*.07,.57,0),(s*.12,.45,0),.018);limb((s*.12,.45,0),(s*.15,.35,.02),.015)
limb((0,.36,.03),(0,.56,.036),.01,C2)
for j in range(4):limb((-.045,.42+j*.035,.034),(.045,.42+j*.035,.034),.006,C2)
for x,y,z in ((-.22,.46,.02),(.2,.55,-.02),(.23,.22,.04),(-.2,.16,.06)):
    box(x,y,z,.11,.15,.008,0x1f86ad,'glow')
    for j in range(3):
        for k in range(2):box(x-.025+k*.05,y+.02+j*.042,z+.006,.03,.026,.004,C2,'glow')

# --------------------------------------------------------------- beach
WOOD,LOG,STRAW=0xa77f5a,0xc9a272,0xcf9a45
def tiki():
    n=6;P=lambda r,k:(r*cos(k*tau/n+.3),r*sin(k*tau/n+.3))
    for k in range(n):
        a,b=P(.27,k),P(.27,k+1);rod((a[0],0,a[1]),(a[0],.56,a[1]),.022,0xb98a45)
        if k!=4:
            rod((a[0],.23,a[1]),(b[0],.23,b[1]),.034,0xe3c165)
            for t in (.2,.4,.6,.8):x,z=mix(a[0],b[0],t),mix(a[1],b[1],t);rod((x,.02,z),(x,.22,z),.02,[0xd9b257,0xc99d45][int(t*10)%2])
        c=P(.42,k+.5);cyl(c[0],0,c[1],.03,.12,0xb98a45,6);cyl(c[0],.12,c[1],.055,.03,0xe3c165,8)
    # Shaggy thatch in overlapping rows with uneven ends
    m=26
    for y0,y1,r0,r1 in ((.44,.74,.44,.24),(.62,.9,.31,.12),(.8,1.03,.18,.012)):
        for k in range(m):
            a,b=k/m*tau,(k+1)/m*tau;w=1+.09*sin(k*5.3)+.05*sin(k*2.1);d=y0-.05*abs(sin(k*3.7))
            q=[(r0*w*cos(a),d,r0*w*sin(a)),(r1*cos(a),y1,r1*sin(a)),(r1*cos(b),y1,r1*sin(b)),(r0*w*cos(b),d,r0*w*sin(b))]
            flat('solid',[0xd6a24c,0xbd8237,0xe0b25c,0xc68f3f][(k*7+int(y0*10))%4],[q,q[::-1]])
def palm(h,lean,s):
    with at(s=s):
        top=None
        for j in range(9):
            t=j/9;a=(lean*t*t,h*t,0);t2=(j+1)/9;b=(lean*t2*t2,h*t2,0);rod(a,b,.045-.018*t,[0x9a5a3a,0x7f452d][j%2],7);top=b
        for k in range(5):a=k*1.3;ball(top[0]+.05*cos(a),top[1]-.03,top[2]+.05*sin(a),.034,0xb4502c)
        for k in range(9):
            a=k/9*tau+.2;L=.42+.06*sin(k*3);c=[0x5d9a35,0x8fbf3f,0x3f7d33][k%3];pr=None
            for j in range(7):
                t=j/6;r=L*t;y=top[1]+.17*sin(t*2.3)-.25*t*t;w=.085*sin(pi*min(1,t*.86+.12))*(1-.35*(j%2))
                m=V((top[0]+r*cos(a),y,top[2]+r*sin(a)));side=V((-sin(a),0,cos(a)))*w
                e=(m+side-V((0,w*.5,0)),m,m-side-V((0,w*.5,0)))
                if pr:
                    for i in (0,1):
                        q=[tuple(pr[i]),tuple(pr[i+1]),tuple(e[i+1]),tuple(e[i])];col=c if i else {0x5d9a35:0x82b843,0x8fbf3f:0xb2d454,0x3f7d33:0x5d9a35}[c];flat('solid',col,[q,q[::-1]])
                pr=e
def table():
    for k in range(4):box(0,.2,-.09+k*.06,.52,.018,.052,[WOOD,0xb48c66][k%2])
    for s in (-1,1):
        box(0,.115,s*.21,.52,.018,.08,0x9b7450)
        rod((s*.2,.2,-.05),(s*.2,0,-.2),.014,0x6f5038);rod((s*.2,.2,.05),(s*.2,0,.2),.014,0x6f5038);box(s*.2,.1,0,.02,.016,.42,0x6f5038)
def parasol(h,r,c1,c2):
    rod((0,0,0),(0,h+.1,0),.014,0xe9ddc8)
    for k in range(10):
        a,b=k/10*tau,(k+1)/10*tau;q=[(0,h+.1,0),(r*cos(b),h-.06,r*sin(b)),(r*cos(a),h-.06,r*sin(a))]
        flat('solid',c1 if k%2 else c2,[q,q[::-1]])
place('beach',-3.42,-2.08,.35,.86,pad=(.36,.34));tiki()
place('beach',-3.86,-2.62,.4,1,pad=(.1,.09));palm(.86,.14,1)
place('beach',-2.76,-.12,2.6,1,pad=(.1,.09));palm(.66,.13,.95)
place('beach',-2.56,-.0,.2,1,pad=(.08,.07));palm(.46,.08,.78)
place('beach',-4.93,-1.66,0,1.1,pad=(.2,.17))
rod((0,0,0),(.02,.33,0),.026,0xf0dcc0,8);dome(.02,.29,0,.2,.15,.2,0xd4492f,n=20,m=6);dome(.02,.29,0,.19,.02,.19,0xf0cdb5,n=20,m=2)
for k in range(11):
    e=.12+1.3*((k*.618)%1);a=k*2.4;ball(.02+.2*cos(e)*cos(a),.29+.15*sin(e),.2*cos(e)*sin(a),.024,0xfbeee0,ry=.012)
for x,z in ((-.14,.17),(.2,.13)):box(x,0,z,.13,.1,.1,LOG,bevel=.01);box(x-.05,.1,z,.03,.1,.1,0xb98f5f)
place('beach',-4.22,-1.98,.3,1,pad=(.09,.08));parasol(.46,.24,0xe0563a,0xf8efe2)
place('beach',-4.28,-1.62,.5,1,pad=(.2,.14));box(0,0,0,.4,.012,.26,0xc87479);box(0,.012,0,.36,.004,.22,0xd98d8f)
place('beach',-4.42,-.44,.4,.95,pad=(.22,.12))
box(-.06,.17,0,.3,.05,.17,0x7a5236);box(-.06,.215,0,.26,.01,.13,0x2c2320)
for k in range(12):ball(-.16+.018*k,.225,.045*sin(k*2.4),.014,[0xff7a2c,0xd8431e,0x3a2a25][k%3],kind='glow')
for x in (-.19,.07):
    for z in (-.07,.07):rod((x,0,z),(x,.18,z),.011,0x5b3b28)
box(.19,0,0,.16,.2,.14,0x8a6242);box(.19,.2,0,.18,.015,.16,LOG);box(.19,.215,-.06,.16,.13,.02,0x8a6242);box(.19,.09,.071,.12,.07,.006,0x5b3b28)
for x,z,r in ((-3.74,-.8,.35),(-3.0,-.84,.35),(-3.5,-1.36,.35)):place('beach',x,z,r,.88,pad=(.26,.21));table()
place('beach',-2.5,-.7,.12,1,pad=(.16,.06));box(0,.1,0,.3,.018,.07,0x4b7ba8)
for x in (-.11,.11):rod((x,.1,-.03),(x,0,-.04),.009,0x2f4d70);rod((x,.1,.03),(x,0,.04),.009,0x2f4d70)

# ------------------------------------------------- amber viral capsules
def capsule(open_side):
    cyl(0,0,0,.56,.035,0xb96c1d,30);cyl(0,.035,0,.52,.012,0xf0a63a,30)
    mouth=V((.42,.74,.26)).normalized()
    def cut(a,h):
        e=h*pi/2;d=V((cos(e)*cos(a),sin(e),cos(e)*sin(a)))
        return open_side and d.dot(mouth)>.74+.05*sin(a*5+1)+.03*sin(a*11)
    dome(0,.03,0,.555,.46,.5,0xf6b23c,'amber',44,16,open_=cut)
    dome(0,.03,0,.525,.43,.47,0xffd06a,'amber',44,16,open_=cut)
    if open_side:
        # A pale broken lip follows the opening.
        e1=mouth.orthogonal().normalized();e2=mouth.cross(e1);pr=None
        for i in range(41):
            q=i/40*tau;o=.72+.03*sin(q*5);d=(mouth*cos(o)+(e1*cos(q)+e2*sin(q))*sin(o));b=(d.x*.55,.03+d.y*.455,d.z*.495)
            if pr and d.y>.02 and pr[1]>.05:rod(pr,b,.014,0xffe3a0,5)
            pr=b
    lilac=[0x8f78c4,0x7a66b0,0xa58fd8]
    for i in range(9 if open_side else 6):
        a=i*2.4;d=sqrt((i+.5)/9);virus(.37*d*cos(a),.12+.13*(1-d)+.03*(i%3),.32*d*sin(a),.066,lilac[i%3])
    if open_side:
        for x,y,z,r in ((.16,.36,-.02,.07),(.3,.44,-.1,.075),(.2,.6,-.16,.062),(.44,.62,-.14,.075),(.31,.76,-.2,.055)):virus(x,y,z,r,lilac[2])
place('infect',-14.03,11.269,0,1,pad=(.56,.5));capsule(True)
place('infect',-13.751,12.942,.3,.74,pad=(.56,.5));capsule(False)

# --------------------------------------------------------------- export
def coded(v,f,c,ao):
    p=np.array([tuple(q) for q in v]);lo=p.min(0);span=(p.max(0)-lo).max();assert len(p)<65536
    rgb=np.array([[(k>>16)&255,(k>>8)&255,k&255] for k in c])*ao[:,None]
    b64=lambda a:base64.b64encode(a.tobytes()).decode()
    return {'lo':[round(float(x),4) for x in lo],'span':round(float(span),5),'p':b64(np.round((p-lo)/span*65535).astype('<u2')),
            'i':b64(np.array(f,dtype='<u2')),'tint':b64(np.clip(np.round(rgb),0,255).astype('u1'))}
out={'sites':{}};total=0
for name,kinds in sites.items():
    vs=[];fs=[]
    for k in kinds:
        if k in('vault','glow','amber'):continue
        v,f,_=kinds[k];o=len(vs);vs+=v;fs+=[tuple(i+o for i in t) for t in f]
    tree=BVHTree.FromPolygons(vs,fs);out['sites'][name]={}
    for k,(v,f,c) in kinds.items():
        ao=np.ones(len(v))
        if k in('solid','glass'):
            nrm=[V() for _ in v]
            for a,b,d in f:
                n=(v[b]-v[a]).cross(v[d]-v[a])
                for i in(a,b,d):nrm[i]+=n
            for i,p in enumerate(v):
                n=nrm[i].normalized() if nrm[i].length else V((0,1,0));open_=0;N=14
                q=V((0,0,1)).rotation_difference(n)
                for j in range(N):
                    z=1-(j+.5)/N;s=sqrt(1-z*z);a=j*2.39996;d=V((s*cos(a),s*sin(a),z));d.rotate(q)
                    h=tree.ray_cast(p+n*.006,d,.3)
                    ground=d.y<0 and (p.y-.49)/-d.y<.3
                    open_+=0 if h[0] and h[3]<.1 else .5 if h[0] or ground else 1
                ao[i]=.74+.26*min(1,1.15*open_/N)
        out['sites'][name][k]=coded(v,f,c,ao);total+=len(f)
        me=bpy.data.meshes.new(f'{name} {k}');me.from_pydata([(p.x,-p.z,p.y) for p in v],[],f)
        att=me.color_attributes.new('Paint','BYTE_COLOR','POINT')
        for i,h in enumerate(c):att.data[i].color_srgb=((h>>16&255)/255,(h>>8&255)/255,(h&255)/255,1)
        bpy.context.collection.objects.link(bpy.data.objects.new(f'{name} {k}',me))
        print(name,k,len(v),len(f))
# A coat of short knobs for the plated viruses
bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=2,radius=.8)
vv=[tuple(v.co) for v in bm.verts];ff=[tuple(v.index for v in t.verts) for t in bm.faces];bm.free()
for i in range(16):
    z=1-(i+.5)/8;s=sqrt(1-z*z);d=V((s*cos(i*2.4),z,s*sin(i*2.4)));e=d.orthogonal().normalized();g=d.cross(e);o=len(vv)
    for h,r in ((.72,.07),(1.04,.06),(1.08,.13),(1.22,.1)):
        vv+=[tuple(d*h+(e*cos(k*tau/5)+g*sin(k*tau/5))*r) for k in range(5)]
    vv.append(tuple(d*1.27))
    for j in range(3):
        for k in range(5):a,b=o+j*5+k,o+j*5+(k+1)%5;ff+=[(a,b,a+5),(b,b+5,a+5)]
    ff+=[(o+15+k,o+15+(k+1)%5,o+20) for k in range(5)]
out['virus']=coded([V(q) for q in vv],ff,[0xffffff]*len(vv),np.ones(len(vv)));del out['virus']['tint']
out.update(beads=beads,viruses=viruses,pads=pads)
with open(os.path.join(here,'buildings.json'),'w') as f:json.dump(out,f,separators=(',',':'))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(here,'Buildings.blend'),compress=True)
print('triangles',total,'beads',len(beads),'viruses',len(viruses))
