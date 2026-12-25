"""pose.py : bend and stretch the core body to a person's joints. Returns rest and posed points and a function that carries clothes along."""
import numpy as np,json
from core import body
def frame(d,side):
    d=d/np.linalg.norm(d);s=side-d*(side@d);s/=np.linalg.norm(s);return np.stack([s,d,np.cross(s,d)],1) # columns: side, along, forward
def rotto(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b);v=np.cross(a,b);c=a@b;K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]);return np.eye(3)+K+K@K/(1+c+1e-9)
def solve(J,thick={},sex="male",palm={},curl={},shut=.75):
    """J: joints in the figure's own units (height 1). Gives a 4x4 for every bone."""
    V,F,VT,FT,B,N,w,rig=body(sex);s0=1/(V[:,1].max()-V[:,1].min());M={}
    g=lambda n,e=0:B[n][e]
    def seg(a0,b0,a1,b1,R,rad,ax=None): # rest a0->b0 becomes a1->b1
        d0=(b0-a0)/np.linalg.norm(b0-a0);k=np.linalg.norm(b1-a1)/np.linalg.norm(b0-a0) if ax is None else ax;S=rad*np.eye(3)+(k-rad)*np.outer(d0,d0);A=np.eye(4);A[:3,:3]=R@S;A[:3,3]=a1-R@S@a0;return A
    hl,hr,sl,sr=(np.array(J[k]) for k in('hipL','hipR','shoulderL','shoulderR'));H0=(g('thigh_l')+g('thigh_r'))/2;S0=(g('upperarm_l')+g('upperarm_r'))/2;H1=(hl+hr)/2;S1=(sl+sr)/2+np.array(J.get('sdrop',[0,0,0]))
    up0,up1=S0-H0,S1-H1;fh=frame(up1,hl-hr);fs=frame(up1,sl-sr);f0=frame(up0,g('upperarm_l')-g('upperarm_r'));ay=np.linalg.norm(up1)/np.linalg.norm(up0);kx=np.linalg.norm(sl-sr)/np.linalg.norm(g('upperarm_l')-g('upperarm_r'));kh=thick.get('hip',kx);kz=thick.get('deep',s0*1.05)
    def torso(t):
        f=fh*(1-t)+fs*t;f,_=np.linalg.qr(f);f=f*np.sign((f*fs).sum(0));sc=np.diag([kh*(1-t)+kx*t,ay,kz]);A=np.eye(4);R=f@sc@f0.T;A[:3,:3]=R;A[:3,3]=H1-R@H0;return A
    for n,t in(('Root',0),('pelvis',0),('spine_01',.33),('spine_02',.66),('spine_03',1),('clavicle_l',1),('clavicle_r',1)):M[n]=torso(t)
    U=fs@f0.T
    # neck: upright, from the chest to under the skull
    a0=g('neck_01');b0=g('head');a1=(M['spine_03']@np.r_[a0,1])[:3];b1=np.array(J['skull']) if 'skull' in J else a1+(b0-a0)*s0;R=rotto(U@(b0-a0),b1-a1)@U;rn=thick.get('neck',s0);M['neck_01']=seg(a0,b0,a1,b1,R,rn);M['head']=seg(b0,g('head',1),b1,None,U,s0*1.2,s0*1.2)
    for s,q in(('_l','L'),('_r','R')):
        a0,b0,c0=g('upperarm'+s),g('lowerarm'+s),g('hand'+s);a1,b1,c1=(np.array(J[k+q]) for k in('shoulder','elbow','wrist'));a1=a1+np.array(J.get('sdrop',[0,0,0]))
        R=rotto(U@(b0-a0),b1-a1)@U;ra=thick.get('arm',s0);M['upperarm'+s]=seg(a0,b0,a1,b1,R,ra);R2=rotto(R@(c0-b0),c1-b1)@R
        d=(c1-b1)/np.linalg.norm(c1-b1);spin=lambda ax,t:(lambda K:np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K)(np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]))
        # the way the palm looks in the plain body, and the way it should look here
        m0=g('middle_01'+s);hd=(m0-c0)/np.linalg.norm(m0-c0);pn=np.cross(hd,g('index_01'+s)-g('pinky_01'+s));bend=g('middle_03'+s,1)-m0;bend=bend-hd*(bend@hd);pn=pn/np.linalg.norm(pn);pn=pn*np.sign(pn@bend)
        tip=(np.array(J['index'+q])+np.array(J['pinky'+q]))/2;hdir=(tip-c1)/np.linalg.norm(tip-c1);R3=rotto(R2@hd,hdir)@R2;tw=0
        if q in palm:
            want=np.array(palm[q],float);want=want-hdir*(want@hdir);want/=np.linalg.norm(want);have=R3@pn;tw=np.arctan2(np.cross(have,want)@hdir,have@want)
        M['lowerarm'+s]=seg(b0,c0,b1,c1,spin(d,tw*.5)@R2,thick.get('fore',ra));hs=thick.get('hand',s0*1.1);R3=spin(hdir,tw)@R3;A=seg(c0,m0,c1,None,R3,hs,hs);M['hand'+s]=A
        for f in('index','middle','ring','pinky','thumb'):
            C=np.eye(4);fg=g(f'{f}_01{s}',1)-g(f'{f}_01{s}')
            if f in('index','ring','pinky'):
                m1=g('middle_01'+s,1)-m0;u1=fg-pn*(fg@pn);u2=m1-pn*(m1@pn);u1/=np.linalg.norm(u1);u2/=np.linalg.norm(u2);r_=spin(pn,np.arctan2(np.cross(u1,u2)@pn,u1@u2)*shut);h0=g(f'{f}_01{s}');C[:3,:3]=r_;C[:3,3]=h0-r_@h0
            c_=np.radians(curl.get(q,0))*(.45 if f=='thumb' else 1)
            for j,k_ in((1,.9),(2,1.),(3,.7)):
                n=f'{f}_0{j}{s}';h0=g(n);fd=(g(n,1)-h0)/np.linalg.norm(g(n,1)-h0);ax=np.cross(fd,pn);ax/=np.linalg.norm(ax);X=np.eye(4);r_=spin(ax,c_*k_);X[:3,:3]=r_;X[:3,3]=h0-r_@h0;C=C@X;M[n]=A@C
        a0,b0,c0=g('thigh'+s),g('calf'+s),g('foot'+s);a1,b1,c1=(np.array(J[k+q]) for k in('hip','knee','ankle'));P=fh@f0.T;R=rotto(P@(b0-a0),b1-a1)@P;rl=thick.get('leg',s0);M['thigh'+s]=seg(a0,b0,a1,b1,R,rl);R2=rotto(R@(c0-b0),c1-b1)@R;M['calf'+s]=seg(b0,c0,b1,c1,R2,rl);t=np.array(J['toe'+q])-np.array(J['heel'+q]);t0=(g('ball'+s,1)-c0)*[1,0,1];R3=rotto(R2@t0,t)@R2;M['foot'+s]=M['ball'+s]=seg(c0,g('ball'+s),c1,None,R3,s0,s0)
    A=np.stack([M[n] for n in N])
    def carry(P,W):Q=np.einsum('vb,bij->vij',W,A);return np.einsum('vij,vj->vi',Q[:,:3,:3],P)+Q[:,:3,3]
    return dict(V=V,F=F,VT=VT,FT=FT,B=B,N=N,w=w,A=A,carry=carry,P=carry(V,w),s0=s0)
