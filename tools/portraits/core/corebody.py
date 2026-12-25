"""corebody.py n [out.bin] : one person from a shared rigged body, separate clothes, and their own head and shoes.

1 the plain body is stretched and bent to the person's joints   2 clothes are fitted in a plain A-pose, tied to its bones and carried over
3 covered skin is removed   4 every piece is shrunk and painted on its own, so colours cannot cross   5 written as the page's small file"""
import sys,io,struct,json,cv2,xatlas,numpy as np,fast_simplification as fs
from PIL import Image
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from pose import solve
from dress import apose,pairs,weld,smooth,tie,outward,centre
from glb import load
from u import raster,normals
from people import P as WHO
n3=np.linalg.norm;c=WHO[int(sys.argv[1])];n_=c['n'];OUT=sys.argv[2] if len(sys.argv)>2 else f'out/{n_}.bin'
lab=lambda C:cv2.cvtColor((np.asarray(C,np.float32).reshape(1,-1,3)/255),cv2.COLOR_RGB2LAB)[0]
J=json.load(open(c['joints']));J.update(c.get('fix',{}));mid=lambda a,b:(np.array(J[a])+np.array(J[b]))/2
def sub(V,F,*x):u,i=np.unique(F,return_inverse=True);return (V[u],i.reshape(-1,3),*[q[u] for q in x])
# ---- the person's first model: head, shoes, and how thick the limbs are
old=np.load(c['fit']);oV,oF,oU,oN,part=old['V'].astype(float),old['F'],old['UV'],old['N'],old['part'];oT=np.array(Image.open(c['tex']).convert('RGB'));s_=len(oT)
tint=lambda F:(lambda u:oT[np.clip(((1-u[:,1])*s_).astype(int),0,s_-1),np.clip((u[:,0]*s_).astype(int),0,s_-1)].astype(float))(oU[F].mean(1)%1)
C_=tint(oF);L_=lab(C_);SKL=lab([c['skin']])[0];isskin=(np.abs(L_[:,1]-SKL[1])<11)&(np.abs(L_[:,2]-SKL[2])<13)&(L_[:,0]>SKL[0]-34)&(L_[:,1]>3)
R0=solve(J,sex=c['sex']);bone=np.array(R0['N'])[R0['w'].argmax(1)];TH={k:R0['s0']*float(v) for k,v in {**dict(arm=1.14,fore=1.14,leg=1.1,neck=1.14),**c.get('limbs',{})}.items()}
eye=mid('eyeL','eyeR');mth=mid('mouthL','mouthR');ear=mid('earL','earR');d_=eye[1]-mth[1];chin=mth[1]-.86*d_
nb=(np.array(J['shoulderL'])+J['shoulderR'])/2;ax0=np.array([nb[0],nb[1],nb[2]]);hs_=isskin&(part==0);hn=oV[np.unique(oF[hs_])]
sl=hn[(hn[:,1]>chin-.018)&(hn[:,1]<chin-.004)];rn=None
R0n=R0['P'][bone=='neck_01'];
nk=R0['A'][R0['N'].index('neck_01')];na=(nk@np.r_[R0['B']['neck_01'][0],1])[:3];nb_=(nk@np.r_[R0['B']['head'][0],1])[:3]
if len(sl)>30:
    ctr=(np.percentile(sl[:,[0,2]],3,axis=0)+np.percentile(sl[:,[0,2]],97,axis=0))/2;ro=np.median(n3(sl[:,[0,2]]-ctr,axis=1));q=R0n[np.abs(R0n[:,1]-chin+.011)<.012]
    if len(q)>8:qc=(q[:,[0,2]].max(0)+q[:,[0,2]].min(0))/2;rn=ro/np.median(n3(q[:,[0,2]]-qc,axis=1));pass
    J['skull']=[float(ctr[0]),float(nb_[1]),float(ctr[1]-.004)]
TH.update(c.get('thick',{}));print(n_,'scale',{k:round(v/R0['s0'],2) for k,v in TH.items()},'chin',round(chin,3))
Q,_=apose(J,arm=c['arm']);A=solve(Q,TH,c['sex'],palm={'L':[-1,0,0],'R':[1,0,0]});R=solve(J,TH,c['sex'],c['palm'],c['curl']);N=list(R['N']);y0=mid('hipL','hipR')[1]
CARRY=np.einsum('bij,bjk->bik',R['A'],np.linalg.inv(A['A']))
def move(G,W):q=np.einsum('vb,bij->vij',W,CARRY);return np.einsum('vij,vj->vi',q[:,:3,:3],G)+q[:,:3,3]
# ---- clothes, fitted on the A-pose
def fit(f,ys,sx,allow,ease,band,times=30):
    V,F,_,_=load(f);V,F=weld(V,F);top,hem=ys[0]-y0,ys[1]-y0;h=(top-hem)/np.ptp(V[:,1]);G=V*h*[sx,1,1.05];G[:,1]+=(top+hem)/2;G=centre(G,A,*band,.05,ease);return G,F,allow,ease,times
ARM=['upperarm_l','clavicle_l','upperarm_r','clavicle_r'];SP=['spine_01','spine_02','spine_03','pelvis']
sG,sF,sa,se,st=fit(c['top'],c['shirt_y'],c.get('shirt_x',1.04),SP+(['clavicle_l','clavicle_r'] if c.get('tank') else ARM)+['neck_01','thigh_l','thigh_r'],.006,(nb[1]-y0-.15,nb[1]-y0-.04))
pG,pF,pa,pe,pt=fit(c['low'],c['shorts_y'],c.get('shorts_x',1.0),['pelvis','spine_01','thigh_l','thigh_r']+(['calf_l','calf_r'] if c.get('long') else []),.005,(-.03,.02))
if c.get('long'): # trouser legs start round the plain body's legs
    for S_,g_ in(('L',1),('R',-1)):
        z=(pG[:,0]-pG[:,0].mean())*g_>0;y_=pG[:,1];k_y=lambda y:np.interp(y,[Q['ankle'+S_][1],Q['knee'+S_][1],Q['hip'+S_][1]],[Q['ankle'+S_][0],Q['knee'+S_][0],Q['hip'+S_][0]]);k_z=lambda y:np.interp(y,[Q['ankle'+S_][1],Q['knee'+S_][1],Q['hip'+S_][1]],[Q['ankle'+S_][2]+.004,Q['knee'+S_][2],Q['hip'+S_][2]])
        crotch=Q['hip'+S_][1]-.075;sm=np.clip((crotch-y_)/.05,0,1);bins=np.linspace(y_[z].min(),crotch,24);cx_=[];cz_=[]
        for a_,b_ in zip(bins,bins[1:]):q=pG[z&(y_>=a_)&(y_<b_+.004)];cx_.append((q[:,0].max()+q[:,0].min())/2);cz_.append((q[:,2].max()+q[:,2].min())/2)
        bm=(bins[1:]+bins[:-1])/2;pG[z,0]+=((k_y(y_)-np.interp(y_,bm,cx_))*sm)[z];pG[z,2]+=((k_z(y_)-np.interp(y_,bm,cz_))*sm)[z];rw=np.clip((Q['hip'+S_][1]-.005-y_[z])/.15,0,1);wide_=1+(c.get('baggy',1.24)-1)*rw*rw*(3-2*rw);pG[z,0]=k_y(y_)[z]+(pG[z,0]-k_y(y_)[z])*wide_;pG[z,2]=k_z(y_)[z]+(pG[z,2]-k_z(y_)[z])*wide_
pW=tie(pG,pF,A,pa,times=pt);pG=outward(pG,pF,A,pe,allow=pa)
STR=np.zeros(len(pG))
if c.get('stripe'):
    for g_ in(1,-1):
        z=(pG[:,0]-pG[:,0].mean())*g_>0;nz=normals(pG,pF);STR[z]=(nz[z][:,0]*g_>.6)*1.;z_=z&(STR>0);STR[z]*=np.exp(-((pG[z,2]-np.median(pG[z_,2]))/.004)**6)
hem=np.percentile(sG[:,1],1);cx=pG[:,[0,2]].mean(0);t=np.clip((pG[:,1]-hem+.004)/.024,0,1);t=t*t*(3-2*t);pG[:,[0,2]]=cx+(pG[:,[0,2]]-cx)*(1-.16*t[:,None]) # the waistband sits under the shirt
sW=tie(sG,sF,A,sa,times=st);sG=outward(sG,sF,A,se,allow=sa)
def clear(G,F,B,gap): # cloth hangs outside other cloth
    cen=np.array([G[:,0].mean(),0,np.median(B[:,2])]);b=B-cen;ang=lambda P:np.arctan2(P[:,0],P[:,2]);out=G.copy()
    for _ in range(3):
        g=out-cen;t=cKDTree(np.c_[np.cos(ang(b))*.12,np.sin(ang(b))*.12,b[:,1]]);d,i=t.query(np.c_[np.cos(ang(g))*.12,np.sin(ang(g))*.12,g[:,1]],k=10);rb=n3(b[i][:,:,[0,2]],axis=2).max(1);rg=n3(g[:,[0,2]],axis=1);p=np.clip(rb+gap-rg,0,.02)*np.clip((.03-d[:,0])/.02,0,1);q=cKDTree(out);dd,ii=q.query(out,k=80);w=np.exp(-(dd/.02)**2);p=(p[ii]*w).sum(1)/w.sum(1)*1.25;out[:,[0,2]]+=g[:,[0,2]]/rg[:,None]*p[:,None]
    D=smooth(out-G,pairs(F),len(G),15);return G+D*1.05
sG=clear(sG,sF,pG,.0035)
sF_=sF;pF=pF[pG[pF][:,:,1].max(1)<hem+.03]
# ---- skin under cloth goes: cloth lies along its normal, and so it does for all its neighbours
nA=normals(A['P'],A['F']);cl=np.concatenate([sG,pG]);t=cKDTree(cl);cov=np.zeros(len(A['P']),bool)
near=t.query_ball_point(A['P'],.05,workers=-1)
for i,q in enumerate(near):
    if q:
        v=cl[q]-A['P'][i];h=v@nA[i];cov[i]=((h>-.012)&(n3(v-h[:,None]*nA[i],axis=1)<.0065)).any()
bA=np.array(N)[A['w'].argmax(1)];nkA=A['P'][bA=='neck_01'].mean(0);tA=np.zeros(len(A['P']))
for S_,l_ in(('L','l'),('R','r')):
    p0=np.array(Q['shoulder'+S_]);e_=np.array(Q['elbow'+S_])-p0;z=bA=='upperarm_'+l_;tA[z]=((A['P'][z]-p0)@e_)/(e_@e_)
cov&=~((n3((A['P']-nkA)[:,[0,2]],axis=1)<.052)&(A['P'][:,1]>nkA[1]-.045))&~(tA>.22) # skin stays inside the collar and the sleeves, where a turn or a wave shows it
E_=pairs(A['F']);hid=cov.copy()
for _ in range(c.get('shy',2)):bad=~hid;hid[E_[bad[E_[:,0]],1]]=0;hid[E_[bad[E_[:,1]],0]]=0
KL=c.get('keep_low')
def onto(G,F_,k=1.,gap=.004): # the lower shirt takes the shape of the drawn waist it hangs over
    if not KL:return G
    y0_=c['shirt_y'][1]+.004;hi=y0_+.14;t=np.clip((hi-G[:,1])/.10,0,1);t=t*t*(3-2*t);u_=np.unique(oF[(part==1)&~isskin]);o_=oV[u_];o_=o_[(o_[:,1]>y0_-.12)&(o_[:,1]<hi+.02)]
    def mids(P):
        b=np.linspace(max(y0_-.10,P[:,1].min()),hi,12);x=[[*(np.percentile(q,3,axis=0)+np.percentile(q,97,axis=0))/2] for a,e in zip(b,b[1:]) if len(q:=P[(P[:,1]>=a-.006)&(P[:,1]<e+.006)][:,[0,2]])>8 or not (q:=P[:,[0,2]])[:0].any()];x=np.array(x);f_=np.convolve;x=np.stack([f_(np.pad(v,1,'edge'),[.25,.5,.25],'valid') for v in x.T],1);m=(b[1:]+b[:-1])/2;return lambda y:np.stack([np.interp(y,m,x[:,0]),np.interp(y,m,x[:,1])],1)
    z=t>0;co_,cg=mids(o_),mids(G[G[:,1]<hi]);p=o_[:,[0,2]]-co_(o_[:,1]);rad=n3(p,axis=1);an_=np.arctan2(p[:,0],p[:,1]);ok=rad>np.median(rad)*.55;K=lambda a,y:np.c_[np.cos(a)*.10,np.sin(a)*.10,y];tr=cKDTree(K(an_,o_[:,1])[ok])
    q=G[z][:,[0,2]]-cg(G[z][:,1]);a=np.arctan2(q[:,0],q[:,1]);d,i=tr.query(K(a,G[z][:,1]),k=14);w=1/(d+.006)**2;R_=(rad[ok][i]*w).sum(1)/w.sum(1);R_=np.maximum(R_,np.percentile(rad[ok][i],70,axis=1))*k+gap
    T_=G.copy();T_[z]=np.c_[np.sin(a)*R_,G[z][:,1],np.cos(a)*R_];T_[z]+=np.c_[co_(G[z][:,1])[:,0],0*a,co_(G[z][:,1])[:,1]];D=smooth((T_-G)*t[:,None],pairs(F_),len(G),8);D[:,1]=0;return G+D
keep=~hid[A['F']].all(1);print('skin kept',int(keep.sum()),'of',len(keep))
S=onto(move(sG,sW),sF);Pn=onto(move(pG,pW),pF,.94,0)
if c.get('hip',0 if KL else .017) and not c.get('pocket'):
    for k in('wristL','indexL','pinkyL'):J[k]=(np.array(J[k])+c.get('hip',0 if KL else .017)*np.array([.88,.0,-.47])).tolist()
    R=solve(J,TH,c['sex'],c['palm'],c['curl'])
if not c.get('pocket'): # a hand on the hip rests on the cloth, not in it
    for r_ in range(6):
        hn=R['w'][:,[j for j,x in enumerate(N) if x.endswith('_l') and x.split('_')[0] in('hand','index','middle','ring','pinky')]].sum(1)>.6;H_=R['P'][hn];B_=np.concatenate([S,Pn]);NB=np.concatenate([normals(S,sF_),normals(Pn,pF)]);mid_=B_.mean(0)*[1,0,1];ok=((B_-mid_)*NB*[1,0,1]).sum(1)>0;t=cKDTree(B_[ok]);d,i=t.query(H_,k=8);m_=NB[ok][i].mean(1);m_/=n3(m_,axis=1,keepdims=True)+1e-9;h=((H_-B_[ok][i].mean(1))*m_).sum(1);z=(d[:,0]<.05);p=np.percentile(np.where(z,.0015-h,0),86)
        if p<=.0008:break
        g=(m_[z]*np.clip(.0015-h[z],0,.04)[:,None]).sum(0)*[1,0,1];g/=n3(g)+1e-9;print('hand out',round(float(p),4),g.round(2))
        for k in('wristL','indexL','pinkyL'):J[k]=(np.array(J[k])+g*min(p,.012)).tolist()
        R=solve(J,TH,c['sex'],c['palm'],c['curl']);CARRY=np.einsum('bij,bjk->bik',R['A'],np.linalg.inv(A['A']));S=onto(move(sG,sW),sF);Pn=onto(move(pG,pW),pF,.94,0)
# the legs of the shorts meet at the top instead of leaving a thread of light
hp,kn=mid('hipL','hipR'),mid('kneeL','kneeR');lt=np.array(J['hipL'])-np.array(J['hipR']);lt/=n3(lt);x0=hp+(kn-hp)*((Pn[:,1]-hp[1])/(kn[1]-hp[1]))[:,None];dx=(Pn-x0)@lt;np_=normals(Pn,pF);inn=(np.abs(dx)<.022)&((np_@lt)*np.sign(dx)<-.35);lowy=c['shorts_y'][1] if not c.get('long') else hp[1]-.15;rmp=np.clip((Pn[:,1]-lowy-.012)/.03,0,1);nd=np.maximum(np.abs(dx)-c.get('inseam',.009)*rmp,-.0006);Pn=np.where(inn[:,None],Pn+lt*((nd-np.abs(dx))*np.sign(dx))[:,None],Pn)
# ---- head: face, beard and hair stay; below the jaw line its neck folds inside the core neck
nk=R['A'][N.index('neck_01')];a0=(nk@np.r_[R['B']['neck_01'][0],1])[:3];b0=(nk@np.r_[R['B']['head'][0],1])[:3]
hsel=part==0;hF=oF[hsel];sk=isskin[hsel];hV=oV.copy();vs=np.zeros(len(oV),bool);vs[np.unique(hF[sk])]=1;vb=np.zeros(len(oV),bool);vb[np.unique(hF[~sk])]=1
u=np.clip((mth[2]-oV[:,2])/(mth[2]-ear[2]-.004),0,1);line=chin+(mth[1]+.10*d_-chin)*u**1.3;edge=line-c.get('jaw',.004)
ax=a0+(b0-a0)*((oV[:,1]-a0[1])/(b0[1]-a0[1]))[:,None];low=vs&~(vb&(oV[:,1]>chin+.002))&(oV[:,1]<edge)&(n3((oV-ax)[:,[0,2]],axis=1)<.062);t=np.clip((edge-oV[:,1])/.022,0,1)[:,None]
hV[low]=np.where([[1,0,1]],ax[low]+(oV[low]-ax[low])*(1-.32*t[low]),oV[low]);drop=low[hF].all(1)&((edge-oV[:,1])[hF].min(1)>c.get('neckcut',.009 if c.get('beard') else .030));ct=oV[hF].mean(1);drop|=bool(c.get('beard') or c.get('chincut'))&sk&(ct[:,1]<chin+.003-c.get('chincut',0))&(ct[:,2]<mth[2]-.35*d_);hF=hF[~drop]
g_=weld(oV,hF)[1];_,cc=connected_components(coo_matrix((np.ones(len(g_)*2),(np.r_[g_[:,0],g_[:,1]],np.r_[g_[:,1],g_[:,2]])),shape=(g_.max()+1,)*2),directed=False);z=cc[g_[:,0]];big=np.bincount(z)[z]>150;hF=hF[big]
W1=lambda name,k:np.eye(len(N))[np.full(k,N.index(name))]
hW=W1('head',len(oV));q=np.clip((chin-.004-oV[:,1])/.07,0,1)[:,None]*(~vs[:,None]);hW=hW*(1-q)+W1('spine_03',len(oV))*q
# hair lies on the shoulders, never in them
hr=np.unique(hF[~isskin[hsel][~drop][big]]);hr=hr[oV[hr][:,1]<chin+.012]
if len(hr)>200:
    B_=np.concatenate([R['P'],S]);NB=np.concatenate([normals(R['P'],R['F']),normals(S,sF_)]);t=cKDTree(B_)
    for r_ in range(6):
        g=hV[hr];d,i=t.query(g,k=5);m_=NB[i].mean(1);m_/=n3(m_,axis=1,keepdims=True)+1e-9;h=((g-B_[i].mean(1))*m_).sum(1);p=np.where(d[:,0]<.03,np.clip(.0035-h,0,.02),0);q=cKDTree(g);dd,ii=q.query(g,k=40);w=np.exp(-(dd/.012)**2)*(1+3*(p[ii]>0));hV[hr]=g+(m_[ii]*(p[ii]*w)[...,None]).sum(1)/w.sum(1)[:,None]*1.15
    print('hair lifted',int((p>0).sum()),'of',len(hr))
# ---- shoes and socks
an=(J['ankleL'][1]+J['ankleR'][1])/2;fF=oF[part==1];fF=fF[oV[fF][:,:,1].max(1)<an+c.get('sock_up',.018)]
if KL: # someone who stands still keeps the drawn trousers and shoes of the first model; only a band of the new ones stays, as backing under the shirt
    hem_=np.percentile(S[:,1],4);m=oV[oF].mean(1);q_=L_;dS=n3((q_-lab([c['shirt']])[0])*[.5,1,1],axis=1);dP=n3((q_-lab([c['shorts']])[0])*[.5,1,1],axis=1)
    bad=(isskin&(m[:,1]>hem_-.14))|((dS<dP)&(m[:,1]>hem_-c.get('hem_band',.045)));g_=weld(oV,oF)[1];nb_=np.zeros(g_.max()+1,bool);nb_[g_[bad]]=1;bad|=nb_[g_].any(1)&(m[:,1]>hem_-.14)
    z=(part==1)&(m[:,1]<hem_+KL)&~bad;fF=oF[z];g_=g_[z];_,cc=connected_components(coo_matrix((np.ones(len(g_)*2),(np.r_[g_[:,0],g_[:,1]],np.r_[g_[:,1],g_[:,2]])),shape=(g_.max()+1,)*2),directed=False);z=cc[g_[:,0]];fF=fF[np.bincount(z)[z]>.05*len(z)]
elif c.get('long'): # what is left of the old trousers is tucked up inside the new ones
    q_=lab(tint(fF))-lab([c['shorts']])[0];m_=oV[fF][:,:,1].mean(1)>c.get('cuff',-.478);z=m_&(np.abs(q_[:,1:]).max(1)<9)&(np.abs(q_[:,0])<22);vi_=np.unique(fF[z]);h_=np.clip((oV[vi_,1]+.482)/.02,0,1)
    for S_,g_ in(('L',1),('R',-1)):
        a_=np.array(J['ankle'+S_]);w_=(oV[vi_,0]-(J['ankleL'][0]+J['ankleR'][0])/2)*g_>0;v_=vi_[w_];oV[v_]=np.where([[1,0,1]],a_+[0,0,.004]+(oV[v_]-a_-[0,0,.004])*(1-.34*h_[w_][:,None]),oV[v_])
if c.get('no_cuff'):fF=fF[~((np.abs(lab(tint(fF))-lab([c['shorts']])[0])<[26,10,10]).all(1)&(oV[fF][:,:,1].mean(1)>-.485))]
fW=np.where(oV[:,[0]]>(J['ankleL'][0]+J['ankleR'][0])/2,W1('foot_l',1),W1('foot_r',1))
bF=R['F'][keep];pV=R['P'];gone=(pV[:,1]<an+.007)|(pV[:,1]>mth[1]+.002)|((pV[:,1]>chin+c.get('throat',.31 if c.get('beard') else .72)*d_)&(pV[:,2]>mth[2]-.48*d_))|(R['w'][:,N.index('head')]>.8);gone&=~((R['w'][:,[j for j,x in enumerate(N) if x.split('_')[0] in('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')]].sum(1)>.5)&(pV[:,1]>an+.05));
if KL:gone|=R['w'][:,[j for j,x in enumerate(N) if x.split('_')[0] in('pelvis','thigh','calf') or x=='spine_01']].sum(1)>.3 # the drawn trousers cover these whole
if KL and c.get('pocket'): # fingers inside a pocket are not drawn
    for e in 'lr':
        if e=='r' and c['hello'].endswith('R'):continue
        gone|=R['w'][:,[j for j,x in enumerate(N) if x.endswith('_'+e) and x.split('_')[0] in('index','middle','ring','pinky','thumb')]].sum(1)>.45
bF=bF[~gone[bF].any(1)]
STREE=cKDTree(Pn);PATCH=[]
if KL:
    u_=np.unique(fF);d,i=cKDTree(Pn).query(oV[u_],k=6);q=1/(d+.002);lw=(pW[i]*q[...,None]).sum(1)/q.sum(1,keepdims=True);t=np.clip((an+.030-oV[u_,1])/.03,0,1)[:,None];fW=fW.astype(float);fW[u_]=lw*(1-t)+fW[u_]*t
    pF=pF[Pn[pF][:,:,1].min(1)>hem_-c.get('band',.095)]
    # where the old hand covered the cloth there is a hole : closed with a fan in the trousers' colour
    g_,rep=weld(oV,fF)[1],np.zeros(1);rep=np.zeros((g_.max()+1,3));rep[g_.ravel()]=oV[fF].reshape(-1,3);e_=np.concatenate([g_[:,[0,1]],g_[:,[1,2]],g_[:,[2,0]]]);kk=np.sort(e_,1)@np.array([g_.max()+1,1]);_,iv,ct_=np.unique(kk,return_inverse=True,return_counts=True);b_=e_[ct_[iv.ravel()]==1];_,cb=connected_components(coo_matrix((np.ones(len(b_)),(b_[:,0],b_[:,1])),shape=(len(rep),)*2),directed=False)
    for k_ in np.unique(cb[b_[:,0]]):
        q=b_[cb[b_[:,0]]==k_];p=rep[np.unique(q)]
        if len(q)<4 or p[:,1].max()>hem_-.02 or p[:,1].min()<hem_-.22 or np.ptp(p,axis=0).max()>.13:continue
        print('hole closed',len(q),p.mean(0).round(3));u2,i2=np.unique(q,return_inverse=True);i2=i2.reshape(-1,2);mc=p.mean(0);ot=(mc-Pn.mean(0))*[1,0,1];ot/=n3(ot);add=np.concatenate([mc+(rep[u2]-mc)*1.10,mc[None]])-ot*.0012;tr_=np.c_[i2[:,1],i2[:,0],np.full(len(i2),len(u2))]
        if np.cross(add[tr_[:,1]]-add[tr_[:,0]],add[tr_[:,2]]-add[tr_[:,0]]).sum(0)@ot<0:tr_=tr_[:,::-1]
        PATCH.append((add,tr_))
PC=[('head',*sub(hV,hF,hW),c.get('head_n',7400)),('shirt',*sub(S,sF_,sW),4200),('shorts',*sub(Pn,pF,pW),700 if KL else 3600 if c.get('long') else 2300),('skin',*sub(pV,bF,R['w']),4300),('shoes',*sub(oV,fF,fW),4600 if KL else 1700)]
if PATCH:pv=np.concatenate([a for a,_ in PATCH]);pf=np.concatenate([f+sum(len(a) for a,_ in PATCH[:i]) for i,(_,f) in enumerate(PATCH)]);PC.append(('patch',pv,pf,pW[cKDTree(Pn).query(pv)[1]],10**6))
SRC={'head':hF,'shoes':fF};CF={'patch':lambda P_,N_:np.tile(np.array(c['shorts'],float)*1.04,(len(P_),1))}
if c.get('extras'): # things held or worn, kept from the first model
    # the hand that holds something is kept whole and joined at the wrist
    m=oV[oF].mean(1);wR=np.array(J['wristR']);dR=wR-np.array(J['elbowR']);dR/=n3(dR);off=c.get('grip',-.006);bot=(part==1)&(((m-wR)@dR)>off)&(m[:,0]<-.045)&(m[:,2]>.07)&(m[:,1]>.17);SRC['held']=oF[bot];PC.append(('held',*sub(oV,oF[bot],W1('hand_r',len(oV))),2600));M_=36;th=np.arange(M_)*2*np.pi/M_
    i_=[i for i,p in enumerate(PC) if p[0]=='skin'][0];_,sv,sf,sw,sk_n=PC[i_];hn=sw[:,[j for j,x in enumerate(N) if x.endswith('_r') and x.split('_')[0] in('hand','index','middle','ring','pinky','thumb')]].sum(1);far=(hn>.02)&(((sv-wR)@dR)>off+.010);sf=sf[~far[sf].any(1)];PC[i_]=('skin',*sub(sv,sf,sw),sk_n)
    q_=oV[np.unique(oF[bot&isskin])];q_=q_[np.abs((q_-wR)@dR-off)<.006];e_=sv[(np.abs((sv-wR)@dR-off)<.008)&(hn+sw[:,N.index('lowerarm_r')]>.6)];print('wrist gap',(np.median(q_,0)-np.median(e_,0)).round(4),'girth',np.median(n3(q_-np.median(q_,0),axis=1)).round(4),np.median(n3(e_-np.median(e_,0),axis=1)).round(4))
    # a watch: a band round the new wrist and a face on its back
    wa,wb=(CARRY0:=lambda n,e:(R['A'][N.index(n)]@np.r_[R['B'][n][e],1])[:3])('lowerarm_l',0),(np.array(J['wristL']));wd=(wb-wa)/n3(wb-wa);wc=wb-wd*c.get('watch_up',.012);fv=R['P'][R['w'][:,N.index('lowerarm_l')]+R['w'][:,N.index('hand_l')]>.6];z=np.abs((fv-wc)@wd)<.006;y=fv[z]-wc;out_=-np.array(c['palm']['L'],float);out_=out_-wd*(out_@wd);out_/=n3(out_);sd=np.cross(wd,out_);A1,A2=y@out_,y@sd;wc=wc+out_*(A1.max()+A1.min())/2+sd*(A2.max()+A2.min())/2;r1,r2=np.ptp(A1)/2+.0012,np.ptp(A2)/2+.0012
    prof=[(-.0055,0),(-.0055,.0022),(-.004,.0032),(.004,.0032),(.0055,.0022),(.0055,0)];wV=np.concatenate([wc+wd*p_+(out_*np.cos(th)[:,None]*(r1+q_)+sd*np.sin(th)[:,None]*(r2+q_)) for p_,q_ in prof]);q=[]
    for i in range(len(prof)-1):
        for j in range(M_):a_,b_=i*M_+j,i*M_+(j+1)%M_;q+=[[a_,b_,b_+M_],[a_,b_+M_,a_+M_]]
    g1=np.arange(24)*2*np.pi/24;sq=lambda s_:np.sign(np.cos(g1))*np.abs(np.cos(g1))**.45*s_,lambda s_:np.sign(np.sin(g1))*np.abs(np.sin(g1))**.45*s_
    n0=len(wV);fc=[(.0095,.0088,.0015),(.0095,.0088,.0062),(.0082,.0076,.0074),(.0003,.0003,.0076)];wV=np.concatenate([wV]+[wc+out_*(r1+z_)+wd*sq[0](a_)[:,None]+sd*sq[1](b_)[:,None] for a_,b_,z_ in fc])
    for i in range(3):
        for j in range(24):a_,b_=n0+i*24+j,n0+i*24+(j+1)%24;q+=[[a_,b_,b_+24],[a_,b_+24,a_+24]]
    wF=np.array(q);nn=np.cross(wV[wF[:,1]]-wV[wF[:,0]],wV[wF[:,2]]-wV[wF[:,0]]);md=wV[wF].mean(1);ref=np.where((np.arange(len(wF))<len(wF)-144)[:,None],md-wc-((md-wc)@wd)[:,None]*wd,md-(wc+out_*r1));fl=(nn*ref).sum(1)<0;wF[fl]=wF[fl][:,::-1];PC.append(('watch',wV,wF,W1('lowerarm_l',len(wV)),900))
    CF={'watch':lambda P_,N_:np.where(((((P_-wc)@out_)>r1+.0066)&(np.abs((P_-wc)@wd)<.0084)&(np.abs((P_-wc)@sd)<.0078))[:,None],np.array([176,179,183.]),np.array([58,60,65.]))*(1-.1*(N_[:,1]<-.3))[:,None]}
def see(PCs):
    V=np.concatenate([p[1] for p in PCs]);o=np.cumsum([0]+[len(p[1]) for p in PCs]);F=np.concatenate([p[2]+a for p,a in zip(PCs,o)]);hits=np.zeros(len(F),int)
    for k in range(120):
        y=1-(k+.5)/120*1.75;a=k*2.399963;d=np.array([np.cos(a)*np.sqrt(1-y*y),y,np.sin(a)*np.sqrt(1-y*y)]);u=np.cross([0,1,0],d);u/=n3(u);v=np.cross(d,u);_,fi,_=raster(np.stack([(V@u)*900+560,560-(V@v)*900],1),V@d,F,1120,1120);hits[np.unique(fi[fi>=0])]+=1
    s=hits>=2;out=[];a=0
    for p in PCs:
        F_=p[2];k=s[a:a+len(F_)];a+=len(F_);_,g=weld(p[1],F_)
        for _ in range(3):t=np.zeros(g.max()+1,bool);t[g[k]]=1;k=t[g].any(1)
        out.append((p[0],*sub(p[1],F_[k],p[3]),p[4]))
    return out
PC=see(PC)
# ---- the drawing, only where it shows this very piece
b=np.load(c['mesh']);cm=b['cam'];Mb=cm[:9].reshape(3,3);sb,tx,ty,kb=cm[9:13];q=oV[np.unique(oF[part==1])];k_=np.ptp(q[:,0])/np.ptp(b['V'][:,0]);z_=(q[:,2].max()+q[:,2].min())/2-k_*(b['V'][:,2].max()+b['V'][:,2].min())/2;x_=(q[:,0].max()+q[:,0].min())/2-k_*(b['V'][:,0].max()+b['V'][:,0].min())/2
im=Image.open(c['draw']).convert('RGBA');bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);DR=np.array(bg.convert('RGB').resize((1024,1024)));DL=cv2.cvtColor((DR/255).astype(np.float32),cv2.COLOR_RGB2LAB)
def drawn(P):q=np.stack([(P[:,0]-x_)/k_,(P[:,1]+.5)/k_-.5,(P[:,2]-z_)/k_],1)@Mb.T;w=1/(1-kb*q[:,2]);return (q[:,0]*w*sb+tx)*1024,(ty-q[:,1]*w*sb)*1024
view=Mb.T@np.array([0,0,1.]);AV=np.concatenate([p[1] for p in PC]);o=np.cumsum([0]+[len(p[1]) for p in PC]);AF=np.concatenate([p[2]+a for p,a in zip(PC,o)]);AO=np.concatenate([np.full(len(p[2]),i) for i,p in enumerate(PC)]);X,Y=drawn(AV);dep=AV@view;_,own,_=raster(np.stack([X,Y],1),dep,AF,1024,1024);OW=np.where(own>=0,AO[np.maximum(own,0)],-1);print('drawing seen from',np.degrees(np.arctan2(view[0],view[2])).round(1),'size',round(float(k_),3))
Zb=np.where(own>=0,dep[AF[np.maximum(own,0)]].mean(2),-1).astype(np.float32);step=(cv2.dilate(Zb,np.ones((3,3)))-cv2.erode(Zb,np.ones((3,3))))>.018;step=cv2.dilate(step.astype(np.uint8),np.ones((17,17)))>0
BASE={};GATE={}
for i,(n,*_x) in enumerate(PC):
    if n in('skin','shirt','shorts'):
        r=lab([c[n]])[0];d=DL-r;ch=np.hypot(r[1],r[2]);tol=5+.42*ch
        g=((d[...,1]>-9)&(d[...,1]<16)&(d[...,2]>-11)&(d[...,2]<16)&(d[...,0]>-26)&(d[...,0]<9)) if n=='skin' else ((np.abs(d[...,1])<tol)&(np.abs(d[...,2])<tol)&(d[...,0]>-max(12,c.get('dark',.24)*r[0]))&(d[...,0]<13))
        g&=OW==i
        if n=='shirt' and c.get('glasses'):
            dk=((DL[...,0]<38)&(cv2.erode((OW==i).astype(np.uint8),np.ones((9,9)))>0)).astype(np.uint8);yy,xx=np.where(dk);z=(yy<340)&(np.abs(xx-470)<45);hull=cv2.convexHull(np.stack([xx[z],yy[z]],1).astype(np.int32));gm=np.zeros_like(dk);cv2.fillPoly(gm,[hull],1);g&=cv2.dilate(gm,np.ones((21,21)))==0
        if n!='skin':g&=~step
        flat=g&(np.abs(d).sum(2)<16);BASE[n]=np.median(DR[flat],0).astype(float) if flat.sum()>500 else np.array(c[n],float)
        g=cv2.morphologyEx(g.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3)))*(OW==i);g=cv2.erode(cv2.morphologyEx(g.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3))),np.ones((7,7) if n!='skin' else (5,5)));GATE[n]=g;print(n,BASE[n].round(),'drawn',int(g.sum()),'of',int((OW==i).sum()))
def pick(I,x,y):x0=np.floor(x).astype(int);y0_=np.floor(y).astype(int);a=x-x0;b=y-y0_;I=I.astype(np.float32);e=(lambda v:v[:,None]) if I.ndim==3 else (lambda v:v);return (I[y0_,x0]*e(1-a)+I[y0_,x0+1]*e(a))*e(1-b)+(I[y0_+1,x0]*e(1-a)+I[y0_+1,x0+1]*e(a))*e(b)
def colour(n,P,Nn):
    L=np.array([-.45,.65,.62]);L/=n3(L);l=Nn@L;f=1-.085*(1/(1+np.exp((l-.02)*14)))-.05*(1/(1+np.exp((l+.45)*14)));col=BASE[n]*f[:,None]
    if n=='skin':col=BASE[n]*np.stack([1-(1-f)*.5,1-(1-f)*1.15,1-(1-f)*1.25],1)
    elif BASE[n].max()<90:col=BASE[n]*(1-(1-f)*1.6)[:,None]
    x,y=drawn(P);g=GATE[n];xi=np.clip(x,1,1021);yi=np.clip(y,1,1021);G=np.where(g>0,cv2.GaussianBlur(g.astype(np.float32),(0,0),2.2),0);w=pick(G,xi,yi);face=np.clip(((Nn@view)-.25)/.3,0,1);fi=own[yi.astype(int),xi.astype(int)];fd=np.where(fi>=0,dep[AF[np.maximum(fi,0)]].mean(1),-9);w=w*face*(np.abs(P@view-fd)<.02);w=np.clip((w-.35)/.45,0,1)
    if n=='shirt' and c.get('mark'):x0_,y0_m,x1_,y1_=c['mark'];w=np.where((x>x0_)&(x<x1_)&(y>y0_m)&(y<y1_)&(fi>=0)&(face>0)&(np.abs(P@view-fd)<.03)&(cv2.dilate((DL[...,2]>9).astype(np.uint8),np.ones((9,9)))[np.clip(yi,0,1023).astype(int),np.clip(xi,0,1023).astype(int)]==0),1,w)
    if n=='shorts' and c.get('stripe') and not KL:
        d_s,i_s=STREE.query(P,k=4);a_=(STR[i_s]/(d_s+1e-4)).sum(1)/(1/(d_s+1e-4)).sum(1);a_=np.clip((a_-.4)/.2,0,1)[:,None];col=col*(1-a_)+np.array(c['stripe'],float)*a_;w=w*(1-a_[:,0])
    if n=='shorts' and KL:w=w*np.clip((P[:,1]-hem_+.03)/.01,0,1)
    if n=='skin' and c.get('plain_arms'):w=w*(P[:,1]>nb[1]-.03)
    if n=='skin':w=w*np.clip((nb[1]+(.004 if not c.get('tank') else .034)-P[:,1])/.012,0,1)
    return col*(1-w[:,None])+pick(DR,xi,yi)*w[:,None]
# ---- shrink each piece on its own; an arm never learns from a leg
Q_=[]
for n,V,F,W,k in PC:
    v,f=weld(V,F);cV=np.unique(np.round(V,6),axis=0,return_inverse=True)[1].ravel();_,cc=connected_components(coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2),directed=False);cV=cc[cV];fc=cc[f[:,0]];ps=[x for x in np.unique(fc) if (fc==x).sum()>40] if n=='skin' else [None];vv=[];ff_=[];ww=[];c0=0
    for x in ps:
        f_=f if x is None else f[fc==x];v_,i_=sub(v,f_);mine=np.ones(len(V),bool) if x is None else cV==x;kk=int(k*len(f_)/len(f));v2,f2=fs.simplify(v_.astype(np.float32),i_.astype(np.int32),target_count=kk,agg=3) if len(f_)>kk else (v_,i_);v2=v2.astype(float);t=cKDTree(V[mine]);d,i=t.query(v2,k=3);q=1/(d+1e-5);ww.append((W[mine][i]*q[...,None]).sum(1)/q.sum(1,keepdims=True));vv.append(v2);ff_.append(f2.astype(int)+c0);c0+=len(v2)
    v2=np.concatenate(vv);f2=np.concatenate(ff_);Q_.append((n,v2,f2,np.concatenate(ww),normals(v2,f2)))
print({q[0]:len(q[2]) for q in Q_})
o=np.cumsum([0]+[len(q[1]) for q in Q_]);V=np.concatenate([q[1] for q in Q_]);W=np.concatenate([q[3] for q in Q_]);Nn=np.concatenate([q[4] for q in Q_])
at=xatlas.Atlas()
for q in Q_:at.add_mesh((q[1]*{'head':1.75,'shoes':1.1,'watch':1.8,'held':1.35}.get(q[0],1.)).astype(np.float32),q[2].astype(np.uint32),q[4].astype(np.float32))
po=xatlas.PackOptions();po.resolution=2048;po.padding=4;po.bilinear=True;co=xatlas.ChartOptions();co.max_iterations=2;at.generate(co,po);TS=2048;mx=max(at.width,at.height);vi=[];uv=[];ff=[];oo=[];b_=0
for i in range(len(Q_)):m,f,u=at[i];vi.append(m+o[i]);uv.append(u*[at.width,at.height]/mx);ff.append(f.astype(int)+b_);oo.append(np.full(len(f),i));b_+=len(m)
vi,uv,ff,oo=map(np.concatenate,(vi,uv,ff,oo));T=np.zeros((TS,TS,3),np.float32);_,fi,ba=raster(np.stack([uv[:,0]*TS,uv[:,1]*TS],1),np.zeros(len(uv)),ff,TS,TS);mk=fi>=0;t=ff[fi[mk]];w3=np.c_[ba[mk],1-ba[mk].sum(1)][...,None];P=(V[vi[t]]*w3).sum(1);NN=(Nn[vi[t]]*w3).sum(1);NN/=n3(NN,axis=1,keepdims=True)+1e-9;C=np.zeros((len(P),3));ow=oo[fi[mk]]
def dense(F_,V_):
    n=len(oT);u=oU%1;F_=F_[np.ptp(u[F_],axis=1).max(1)<.5];_,f,b=raster(np.stack([u[:,0]*n,(1-u[:,1])*n],1),np.zeros(len(u)),F_,n,n);k=f>=0;t=F_[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];return (V_[t]*w).sum(1),(oN[t]*w).sum(1),oT[k].astype(float)
for i,q in enumerate(Q_):
    k=ow==i
    if q[0] in BASE:C[k]=colour(q[0],P[k],NN[k]);continue
    if q[0] in CF:C[k]=CF[q[0]](P[k],NN[k]);continue
    a,nn,cc=dense(SRC[q[0]],hV if q[0]=='head' else oV);t=cKDTree(np.c_[a,nn*.012]);d,j=t.query(np.c_[P[k],NN[k]*.012],k=4,workers=-1);w=1/(d+1e-4);x=(cc[j]*w[...,None]).sum(1)/w.sum(1,keepdims=True)
    if q[0]=='shoes' and not KL:l=lab(x);h=P[k][:,1];z=((np.abs(l[:,1]-SKL[1])<9)&(np.abs(l[:,2]-SKL[2])<11)&(l[:,0]>SKL[0]-25)&(h>an-.03))|(h>an-.004);x[z]=np.array(c['sock'],float)*(1-.07*(NN[k][z][:,[2]]<-.2))
    if q[0]=='shoes' and c.get('shoe'):h=P[k][:,1];z=(x.min(1)>140)&(h>-.5+c.get('sole',.02))&(h<an-.010);x[z]=np.array(c['shoe'],float)*(1-.12*(NN[k][z][:,[2]]<-.1))
    if q[0]=='head':
        l=lab(x);z=(P[k][:,1]<chin-.006)&(np.abs(l[:,1]-SKL[1])<11)&(l[:,0]>SKL[0]-30)&(l[:,2]>4) # what is left of its neck takes the body's skin
        x[z]=colour('skin',P[k][z],NN[k][z]) if z.sum() else x[z]
        if c.get('tan'): # brown shade on the cheeks and neck, painted by the model, lifted to his skin tone away from the face front
            l=lab(x);h=P[k];s_=np.clip((.80-NN[k][:,2])/.25,0,1)*np.clip((chin+c['tan']-h[:,1])/.02,0,1)*np.clip((l[:,0]-38)/12,0,1)*np.clip((l[:,2]-7)/5,0,1)*np.clip((SKL[0]-4-l[:,0])/8,0,1)
            if s_.any():x=x*(1-.85*s_[:,None])+.85*s_[:,None]*colour('skin',P[k],NN[k])
    if q[0]=='shoes' and KL and c.get('tidy'): # scraps of the old hand's outline left on the cloth
        p=P[k];l,b0_=lab(x),lab([c['shorts']])[0];z=(p[:,1]>hem_-.135)&(p[:,0]<c['tidy'])&((l[:,0]>b0_[0]+14)|(l[:,0]<b0_[0]-12)|(l[:,1]>b0_[1]+7)|(l[:,2]>b0_[2]+12));y0=np.array(c['shorts'],float);x[z]=y0*1.02
    if q[0]=='shoes' and KL and c.get('stripe'): # the side stripe, redrawn as one clean line
        p,l=P[k],lab(x);xm=np.median(p[:,0]);z=(l[:,0]>42)&(p[:,1]>an+.045);s0=z&(p[:,0]>xm);x[z]=np.array(c['shorts'],float)
        f_=np.polyfit(p[s0,1],p[s0,2],3);st=(np.abs(p[:,2]-np.polyval(f_,p[:,1]))<.0034)&(NN[k][:,0]>.15)&(p[:,0]>xm)&(p[:,1]>an+.035);x[st]=np.array(c['stripe'],float)*.94
    C[k]=x
T[mk]=C;g=(~mk).astype(np.uint8);_,lb=cv2.distanceTransformWithLabels(g,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_PIXEL);lut=np.zeros((lb.max()+1,3),np.float32);lut[lb[mk]]=C;T=lut[lb].clip(0,255).astype(np.uint8)
# ---- the skeleton the page already moves
d=open(f'/home/claude/shalek/src/people/{n_}.bin','rb').read();k=struct.unpack('<I',d[:4])[0];H=json.loads(d[4:4+k]);BN=[x[0] for x in H['bones']];MP={'pelvis':'hips','spine_01':'hips','spine_02':'spine','spine_03':'chest','clavicle_l':'chest','clavicle_r':'chest','neck_01':'neck','head':'head','Root':'hips'}
for s,x in(('l','L'),('r','R')):
    for a,b in(('upperarm','upper'),('lowerarm','fore'),('hand','hand'),('thigh','thigh'),('calf','shin'),('foot','foot'),('ball','foot')):MP[f'{a}_{s}']=b+x
    for a in N:
        if a.endswith('_'+s) and a.split('_')[0] in('index','middle','ring','pinky','thumb'):MP[a]='hand'+x
w=np.zeros((len(V),len(BN)));up=np.clip((V[:,1]-(chin-.014))/.045,0,1)
for j,n in enumerate(N):
    m=MP[n]
    if m=='neck':w[:,BN.index('chest')]+=W[:,j]*(1-up);w[:,BN.index('head')]+=W[:,j]*up
    else:w[:,BN.index(m)]+=W[:,j]
top=np.argsort(-w,1)[:,:4];tw=np.take_along_axis(w,top,1);tw/=tw.sum(1,keepdims=True);lo=V.min(0)-.002;span=float((V.max(0)-lo).max())+.002;bio=io.BytesIO();Image.fromarray(T).save(bio,'WEBP',quality=88,method=6)
A_=[('p',np.round((V[vi]-lo)/span*65535).astype('<u2')),('n',np.round(Nn[vi]*127).astype('i1')),('u',np.round(np.stack([uv[:,0],1-uv[:,1]],1)*65535).astype('<u2')),('b',top[vi].astype('u1')),('w',np.round(tw[vi]*255).astype('u1')),('i',ff.astype('<u2'))]
if c.get('glasses'):
    g=lambda n,t:np.frombuffer(d[4+k+H['parts'][n][0]:],t,H['parts'][n][1]);ep=g('ep','<u2').reshape(-1,3)/65535*H['span']+H['lo'];sv=PC[1][1];sv=sv[normals(PC[1][1],PC[1][2])[:,2]>.2];t=cKDTree(sv[:,:2]);_,j=t.query(ep[:,:2],k=6);gap=ep[:,2]-sv[j][:,:,2].max(1);yy=ep[:,1];bins=np.linspace(yy.min(),yy.max(),7);m_=[(yy[z].mean(),np.percentile(gap[z],4)) for a,b in zip(bins,bins[1:]) if (z:=(yy>=a)&(yy<=b)).sum()>5];p_=np.polyfit(*zip(*m_),1);dz=.0015-np.polyval(p_,yy);dz+=max(0,.0015-np.percentile(gap+dz,6));print('glasses moved',dz.min().round(4),dz.max().round(4));ep=ep+np.c_[0*dz,0*dz,dz]
    A_+=[('ep',np.round((ep-lo)/span*65535).clip(0,65535).astype('<u2')),('ec',g('ec','u1')),('ei',g('ei','<u2'))]
A_.append(('t',np.frombuffer(bio.getvalue(),'u1')));H.update(lo=lo.round(5).tolist(),span=round(span,5),hello=c['hello'],parts={});blob=b''
for n,a in A_:
    while len(blob)%4:blob+=b'\0'
    H['parts'][n]=[len(blob),a.size];blob+=a.tobytes()
h=json.dumps(H,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT,'wb').write(struct.pack('<I',len(h))+h+blob);print('triangles',len(ff),'file',len(h)+len(blob))
def tex(zoom,oy,ds=(28,0,-45,-90,180,90)):
    out=[]
    for d_ in ds:a=np.radians(d_);X=V[vi];x=X[:,0]*np.cos(a)-X[:,2]*np.sin(a);z=X[:,0]*np.sin(a)+X[:,2]*np.cos(a);_,f,b=raster(np.stack([x*zoom+210,430-(X[:,1]-oy)*zoom],1),z,ff,420,860);k=f>=0;t=ff[f[k]];w=np.c_[b[k],1-b[k].sum(1)][...,None];q=(uv[t]*w).sum(1);im=np.full((860,420,3),(196,224,229),np.uint8);im[k]=T[np.clip((q[:,1]*TS).astype(int),0,TS-1),np.clip((q[:,0]*TS).astype(int),0,TS-1)];out.append(im)
    return np.hstack(out)
Image.fromarray(np.vstack([tex(800,0),tex(2100,.32)])).save(f'out/{n_}.jpg',quality=90)
