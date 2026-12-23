"""Finds a person's joints on their 3D model: joints.py fit.npz texture.png out.json [debug.jpg]"""
import sys,json,threading,http.server,functools,base64,io,numpy as np,trimesh
sys.argv,A=[sys.argv[0]],sys.argv[1:]
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright
z=np.load(A[0]);V,F,UV,N=z['V'],z['F'],z['UV'],z['N'];T=np.array(Image.open(A[1]).convert('RGB')).astype(np.float32);TS=T.shape[0]
m=trimesh.Trimesh(V,F,process=False);S=900
def view(az):
    c,s=np.cos(az),np.sin(az);X=V@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T;O=np.zeros((S*F.shape[0]//F.shape[0],1))
    sc=S*.86;P=np.stack([X[:,0]*sc+S/2,S/2-X[:,1]*sc],1);zb=np.full((S,S),-9.);im=np.full((S,S,3),235.,np.float32)
    from numba import njit
    return P,X[:,2],im,zb,sc
from importlib import util
import os;HERE=os.path.dirname(os.path.abspath(__file__));src=open(os.path.join(HERE,'paint.py')).read();i=src.index('@njit');j=src.index('def cam(p)');ns={'np':np};exec('from numba import njit\n'+src[i:j].replace('(cache=True)',''),ns)
def render(az):
    P,Z,im,_,sc=view(az);zb,fi,ba=ns['raster'](P,Z,F,S,S);k=fi>=0;t=F[fi[k]];b=ba[k];w=np.c_[b,1-b.sum(1)]
    uv=(UV[t]*w[...,None]).sum(1);im[k]=T[np.clip(((1-uv[:,1]%1)*TS).astype(int),0,TS-1),np.clip((uv[:,0]%1*TS).astype(int),0,TS-1)]
    n=(N[t]*w[...,None]).sum(1);im[k]*=(.75+.28*np.clip(n@np.array([-.3,.6,.7]),0,1))[:,None];return Image.fromarray(im.clip(0,255).astype(np.uint8)),sc
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Q,directory=os.environ.get('POSE',HERE)));threading.Thread(target=srv.serve_forever,daemon=True).start()
AZ=[0,.5,-.5];got=[]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader']);pg=b.new_page();pg.on('pageerror',lambda e:print('ERR',str(e)[:200]));pg.goto(f'http://127.0.0.1:{srv.server_port}/pose.html')
    for az in AZ:
        im,sc=render(az);bf=io.BytesIO();im.save(bf,'PNG');r=pg.evaluate('s=>run(s)','data:image/png;base64,'+base64.b64encode(bf.getvalue()).decode());got.append((az,im,sc,r));print(az,'found' if r else 'nothing',None if not r else round(float(np.mean([x[3] for x in r])),2))
    b.close()
# Triangulate the views; each gives a horizontal position along its own axis, and the height.
J=np.zeros((33,3));err=np.zeros(33)
for k in range(33):
    R=[];y=[];q=[]
    for az,im,sc,r in got:
        if not r:continue
        u=(r[k][0]*S-S/2)/sc;v=(S/2-r[k][1]*S)/sc;W=max(r[k][3],.05);c,s=np.cos(az),np.sin(az);R.append([c*W,s*W]);q.append(u*W);y.append((v,W))
    R.append([0,.05]);q.append(0)
    xz=np.linalg.lstsq(np.array(R),np.array(q),rcond=None)[0];J[k]=[xz[0],np.average([a for a,_ in y],weights=[w for _,w in y]),xz[1]];err[k]=np.abs(np.array(R)@xz-q).max()
names=['nose','eyeLi','eyeL','eyeLo','eyeRi','eyeR','eyeRo','earL','earR','mouthL','mouthR','shoulderL','shoulderR','elbowL','elbowR','wristL','wristR','pinkyL','pinkyR','indexL','indexR','thumbL','thumbR','hipL','hipR','kneeL','kneeR','ankleL','ankleR','heelL','heelR','toeL','toeR']
json.dump({n:[round(float(x),4) for x in J[i]] for i,n in enumerate(names)},open(A[2],'w'),indent=0)
for i in range(11,33):print(names[i],J[i].round(3),'err',err[i].round(3))
if len(A)>3:
    o=Image.new('RGB',(S*3,S))
    for n,(az,im,sc,r) in enumerate(got):
        d=ImageDraw.Draw(im);c,s=np.cos(az),np.sin(az)
        for i in range(33):
            x=(J[i][0]*c+J[i][2]*s)*sc+S/2;y=S/2-J[i][1]*sc;d.ellipse((x-5,y-5,x+5,y+5),fill=(255,0,80) if names[i].endswith('R') else (0,120,255))
        o.paste(im,(n*S,0))
    o.save(A[3])
