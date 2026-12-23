"""Four views of a painted model with a measuring grid, for writing touch-ups: grid.py <prefix> out.jpg
Each view labels its sideways axis (x from front and back, z from the sides) and height y."""
import sys,os,numpy as np
from PIL import Image,ImageDraw
HERE=os.path.dirname(os.path.abspath(__file__));src=open(HERE+'/paint.py').read();ns={'np':np};exec('from numba import njit\n'+src[src.index('@njit'):src.index('def cam(p)')].replace('(cache=True)',''),ns)
z=np.load(sys.argv[1]+'_fit.npz');V,F,UV,N=z['V'],z['F'],z['UV'],z['N'];T=np.array(Image.open(sys.argv[1]+'_tex.png').convert('RGB')).astype(np.float32);TS=len(T);S=900;W=660;sc=820;o=Image.new('RGB',(W*4,S))
for n,(name,X,Z) in enumerate((('front x',V[:,0],V[:,2]),('viewer-right side z',-V[:,2],V[:,0]),('back x',-V[:,0],-V[:,2]),('viewer-left side z',V[:,2],-V[:,0]))):
    P=np.stack([X*sc+W/2,S/2-V[:,1]*sc],1);_,fi,ba=ns['raster'](P,Z,F,W,S);k=fi>=0;t=F[fi[k]];w=np.c_[ba[k],1-ba[k].sum(1)];uv=(UV[t]*w[...,None]).sum(1);im=np.full((S,W,3),215,np.float32);im[k]=T[np.clip(((1-uv[:,1]%1)*TS).astype(int),0,TS-1),np.clip((uv[:,0]%1*TS).astype(int),0,TS-1)]
    im=Image.fromarray(im.astype(np.uint8));d=ImageDraw.Draw(im);sg=-1 if n in(1,2) else 1
    for g in range(-5,6):
        x=W/2+g*.1*sc;y=S/2-g*.1*sc;d.line((x,0,x,S),fill=(255,0,120) if g==0 else (255,150,190));d.line((0,y,W,y),fill=(0,110,255) if g==0 else (140,190,255));d.text((x+2,2),f'{sg*g*.1:.1f}',fill=(200,0,90));d.text((2,y+1),f'{g*.1:.1f}',fill=(0,60,200))
    d.text((60,16),name,fill='black');o.paste(im,(n*W,0))
o.save(sys.argv[2],quality=88)
