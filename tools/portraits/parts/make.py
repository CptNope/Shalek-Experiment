"""make.py n [stage...] : one person from finished parts to a small animated file. stages: head body pets join joints rig
Run it from a work folder that holds b/ (these json files and the drawings), m/, log/ and binN/, next to a copy of this repository named shalek."""
import sys,json,os,subprocess as sp,numpy as np,time,shutil
from PIL import Image
T='../shalek/tools/portraits/';U='/mnt/user-data/uploads/output/shalek/parts/';G=json.load(open('b/geo.json'));P=json.load(open('b/pose.json'));CF=json.load(open('b/people.json')) if os.path.exists('b/people.json') else {}
n=int(sys.argv[1]);ST=sys.argv[2:] or ['head','body','pets','join','joints','rig'];a=f't{n:02d}';c=CF.get(str(n),{});pick=c.get('pick',{});az=c.get('az',G[a+'az'])
glb=lambda k:next(f for f in(f'{U}{k}_m{pick.get(k,7)}_0000{i}_.glb' for i in(3,2,1)) if os.path.exists(f))
def run(*v,**e):
    t=time.time();r=sp.run([sys.executable,*map(str,v)],env={**os.environ,'POSE':'/home/claude/pose',**{k:str(x) for k,x in e.items()}},capture_output=True,text=True);open(f'log/{a}.log','a').write(' '.join(map(str,v))+'\n'+r.stdout+r.stderr[-3000:]+'\n')
    print(a,os.path.basename(str(v[0])),round(time.time()-t),'s',([l for l in r.stdout.split('\n') if any(w in l for w in('matched','taken off','file','throat','patches'))] or [''])[:4],'FAILED '+r.stderr[-700:] if r.returncode else '',flush=True)
    if r.returncode:sys.exit(1)
def sk():
    import cv2
    s,ox,oy,x0,y0=G[a+'h'];q=P[str(n)];X=((q[7][0]+q[8][0])/2+q[0][0])/2;Y=q[0][1]+abs(q[7][0]-q[8][0])*.08;i=np.array(Image.open(f'b/d_{a}h.png').convert('RGB'));x,y=int((X-x0)*s+ox),int((Y-y0)*s+oy);v=np.median(i[y-14:y+14,x-14:x+14].reshape(-1,3),0);return cv2.cvtColor((v/255).astype(np.float32).reshape(1,1,3),cv2.COLOR_RGB2LAB)[0,0].round(1).tolist()
def top(k): # an animal's face is in the upper part of its drawing, and the drawing is right about it
    b=Image.open(f'b/d_{k}.png').split()[-1].getbbox();return f'{b[0]},{b[1]},{b[2]},{b[1]+(b[3]-b[1])*.42:.0f}'
def nk():
    q=P[str(n)];u=abs(q[7][0]-q[8][0]);e=(q[7][0]+q[8][0])/2;h=(q[11][0]+q[12][0])/2;return f'{e*.6+h*.4:.0f},{u*.42:.0f},{q[0][1]+u*c.get('chinline',.66):.0f},{max(q[11][1],q[12][1])+u*.1:.0f}'
def hr():
    import cv2
    s,ox,oy,x0,y0=G[a+'h'];q=P[str(n)];i=np.array(Image.open(f'b/d_{a}h.png'));L=cv2.cvtColor((i[...,:3]/255).astype(np.float32),cv2.COLOR_RGB2LAB);top=int((q[0][1]*.32-y0)*s+oy);X=int(((q[7][0]+q[8][0])/2-x0)*s+ox);z=np.zeros((1024,1024),bool);z[:top,X-150:X+150]=1;z&=i[...,3]>200;return np.median(L[z],0).round(1).tolist()
LONG={8,9,14,16,19,21,22,23,25,27,28,29,32,33,34,36}
if 'head' in ST:
    s,ox,oy,x0,y0=G[a+'h'];q=P[str(n)];f=lambda i:((q[i][0]-x0)*s+ox,(q[i][1]-y0)*s+oy);el,er,no=f(7),f(8),f(0);u=abs(el[0]-er[0]);m=(el[0]+er[0])/2;ey=(f(2)[1]+f(5)[1])/2;fx=(m+no[0])/2
    keep=c.get('keep',f'{fx-u*.52:.0f},{ey-u*.3:.0f},{fx+u*.52:.0f},{ey+u*.22:.0f};{fx-u*.36:.0f},{ey:.0f},{fx+u*.36:.0f},{no[1]+u*.52:.0f}');match=f'{m-u*.75:.0f},{ey-u*.8:.0f},{m+u*.75:.0f},{no[1]+u*.7:.0f}'
    run(T+'strip.py',glb(a+'h'),f'm/{a}h.glb',c.get('strip',.45),DARKEST=c.get('darkest',32))
    run(T+'multipaint.py',f'm/{a}h.glb',f'm/{a}h',f'b/d_{a}h.png:{az}:1.6',**{**dict(TS=2048,VOTE=0,KEEP=keep,MATCH=match,DETAIL=1.1,REST=.16,INSET=9,SAME=10,EASE=c.get('ease',.8)),**c.get('henv',{})})
if 'body' in ST:
    run(T+'orig.py',f'b/got/{a}b_s{pick.get(a+"b_s",7)}.png',f'b/in/{a}b.png',f'b/d_{a}b.png',NOTO=c.get('noto',''),CLOSE=c.get('close',''));al=Image.open(f'b/d_{a}b.png').split()[-1].getbbox()
    if 'drawneck' in c: # a drawing cut open at the throat gets its neck filled in: skin colour, then the outline
        from PIL import ImageDraw
        d=Image.open(f'b/d_{a}b.png').convert('RGBA');t=Image.new('RGBA',d.size,(0,0,0,0));ImageDraw.Draw(t).polygon([tuple(v) for v in c['drawneck'][1:]],fill=(*c['drawneck'][0],255));t.alpha_composite(d);t.save(f'b/d_{a}b.png')
    if c.get('cap',1):run(T+'cap.py',glb(a+'b'),f'm/{a}b.glb')
    else:shutil.copy(glb(a+'b'),f'm/{a}b.glb')
    run(T+'multipaint.py',f'm/{a}b.glb',f'm/{a}b',f'b/d_{a}b.png:{c.get("baz",az)}:2.2',**{**dict(TS=2048,VOTE=0,MATCH=','.join(map(str,al)),SLIDE=9,FIRM=0,DETAIL=.9,REST=.4,INSET=13,SAME=12,EASE=2),**({'KEEP':c['bkeep']} if c.get('bkeep') else {}),**c.get('benv',{})})
if 'pets' in ST:
    for k in sorted(k for k in G if k.startswith(a) and k[-1] in 'dekc' and len(k)==4):
        run(T+'orig.py',f'b/got/{k}_s7.png',f'b/in/{k}.png',f'b/d_{k}.png',BLUE='pure' if k in('t17c','t35c') else 1,NOTO={'t25d':'585,440,1024,1024','t08d':'440,370,640,700'}.get(k,''));run(T+'multipaint.py',glb(k),f'm/{k}',f'b/d_{k}.png:{c.get("paz",{}).get(k,30)}:2',TS=1024,VOTE=0,MATCH='100,100,924,924',SLIDE=9,DETAIL=1,REST=.4,SAME=8,KEEP=c.get('petkeep',{}).get(k,top(k)))
if 'join' in ST:
    g=lambda k:','.join(str(round(v,5)) for v in G[k]);run(T+'join.py',f'm/{a}h',f'm/{a}b',f'm/{a}',g(a+'h'),g(a+'b'),c.get('shift','0,0,.004'),c.get('skirt',.03),NECK=c.get('neck',nk()),CHIN=c.get('chin',round(P[str(n)][0][1]+abs(P[str(n)][7][0]-P[str(n)][8][0])*.95,1)),SKIN=','.join(map(str,sk())),HAIR=','.join(map(str,c.get('hair',hr()))),LOOSE=c.get('loose',''),CAPPED=c.get('capped',''),LONG='1' if n in LONG else '',PETS=json.dumps([[f'm/{k}',G[k],*v] for k,v in c.get('pets',{}).items()]))
if 'join' in ST and c.get('dabs'):run(T+'dab.py',f'm/{a}',json.dumps(c['dabs']))
if 'join' in ST and c.get('tuck'):run(T+'tuck.py',f'm/{a}',*c['tuck'])
if 'joints' in ST:run(T+'joints.py',f'm/{a}_fit.npz',f'm/{a}_tex.png',f'm/{a}_joints.json',f'm/{a}_j.jpg')
if 'rig' in ST:
    old=json.load(open(f'../shalek/tools/portraits/people/{n}.json'));X={k:old[k] for k in(('wave','free','headshare') if n==11 else ('wave','headshare')) if k in old};X.update(rays=1);X.update(c.get('rig',{}));json.dump(X,open(f'm/{a}_extra.json','w'))
    if X.get('touch'):run(T+'touch.py',f'm/{a}')
    if 'joints' in c:J=json.load(open(f'm/{a}_joints.json'));J.update(c['joints']);json.dump(J,open(f'm/{a}_joints.json','w'))
    import fcntl;lk=open('/tmp/rig.lock','w');fcntl.flock(lk,fcntl.LOCK_EX)
    run(T+'rig.py',f'm/{a}',f'binN/{n}.bin',c.get('faces',24000 if c.get('pets') else 18000),2048)
