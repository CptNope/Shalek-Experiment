"""qa.py : compare each coloured view with the grey render it came from; writes cut-outs p/c_*.png and a sheet"""
import glob,os,sys,numpy as np,cv2
from PIL import Image,ImageDraw
fs=sorted(glob.glob('got/'+sys.argv[1]));n=len(fs);C=5;o=Image.new('RGB',(C*380,380*-(-n//C)),'white');d=ImageDraw.Draw(o)
for i,f in enumerate(fs):
    b=os.path.basename(f)[:-4];g=b.rsplit('_s',1)[0];a=a_=g.split('fill')[1].replace('m','-');src='p/'+g.split('fill')[0]+'fill'+a+'.png';G=np.array(Image.open(src).convert('RGB').resize((1024,1024)));mg=(G.min(2)<250);im=Image.open(f).convert('RGB').resize((1024,1024),Image.LANCZOS)
    p=Image.new('RGB',(1026,1026),im.getpixel((2,2)));p.paste(im,(1,1))
    for xy in((0,0),(1025,0),(0,600),(1025,600)):ImageDraw.floodfill(p,xy,(255,0,255),thresh=18)
    m=~(np.asarray(p)[1:-1,1:-1]==(255,0,255)).all(2);m=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_OPEN,np.ones((5,5)))>0;iou=(m&mg).sum()/(m|mg).sum();hs=cv2.cvtColor(np.array(im),cv2.COLOR_RGB2HSV)[m];gr=float(((hs[:,1]<18)&(hs[:,2]>90)&(hs[:,2]<225)).mean())
    al=(m&mg).astype(np.uint8)*255;q=np.dstack([np.array(im),al]);Image.fromarray(q).save(f'p/c_{b}.png');x,y=i%C*380,i//C*380;o.paste(im.resize((380,380)),(x,y));d.text((x+6,y+6),f'{b} iou {iou:.3f} grey {gr:.2f} sat {hs[:,1].mean():.0f}',fill='red')
o.save('/tmp/qa.jpg')
