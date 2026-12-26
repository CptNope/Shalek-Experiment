"""neckfit.py n [out.bin] : keeps a person's drawn clothes, hair, hands and props, and gives them a clean neck.

1 the torn skin between jaw and collar is removed   2 the neck of the shared body, bent to the person's joints, goes in its place
3 brown shade the model painted on the jaw and neck is lifted to the person's own skin tone   4 written as the page's small file"""
import os,sys,io,struct,json,cv2,xatlas,numpy as np,fast_simplification as fs
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from pose import solve
from dress import weld
from u import raster,normals
from people import NECK
import touches
n3=np.linalg.norm;n_=int(sys.argv[1]);c={**dict(sex='male',neck=1.16,tan=.05,head_n=7000,body_n=9900,depth=-.012,reach=.066),**NECK[n_]};OUT=sys.argv[2] if len(sys.argv)>2 else f'out/{n_}.bin';M='/home/claude/team/m/'
lab=lambda C:cv2.cvtColor((np.asarray(C,np.float32).reshape(1,-1,3)/255),cv2.COLOR_RGB2LAB)[0]
J=json.load(open(M+f't{n_:02d}_joints.json'));J.update(c.get('fix',{}));mid=lambda a,b:(np.array(J[a])+np.array(J[b]))/2
def sub(V,F,*x):u,i=np.unique(F,return_inverse=True);return (V[u],i.reshape(-1,3),*[q[u] for q in x])
def islands(F,n):return connected_components(coo_matrix((np.ones(len(F)*2),(np.r_[F[:,0],F[:,1]],np.r_[F[:,1],F[:,2]])),shape=(n,)*2),directed=False)[1]
old=np.load(M+f't{n_:02d}_fit.npz');oV,oF,oU,oN,part=old['V'].astype(float),old['F'],old['UV'],old['N'],old['part'].astype(int);oT=np.array(Image.open(M+f't{n_:02d}_tex.png').convert('RGB'));s_=len(oT)
YAW=0.
if c.get('turned'): # a head turned to the side: work along the way it faces, and turn everything back at the end
    e=np.array(J['earL'])-J['earR'];YAW=float(np.arctan2(-e[2],e[0]));print('turned',round(np.degrees(YAW)),end=' ')
def spin(P,a):P=np.asarray(P,float);return np.stack([P[...,0]*np.cos(a)+P[...,2]*np.sin(a),P[...,1],-P[...,0]*np.sin(a)+P[...,2]*np.cos(a)],-1)
if YAW:oV,oN=spin(oV,-YAW),spin(oN,-YAW);J={k:(spin(v,-YAW).tolist() if len(np.shape(v)) and len(v)==3 else v) for k,v in J.items()}
tint=lambda F:(lambda u:oT[np.clip(((1-u[:,1])*s_).astype(int),0,s_-1),np.clip((u[:,0]*s_).astype(int),0,s_-1)].astype(float))(oU[F].mean(1)%1)
eye=mid('eyeL','eyeR');mth=mid('mouthL','mouthR');ear=mid('earL','earR');d_=eye[1]-mth[1];chin=mth[1]-.86*d_
C_=tint(oF);L_=lab(C_);m=oV[oF].mean(1)
z=(part==0)&(m[:,1]<eye[1]-.25*d_)&(m[:,1]>mth[1]+.2*d_)&(m[:,2]>mth[2]-.030)&(L_[:,1]>3)&(L_[:,2]>5);lz=L_[z][:,0];SK=np.array(c.get('skin',np.median(C_[z][(lz>np.percentile(lz,50))&(lz<np.percentile(lz,92))],0)),float);SKL=lab([SK])[0]
isskin=(np.abs(L_[:,1]-SKL[1])<c.get('hue',11))&(np.abs(L_[:,2]-SKL[2])<13)&(L_[:,0]>SKL[0]-c.get('dark',34))&(L_[:,1]>3)&(L_[:,0]>c.get('floor',22))
R0=solve(J,sex=c['sex']);R=solve(J,dict(neck=R0['s0']*c['neck']),c['sex']);N=list(R['N'])
nb=(np.array(J['shoulderL'])+J['shoulderR'])/2;nk=R['A'][N.index('neck_01')];a0=(nk@np.r_[R['B']['neck_01'][0],1])[:3];b0=(nk@np.r_[R['B']['head'][0],1])[:3]
axis=lambda y:a0+(b0-a0)*((y-a0[1])/(b0[1]-a0[1]))[:,None]
# ---- the head: hair and face stay, what is left of its own neck folds inside the new one
hsel=part==0;hF=oF[hsel];sk=isskin[hsel];hV=oV.copy();vs=np.zeros(len(oV),bool);vs[np.unique(hF[sk])]=1;vb=np.zeros(len(oV),bool);vb[np.unique(hF[~sk])]=1
u=np.clip((mth[2]-oV[:,2])/(mth[2]-ear[2]-.004),0,1);line=chin+(mth[1]+.10*d_-chin)*u**1.3;edge=line-c.get('jaw',.004)
ax=axis(oV[:,1]);low=vs&~(vb&(oV[:,1]>chin+.002))&(oV[:,1]<edge)&(n3((oV-ax)[:,[0,2]],axis=1)<.062);t=np.clip((edge-oV[:,1])/.022,0,1)[:,None]
hV[low]=np.where([[1,0,1]],ax[low]+(oV[low]-ax[low])*(1-.32*t[low]),oV[low]);drop=low[hF].all(1)&((edge-oV[:,1])[hF].min(1)>c.get('neckcut',.005));hF=hF[~drop]
g_=weld(oV,hF)[1];z=islands(g_,g_.max()+1)[g_[:,0]];hF=hF[np.bincount(z)[z]>150]
# ---- the clothes and everything held: only the torn skin round the neck goes
m=oV[oF].mean(1);rad=n3((m-axis(m[:,1]))[:,[0,2]],axis=1);base=min(a0[1],chin-.010);top=base+c['depth'];bad=(part!=0)&isskin&(m[:,1]>top)&(rad<c['reach']);bF=oF[(part!=0)&~bad]
g_=weld(oV,bF)[1];z=islands(g_,g_.max()+1)[g_[:,0]];cnt=np.bincount(z)[z];mb=oV[bF].mean(1);bF=bF[~((cnt<c.get('crumb',500))&(mb[:,1]>top-.02)&(n3((mb-axis(mb[:,1]))[:,[0,2]],axis=1)<.09))]
# ---- the new neck reaches down inside the collar and up inside the jaw
P,F=R['P'].copy(),R['F'];w=R['w'];
LN=lambda z:(lambda u:chin+(mth[1]+.10*d_-chin)*u**1.3)(np.clip((mth[2]-z)/(mth[2]-ear[2]-.004),0,1))
q=P-axis(P[:,1]);r_=n3(q[:,[0,2]],axis=1);an_=np.arctan2(q[:,0],q[:,2]);K=lambda a:np.c_[np.cos(a),np.sin(a)];ym=base+.45*(chin-base)
# its size all the way round : the person's own neck where the first model shows it, the shared body's elsewhere
ring=(np.abs(P[:,1]-ym)<.014)&(w[:,[N.index('neck_01'),N.index('head')]].sum(1)>.5)&(r_<.07)
if ring.sum()<20:
    e=np.abs(P[:,1]-ym)+9*(w[:,[N.index('neck_01'),N.index('head')]].sum(1)<.25)+9*(r_>.075);ring=e<=np.sort(e)[40]
A_n=np.linspace(-np.pi,np.pi,48,endpoint=False);dd,i=cKDTree(K(an_[ring])).query(K(A_n),k=5);core_=np.sort(r_[ring][i],1)[:,1]
sv=np.unique(oF[isskin]);sv=sv[~vb[sv]|(part[0]>9)];p=oV[sv];qo=p-axis(p[:,1]);ro=n3(qo[:,[0,2]],axis=1);ln=LN(p[:,2]);z=(p[:,1]>base-.004)&(p[:,1]<ln-.003)&(ro<.066)&(ro>.6*core_.min());ao=np.arctan2(qo[z][:,0],qo[z][:,2]);own_=np.full(48,np.nan)
for k_,a in enumerate(A_n):
    e=np.abs((ao-a+np.pi)%(2*np.pi)-np.pi)<.13
    if e.sum()>5:own_[k_]=np.percentile(ro[z][e],c.get('own',70))
RN=np.where(np.isnan(own_),core_,np.clip(own_,core_*.86,core_*1.22));RN[np.abs(A_n)<.9]=np.minimum(RN,core_*1.06)[np.abs(A_n)<.9]
for _ in range(3):RN=.25*np.roll(RN,1)+.5*RN+.25*np.roll(RN,-1)
rn=np.interp(an_,np.r_[A_n,np.pi],np.r_[RN,RN[0]])*c.get('tube',1.0)
gl=np.clip((P[:,1]-LN(P[:,2])-.002)/.012,0,1);nr=np.where((P[:,1]<ym)&(r_>rn),rn,np.where(P[:,1]>ym,rn*(1-.16*gl),rn));nr=np.where((P[:,1]>LN(P[:,2]))&(r_<nr),r_*(1-.05*gl),nr);bk=np.clip((np.abs(an_)-.9)/.8,0,1);dn=np.clip((base+c.get('lip',.002)+.006*bk-P[:,1])/.03,0,1);nr=nr*(1+c.get('throat',.14)*dn*(1-bk)-.5*dn*bk);cx=axis(np.maximum(P[:,1],base));in_=r_<.13;P[in_,0]=(cx[:,0]+q[:,0]*nr/(r_+1e-9))[in_];P[in_,2]=(cx[:,2]+.006*dn*bk+q[:,2]*nr/(r_+1e-9))[in_]
keep=(w[:,[N.index(x) for x in('neck_01','head','spine_03','clavicle_l','clavicle_r')]].sum(1)>.5)&(P[:,1]>base-c.get('down',.035))&(P[:,1]<chin+c.get('up',1.35)*d_)&(r_<c.get('wide',.10));keep&=~((P[:,1]>chin+(.31 if c.get('beard') else .5)*d_)&(P[:,2]>mth[2]-.48*d_));nF=F[keep[F].all(1)]
if c.get('sink'): # below the hollow of the throat it slips under the clothes
    q=np.clip((a0[1]+.012-P[:,1])/.03,0,1)[:,None];P=P-normals(P,F)*q*c['sink']
b_=ao*0+np.abs(ao)>2.0 # never further back than the nape was
if b_.sum()>12:zb=np.percentile(p[z][b_][:,2],c.get('nape',30))+c.get('nudge',.003);b2=P[:,1]<LN(P[:,2])+.02;P[b2,2]=np.where(P[b2,2]<zb,zb+(P[b2,2]-zb)*.12,P[b2,2]);print('nape',round(zb,3),end=' ')
m=oV[oF].mean(1);X=dict(oV=oV,oF=oF,hF=hF,bF=bF,hV=hV,C_=C_,L_=L_,m=m,base=base,axis=axis,chin=chin,SK=SK,SKL=SKL,LAB=lab,TINT=tint,c=c)
def shadow(col,Nn):
    L=np.array([-.45,.65,.62]);L/=n3(L);l=Nn@L;return col*(1-.10*(1/(1+np.exp((l-.02)*14)))-.06*(1/(1+np.exp((l+.45)*14))))[:,None]
X['shadow']=shadow;ADD=touches.shape(n_,X);hF,bF=X['hF'],X['bF']
if n_==37:
    z=(L_[:,0]<45)&(part!=0)&(m[:,2]>.06)&(np.abs(m[:,0]-axis(m[:,1])[:,0])<.06)&(m[:,1]>.14)&(m[:,1]<base-.01);X['pend']=np.median(m[z],0) if z.sum()>5 else None;print('pendant',X['pend'],int(z.sum()))
# ---- weights : from the live figure; the neck bends between chest and head
d=open(os.environ.get('BEFORE','/home/claude/shalek/src/people')+f'/{n_}.bin','rb').read();k=struct.unpack('<I',d[:4])[0];H=json.loads(d[4:4+k]);BN=[x[0] for x in H['bones']];PT=dict(H['parts']);g=lambda n,t,k0=4+k:np.frombuffer(d[k0+PT[n][0]:],t,PT[n][1])
if H.get('neck'):raise SystemExit('this file already has the new neck: start from the earlier one')
lV=g('p','<u2').reshape(-1,3)/65535*H['span']+H['lo'];lV=spin(lV,-YAW);lw=np.zeros((len(lV),len(BN)));np.add.at(lw,(np.arange(len(lV))[:,None],g('b','u1').reshape(-1,4)),g('w','u1').reshape(-1,4)/255);lt=cKDTree(lV)
def tie(V):dd,i=lt.query(V,k=4);q=1/(dd+.0008);return (lw[i]*q[...,None]).sum(1)/q.sum(1,keepdims=True)
nw=np.zeros((len(P),len(BN)));up=np.clip((P[:,1]-(chin-.030))/.05,0,1);up=up*up*(3-2*up);nw[:,BN.index('chest')]=1-up;nw[:,BN.index('head')]=up
u_=np.unique(hF);hw=np.zeros((len(oV),len(BN)));hw[u_]=tie(oV[u_]);z=vs&~vb;hw[z]=0;hw[z,BN.index('head')]=1
u_=np.unique(bF);bw=np.zeros((len(oV),len(BN)));bw[u_]=tie(oV[u_])
PC=[('head',*sub(hV,hF,hw),c['head_n']),('body',*sub(oV,bF,bw),c['body_n']),('neck',*sub(P,nF,nw),1100)]+[(a[0],a[1],a[2],tie(a[1]) if len(a)<6 else (lambda q:q[a[5].argmin()]*(1-a[5][:,None])+q[a[5].argmax()]*a[5][:,None])(tie(a[1])),10**6) for a in ADD];CF={a[0]:a[4] for a in ADD};KEEP=set(CF);SRC={'head':hF,'body':bF}
Q_=[]
CNT={}
for n,V,F_,W,k_ in PC:
    v,f=weld(V,F_);cV=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel()
    v2,f2=fs.simplify(v.astype(np.float32),f.astype(np.int32),target_count=k_,agg=3) if len(f)>k_ else (v,f);v2=v2.astype(float);dd,i=cKDTree(V).query(v2,k=3);q=1/(dd+1e-5);Q_.append((n,v2,f2.astype(int),(W[i]*q[...,None]).sum(1)/q.sum(1,keepdims=True),normals(v2,f2.astype(int))))
o=np.cumsum([0]+[len(q[1]) for q in Q_]);V=np.concatenate([q[1] for q in Q_]);W=np.concatenate([q[3] for q in Q_]);Nn=np.concatenate([q[4] for q in Q_])
at=xatlas.Atlas()
for q in Q_:at.add_mesh((q[1]*{'head':1.75,'neck':.8}.get(q[0],1.)).astype(np.float32),q[2].astype(np.uint32),q[4].astype(np.float32))
TS=2048;po=xatlas.PackOptions();po.resolution=TS;po.padding=4;po.bilinear=True;co=xatlas.ChartOptions();co.max_iterations=2;at.generate(co,po);mx=max(at.width,at.height);vi=[];uv=[];ff=[];oo=[];b_=0
for i in range(len(Q_)):m_,f,u=at[i];vi.append(m_+o[i]);uv.append(u*[at.width,at.height]/mx);ff.append(f.astype(int)+b_);oo.append(np.full(len(f),i));b_+=len(m_)
vi,uv,ff,oo=map(np.concatenate,(vi,uv,ff,oo));T=np.zeros((TS,TS,3),np.float32);_,fi,ba=raster(np.stack([uv[:,0]*TS,uv[:,1]*TS],1),np.zeros(len(uv)),ff,TS,TS);mk=fi>=0;t=ff[fi[mk]];w3=np.c_[ba[mk],1-ba[mk].sum(1)][...,None];PP=(V[vi[t]]*w3).sum(1);NN=(Nn[vi[t]]*w3).sum(1);NN/=n3(NN,axis=1,keepdims=True)+1e-9;C=np.zeros((len(PP),3));ow=oo[fi[mk]]
def dense(F_,V_):
    n=len(oT);u=oU%1;F_=F_[np.ptp(u[F_],axis=1).max(1)<.5];_,f,b=raster(np.stack([u[:,0]*n,(1-u[:,1])*n],1),np.zeros(len(u)),F_,n,n);k=f>=0;t=F_[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];return (V_[t]*w).sum(1),(oN[t]*w).sum(1),oT[k].astype(float)
def tone(Nn):
    L=np.array([-.45,.65,.62]);L/=n3(L);l=Nn@L;f=1-.085*(1/(1+np.exp((l-.02)*14)))-.05*(1/(1+np.exp((l+.45)*14)));return SK*np.stack([1-(1-f)*.5,1-(1-f)*1.15,1-(1-f)*1.25],1)
for i,q in enumerate(Q_):
    k=ow==i;p,nn_=PP[k],NN[k];s=tone(nn_)
    if q[0] in CF:C[k]=CF[q[0]](p,nn_);continue
    if q[0]=='neck': # a soft shadow under the jaw
        sh=np.clip((p[:,1]-(chin-.030))/.030,0,1)*np.clip((nn_[:,2]-.45)/.4,0,1);C[k]=s*(1-sh[:,None]*np.array([.07,.12,.13])*c.get('shade',1));continue
    a,nn,cc=dense(SRC[q[0]],hV if q[0]=='head' else oV);tr=cKDTree(np.c_[a,nn*.012]);d2,j=tr.query(np.c_[p,nn_*.012],k=4,workers=-1);w=1/(d2+1e-4);x=(cc[j]*w[...,None]).sum(1)/w.sum(1,keepdims=True);l=lab(x);sl=(np.abs(l[:,1]-SKL[1])<11)&(l[:,2]>4)&(l[:,2]<SKL[2]+14)
    if q[0]=='head':
        s3=np.clip((LN(p[:,2])+.016+.018*np.clip(.6-nn_[:,2],0,1)-p[:,1])/(.014+.012*np.clip(.6-nn_[:,2],0,1)),0,1)*sl*np.clip((l[:,0]-SKL[0]+46)/8,0,1)*np.clip((l[:,0]-c.get('floor',22)-3)/6,0,1)*(1-.6*np.clip(nn_[:,2]-.3,0,1));x=x*(1-s3[:,None])+s3[:,None]*s
        z=(p[:,1]<chin-.006)&sl&(l[:,0]>SKL[0]-30)&(l[:,0]>c.get('floor',22)+3);x[z]=s[z]
        s2=np.clip((.80-nn_[:,2])/.25,0,1)*np.clip((chin+c['tan']-p[:,1])/.02,0,1)*np.clip((l[:,0]-max(c.get('floor',22)+4,SKL[0]-42))/12,0,1)*np.clip((l[:,2]-6)/5,0,1)*np.clip((SKL[0]-4-l[:,0])/8,0,1)*(np.abs(l[:,1]-SKL[1])<13);x=x*(1-.85*s2[:,None])+.85*s2[:,None]*s
    else:
        r_=n3((p-axis(p[:,1]))[:,[0,2]],axis=1);s2=np.clip((p[:,1]-(top-.03))/.02,0,1)*np.clip((.10-r_)/.02,0,1)*sl*np.clip((l[:,0]-SKL[0]+36)/8,0,1);x=x*(1-s2[:,None])+s2[:,None]*s
    if c.get('keep_colour'): # hair or a jacket close to the skin's own colour: nothing is recoloured
        x=(cc[j]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
    x=touches.paint(n_,X,q[0],p,nn_,x,l);C[k]=x
V,Nn=spin(V,YAW),spin(Nn,YAW)
T[mk]=C;gg=(~mk).astype(np.uint8);_,lb=cv2.distanceTransformWithLabels(gg,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);lut=np.zeros((lb.max()+1,3),np.float32);lut[lb[mk]]=C;T=lut[lb].clip(0,255).astype(np.uint8)
# the inside of the collar is drawn too, so an open one never shows the background through it
mf=spin(V[vi[ff]].mean(1),-YAW);z=(oo==1)&(mf[:,1]>base-.085)&(mf[:,1]<base+.045)&(n3((mf-axis(np.maximum(mf[:,1],base)))[:,[0,2]],axis=1)<c.get('lining',.10));if_=ff[z][:,::-1];u_,i_=np.unique(if_,return_inverse=True);nv=len(vi);VN=np.concatenate([Nn[vi],-Nn[vi][u_]]);vi=np.concatenate([vi,vi[u_]]);uv=np.concatenate([uv,uv[u_]]);ff=np.concatenate([ff,i_.reshape(-1,3)+nv])
lo=np.minimum(V.min(0),H['lo'])-.001;span=float((np.maximum(V.max(0),np.array(H['lo'])+0)-lo).max())
if 'ep' in H['parts']:ep=g('ep','<u2').reshape(-1,3)/65535*H['span']+H['lo'];lo=np.minimum(lo,ep.min(0)-.001);span=max(span,float((ep-lo).max()))
span+=.002;bio=io.BytesIO();Image.fromarray(T).save(bio,'WEBP',quality=c.get('q',88),method=6);tp=np.argsort(-W,1)[:,:4];tw=np.take_along_axis(W,tp,1);tw/=tw.sum(1,keepdims=True)
A_=[('p',np.round((V[vi]-lo)/span*65535).astype('<u2')),('n',np.round(VN*127).astype('i1')),('u',np.round(np.stack([uv[:,0],1-uv[:,1]],1)*65535).astype('<u2')),('b',tp[vi].astype('u1')),('w',np.round(tw[vi]*255).astype('u1')),('i',ff.astype('<u2'))]
if 'ep' in H['parts']:A_+=[('ep',np.round((ep-lo)/span*65535).clip(0,65535).astype('<u2')),('ec',g('ec','u1')),('ei',g('ei','<u2'))]
A_.append(('t',np.frombuffer(bio.getvalue(),'u1')));H.update(lo=lo.round(5).tolist(),span=round(span,5),neck=1,parts={});blob=b''
for n,a in A_:
    while len(blob)%4:blob+=b'\0'
    H['parts'][n]=[len(blob),a.size];blob+=a.tobytes()
h=json.dumps(H,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT,'wb').write(struct.pack('<I',len(h))+h+blob);print(n_,'skin',SK.astype(int),'chin',round(chin,3),'collar',round(a0[1],3),'cut',int(bad.sum()),'triangles',len(ff),'file',len(h)+len(blob),flush=True)
