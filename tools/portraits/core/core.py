"""core.py : MakeHuman's CC0 body, shaped and posed to one person's joints."""
import json,gzip,numpy as np
D='/home/claude/core/mpfb2/src/mpfb/data/'
def body(sex='male'):
    targets=((f'macrodetails/universal-{sex}-young-averagemuscle-averageweight',1),(f'macrodetails/caucasian-{sex}-young',1))
    V=[];F=[];VT=[];FT=[];g=None
    for l in open(D+'3dobjs/base.obj'):
        if l.startswith('v '):V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vt '):VT.append([float(x) for x in l.split()[1:3]])
        elif l.startswith('g '):g=l.split()[1]
        elif l.startswith('f ') and g=='body':
            p=[q.split('/') for q in l.split()[1:]];F.append([int(q[0])-1 for q in p]);FT.append([int(q[1])-1 for q in p])
    V=np.array(V)
    for t,w in targets:
        for l in gzip.open(D+'targets/'+t+'.target.gz','rt'):
            if l[0]=='#' or not l.strip():continue
            i,x,y,z=l.split();V[int(i)]+=w*np.array([float(x),float(y),float(z)])
    tri=[];tt=[]
    for f,t in zip(F,FT):
        tri.append([f[0],f[1],f[2]]);tt.append([t[0],t[1],t[2]])
        if len(f)==4 and f[3]!=f[0]:tri.append([f[0],f[2],f[3]]);tt.append([t[0],t[2],t[3]])
    G=json.load(open(D+'mesh_metadata/basemesh_vertex_groups.json'));jt=lambda n:V[G[n][0][0]:G[n][0][1]+1].mean(0)
    rig=json.load(open(D+'rigs/standard/rig.game_engine.json'));rig=rig.get('bones',rig);W=json.load(open(D+'rigs/standard/weights.game_engine.json'))['weights']
    B={};N=list(rig)
    for n,b in rig.items():
        e=[]
        for k in('head','tail'):
            q=b[k];s=q['strategy']
            if s=='CUBE':e.append(jt(q['cube_name']))
            elif s=='MEAN':e.append(V[q['vertex_indices']].mean(0))
            elif s=='VERTEX':e.append(V[q['vertex_index']])
            else:e.append(None)
        B[n]=e
    w=np.zeros((13380,len(N)))
    for n,v in W.items():
        if n in N:
            for i,x in v:
                if i<13380:w[i,N.index(n)]=x
    w/=np.maximum(w.sum(1,keepdims=True),1e-9)
    return V[:13380],np.array(tri),np.array(VT),np.array(tt),B,N,w,rig
if __name__=='__main__':
    V,F,VT,FT,B,N,w,rig=body();print(V.min(0),V.max(0),len(F),w.sum(1).min())
    for n in('pelvis','spine_01','spine_03','neck_01','head','clavicle_l','upperarm_l','lowerarm_l','hand_l','middle_01_l','thigh_l','calf_l','foot_l','ball_l'):print(n,rig[n]['parent'],[None if e is None else e.round(2).tolist() for e in B[n]])
