"""Collaboration Hub: terminal, dock, railings, signs, seaplanes and ducks, as read off the drawing"""
import numpy as np,cv2
EL=35;SEA='#5f9fcd';SOIL='#4f8fc4';HIGH=50            # the land and the dock stand this many pixels above the water
EDGE=[(0,1292),(50,1273),(120,1255),(200,1241),(255,1216),(290,1180),(310,1130),(320,1080),(321,1035),(326,995),(348,966),(392,944),(450,926),(510,919),(570,925),(640,938),(700,947),(780,945),(860,926),(930,900),(1000,868),(1046,841),
 (1352,674),(1460,600),(1560,549),(1640,506),(1700,480),(1780,436),(1855,398),(1888,368),(1899,330),(1892,295),(1874,262),(1860,232),(1862,203),(1882,177),(1920,161),(1960,158),(2000,165),(2030,186),(2055,214),(2084,235),(2130,242),(2182,237),(2230,218),(2262,178),(2286,130),(2308,78),(2332,46),(2372,27),(2420,4),(2462,-22),(2500,-50)]
LAND=EDGE+[(0,-50)]
DECK=[(1046,840),(1352,673),(1748,908),(2325,580),(2511,687),(1236,1417),(1051,1317),(1460,1079)]
def build(s):
    p=s.prism
    p(DECK,HIGH)
    L,F,R=(1018,180),(1272,312),(1818,28);p([L,(L[0]+R[0]-F[0],L[1]+R[1]-F[1]),R,F],HIGH+290,HIGH)
    ax=np.array([546.,-284.]);arch=lambda w,h,t,n=16:[(1147.5+w*np.cos(a)+ax[0]*t,248+.52*w*np.cos(a)+ax[1]*t-h*np.sin(a),HIGH+290+h*np.sin(a)) for a in np.linspace(0,np.pi,n+1)]
    a,b=arch(93,165,0),arch(93,165,.045);c,d=arch(86,157,.045),arch(86,157,.975)
    s.plate(a+[(1018,180,HIGH+290),(1021,468,HIGH),(1272,606,HIGH),(1272,312,HIGH+290)])           # gable with the clock
    s.skin('rim',a,b);s.skin('glass',c,d);s.plate(b,back=True);s.plate(d,back=True)
    p([(1318,360),(1778,120),(1804,133),(1351,376)],HIGH+228,HIGH)
    for q in SIGNS:s.sign(q['panel'])
line=lambda a,b,u:(u,a[1]+(b[1]-a[1])*(u-a[0])/(b[0]-a[0]))
def panel(q,g):return [(u,v,line(*g,u)[1]-v) for u,v in q]
SIGNS=[dict(feet=[(1421,1080,680),(1671,943,541)],panel=panel([(1430,681),(1430,780),(1667,640),(1667,548)],((1421,1080),(1671,943)))),
 dict(feet=[(1108,1342,990),(1276,1432,1080)],panel=panel([(1114,995),(1114,1064),(1270,1156),(1270,1085)],((1108,1342),(1276,1432)))),
 dict(feet=[(2268,682,342),(2426,763,432)],panel=panel([(2277,351),(2277,418),(2420,497),(2420,441)],((2268,682),(2426,763))))]
RAIL=58
RAILS=[([(1205,1350),(2477,625)],[1232,1350,1450,1563,1661,1752,1856,1956,2054,2168,2271,2372,2462],0),
 ([(1040,1270),(1468,1016)],[1075,1182,1300,1395,1458],0),([(1468,1016),(1052,772)],[1380,1303,1222,1140,1066],0),
 ([(1052,772),(1030,764),(1005,763),(975,772),(930,800),(870,828),(800,850),(720,868),(670,864),(620,852),(570,847),(500,855),(420,872),(355,892),(310,916),(285,948),(272,990),(270,1040),(271,1085),(258,1130),(225,1161),(185,1180),(140,1186),(95,1187),(50,1205),(2,1232)],[922,800,672,547,405,(279,965),(262,1120),140,14],1),
 ([(1312,590),(1740,845)],[1318,1395,1490,1593,1702],0),([(1740,845),(2315,527)],[1822,1925,2023,2122,2213,2300],0),
 ([(1312,590),(1560,455),(1745,358),(1815,322),(1848,298),(1862,268),(1852,238),(1832,205),(1823,165),(1826,122),(1850,96),(1890,79),(1935,73),(1985,80),(2032,106),(2078,144),(2122,162),(2170,157),(2214,138),(2236,104),(2247,62),(2268,27),(2305,2),(2345,-16),(2390,-34)],[1408,1510,1607,1690,1772,(1856,285),(1832,112),1902,1975,2048,2128,2220,2285],1)]
TIRES=[(22,1378),(148,1312),(305,1250),(363,1143),(388,1020),(520,985),(680,1005),(826,990),(975,935),(1428,655),(1588,592),(1744,522),(1869,447),(1893,308),(1944,216),(2052,280),(2200,280),(2308,185),(2416,64)]
PLANES=[(2373,1126,(-.76,.65),((255,96,56),(234,80,66),(188,36,46),(112,14,18)),((106,98,150),(82,74,124))),
 (705,1434,(.767,.64),((255,155,58),(222,128,70),(184,82,54),(112,42,20)),((98,120,146),(70,92,120))),
 (1062,1090,(.73,-.68),((214,194,48),(188,158,46),(162,114,2),(100,66,0)),((178,214,228),(120,160,180))),
 (2529,238,(-.77,-.64),((178,210,28),(166,170,30),(146,132,2),(84,76,0)),((178,214,228),(120,160,180)))]
DUCKS=[(1862,572,1.,(-1,.25)),(1920,572,.95,(-1,.3)),(1830,637,.95,(-1,.2)),(1892,643,.98,(-1,.5)),(1953,640,.68,(-.8,.6)),(1905,508,.68,(-.7,.7))]
def rails():
    from roads import smooth
    for pts,posts,soft in RAILS:
        p=smooth(pts,4) if soft else np.array(pts,float);at=[]
        d=np.vstack([np.linspace(a,b,40) for a,b in zip(p,p[1:])])
        for q in posts:at.append(d[np.linalg.norm(d-q,axis=1).argmin()] if isinstance(q,tuple) else d[np.abs(d[:,0]-q).argmin()])
        yield p,at
def extras(k):
    out=[];top,lite,side,post=(150,135,152),(184,166,181),(42,28,35),(76,74,86)
    for p,at in rails():
        k.ribbon([k.at(u,v,HIGH+RAIL) for u,v in p],23,10,top,side,95,lite)
        for u,v in at:a=k.at(u,v,HIGH+RAIL);h=(RAIL/k.cos-8)/2;k.box(a-[0,8+h,0],np.array([[.707,0,.707],[0,1,0],[-.707,0,.707]]),(8,h,8),post)
    for q in SIGNS:
        for u,g,v in q['feet']:a=k.at(u,g-HIGH,HIGH);h=(g-v-HIGH)/k.cos/2;k.box(a+[0,h,0],np.array([[.707,0,.707],[0,1,0],[-.707,0,.707]]),(6,h,6),(206,209,211))
    e=np.array([[u,(v+HIGH)/k.sin] for u,v in EDGE]);m=(e[1:]+e[:-1])/2;d=np.diff(e,axis=0);n=np.stack([-d[:,1],d[:,0]],1);n/=np.linalg.norm(n,axis=1,keepdims=True)
    for u,v in TIRES:
        c=k.at(u,v,24);w=1/(np.linalg.norm(m-c[[0,2]],axis=1)+15)**3;o=(n*w[:,None]).sum(0);o/=np.linalg.norm(o);k.ring(c,(o[0],0,o[1]),30,15,(92,59,27),(58,33,8))
    out.append(k.take())
    from kit import seaplane,duck
    for i,(u,v,f,c,pr) in enumerate(PLANES):seaplane(k,u,v,f,c,pr);out.append(k.take(float=[u,v],beat=i*1.7,sway=.022,rise=.02))
    for i,(u,v,s,f) in enumerate(DUCKS):duck(k,u,v,s,f);out.append(k.take(float=[u,v],beat=i*1.1+.4,sway=.05,rise=.012))
    return out
def cover(art,lab):
    """everything in the drawing that is rebuilt from plain colours, so it can be lifted off the ground and the deck"""
    H,W=art.shape[:2];m=np.zeros((H,W),np.uint8);i=lambda p:np.round(np.asarray(p)).astype(np.int32)
    for p,at in rails():
        cv2.polylines(m,[i(p+[0,4])],False,1,46)
        for u,v in at:cv2.line(m,i((u,v)),i((u,v+100)),1,44)
    for q in SIGNS:
        cv2.fillPoly(m,[i([a[:2] for a in q['panel']])],1);cv2.polylines(m,[i([a[:2] for a in q['panel']])],True,1,10)
        for u,g,v in q['feet']:cv2.line(m,i((u,v-3)),i((u,g-HIGH+4)),1,20)
    for u,v in TIRES:cv2.circle(m,(u,v),54,1,-1)
    L,a,b=lab[...,0],lab[...,1],lab[...,2]
    for x0,y0,x1,y1 in((2150,890,2650,1230),(430,1200,930,1530),(790,920,1270,1230),(2340,60,2820,380),(1790,470,2000,660)):
        q=((b[y0:y1,x0:x1]>2)|((L[y0:y1,x0:x1]<58)&(a[y0:y1,x0:x1]>3))).astype(np.uint8);m[y0:y1,x0:x1]|=cv2.dilate(cv2.morphologyEx(q,cv2.MORPH_CLOSE,np.ones((9,9))),np.ones((7,7)))
    for x,y,r in((2283,1122,62),(800,1438,58),(1130,995,45),(2455,165,48)):cv2.circle(m,(x,y),r,1,-1)   # propellers
    return m
ROADS=[([(255,-40),(400,45),(520,110),(640,190),(735,290),(785,390),(800,480),(832,580),(815,665),(740,712),(600,740),(450,768),(320,808),(215,870),(120,975),(50,1050),(-40,1125)],44),([(800,440),(870,385),(960,348),(1040,331),(1120,336),(1190,356),(1245,392)],41)]
leafy=lambda l:((l[...,1]<-6)&(l[...,0]<74)&(l[...,2]>14))|((l[...,1]<-9)&(np.hypot(l[...,1],l[...,2])>56))
CELLS=[];CREEPERS=dict(purple1=('#8a5a72',0));CREEP={'purple1':(290,220,640,450)}
def mend(art,hole):
    """planks run on under the railings: each hidden bit of deck is filled along its own plank"""
    H,W=hole.shape;l=cv2.cvtColor((art/255).astype(np.float32),cv2.COLOR_RGB2LAB);hole=hole|cv2.dilate(((l[...,0]>76)|(l[...,2]<-2)|(l[...,0]<38)).astype(np.uint8),np.ones((9,9)));out=art.copy();deck=np.zeros((H,W),np.uint8);cv2.fillPoly(deck,[np.array(DECK,np.int32)],1);deck=cv2.erode(deck,np.ones((5,5)));pier=np.zeros((H,W),np.uint8);cv2.fillPoly(pier,[np.array([(1051,1317),(1236,1417),(2511,687),(2325,580)],np.int32)],1)
    for part,k in((pier,.5725),(1-pier,-.5725)):
        m=(deck>0)&(part>0);u=np.arange(W);dy=int(abs(k)*W)+4
        for v0 in range(-dy,H+dy): # one sloping line at a time
            v=np.round(v0+k*u).astype(int);ok=(v>=0)&(v<H);x=u[ok];y=v[ok];q=m[y,x]
            if not q.any():continue
            x,y=x[q],y[q];h=hole[y,x]>0
            if not h.any() or h.all():continue
            good=np.where(~h)[0];n=np.abs(np.where(h)[0][:,None]-good[None]).argmin(1);out[y[h],x[h]]=art[y[good[n]],x[good[n]]]
    for a,b in(((1198,752),(1605,985)),((1470,1070),(1748,907))):cv2.line(out,a,b,(88,70,66),5,cv2.LINE_AA)   # the two long joints
    return out,deck
SIDES=[[(1051,1317),(1236,1417),(2511,687),(2514,742),(1236,1474),(1048,1372)],[(1046,840),(1460,1079),(1462,1134),(1044,908)]]
