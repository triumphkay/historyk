import sys;sys.path.insert(0,'/tmp/img')
from q import *
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage
def blobs(s,q,dpi=150):
    d=pdf(s);pi,r=locate3(d,q);pm=d[pi].get_pixmap(clip=r,dpi=dpi)
    im=Image.frombytes('RGB',(pm.width,pm.height),pm.samples);a=np.asarray(im.convert('L'))
    # "photo" pixels: not near-white, and colorful or mid-gray regions; dilate to merge
    hsv=np.asarray(im.convert('HSV'));sat=hsv[...,1]
    m=(a<235)
    m=ndimage.binary_closing(m,iterations=3)
    lab,n=ndimage.label(m)
    out=[]
    for i,sl in enumerate(ndimage.find_objects(lab)):
        h=sl[0].stop-sl[0].start;w=sl[1].stop-sl[1].start
        if h<50 or w<50: continue
        fill=(lab[sl]==i+1).mean()
        region=np.asarray(im)[sl]; colorful=(sat[sl]>40).mean()
        out.append((sl[1].start,sl[0].start,sl[1].stop,sl[0].stop,round(fill,2),round(colorful,2)))
    dr=ImageDraw.Draw(im)
    for k,b in enumerate(out):
        dr.rectangle(b[:4],outline='red',width=3);dr.text((b[0]+4,b[1]+4),str(k),fill='red')
    im.save(f'b{s}_{q}.png');return im,out
if __name__=='__main__':
    for a in sys.argv[1:]:
        s,q=map(int,a.split(':'));_,o=blobs(s,q);print(a,[(k,)+b for k,b in enumerate(o)])
