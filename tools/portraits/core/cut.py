"""cut.py : keeps only the shirt from a picture that also shows arms, by skin colour"""
import cv2,numpy as np,glob,sys
out='/mnt/user-data/outputs/cl/';sh=[]
for n in (10,12,13,24,31):
    for g in('cs','cp'):
        im=cv2.imread(glob.glob(f'/mnt/user-data/uploads/**/t{n}{g}_s7_00001_.png',recursive=True)[0]);L=cv2.cvtColor((im/255).astype(np.float32),cv2.COLOR_BGR2LAB)
        bg=(im.min(2)>243).astype(np.uint8);f=bg.copy();m=np.zeros((bg.shape[0]+2,bg.shape[1]+2),np.uint8);cv2.floodFill(f,m,(2,2),2);inside=(f!=2).astype(np.uint8)
        if g=='cs':
            skin=((L[...,1]>5)&(L[...,2]>8)&(L[...,0]>45)).astype(np.uint8);skin=cv2.morphologyEx(skin,cv2.MORPH_OPEN,np.ones((5,5)));skin=cv2.dilate(skin,np.ones((9,9)))
            inside&=1-skin;inside=cv2.morphologyEx(inside,cv2.MORPH_OPEN,cv2.getStructuringElement(2,(13,13)))
        k,lb,st,_=cv2.connectedComponentsWithStats(inside);inside=(lb==1+st[1:,4].argmax()).astype(np.uint8)
        a=cv2.GaussianBlur(inside.astype(np.float32),(0,0),.8)[...,None];r=(im*a+255*(1-a)).astype(np.uint8);cv2.imwrite(f'{out}t{n}{g}.png',r);sh.append(cv2.resize(r,(260,260)))
cv2.imwrite('/tmp/cl.jpg',np.vstack([np.hstack(sh[0::2]),np.hstack(sh[1::2])]))
