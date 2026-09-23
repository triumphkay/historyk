import json,sys,fitz;sys.path.insert(0,'/tmp/img')
from q import pdf
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage
R=json.load(open('regions.json'));r=json.load(open('anal.json'))
F=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',22) if __import__('os').path.exists('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc') else None
def region_img(s,q,dpi=150):
    pi,box,_=R[str(s)][str(q)];S=200/72;pg=pdf(s)[pi]
    rect=fitz.Rect(box[0]/S,box[1]/S,box[2]/S,min(box[3]/S,pg.rect.height-30))
    pm=pg.get_pixmap(clip=rect,dpi=dpi);return Image.frombytes('RGB',(pm.width,pm.height),pm.samples)
def blobs(im):
    a=np.asarray(im.convert('L'));m=ndimage.binary_closing(a<235,iterations=3);lab,n=ndimage.label(m);out=[]
    for i,sl in enumerate(ndimage.find_objects(lab)):
        h=sl[0].stop-sl[0].start;w=sl[1].stop-sl[1].start
        if h>=50 and w>=50: out.append((sl[1].start,sl[0].start,sl[1].stop,sl[0].stop))
    return out
if __name__=='__main__':
    nv=[o for o in r if o['f']<1];keys=[]
    for o in nv:
        k=(o['s'],o['q'])
        if k not in keys: keys.append(k)
    B={}
    tiles=[]
    for s,q in keys:
        im=region_img(s,q);bl=blobs(im);B[f'{s}_{q}']=bl;dr=ImageDraw.Draw(im)
        for i,b in enumerate(bl): dr.rectangle(b,outline='red',width=3);dr.text((b[0]+3,b[1]+1),str(i),fill='red',font=F)
        lab=' / '.join(f"{o['kw']}[{'지문' if o['slot']==0 else '보기'+str(o['slot'])}]" for o in nv if (o['s'],o['q'])==(s,q))
        t=Image.new('RGB',(im.width,im.height+34),'white');t.paste(im,(0,34));ImageDraw.Draw(t).text((5,2),f'{s}-{q}: {lab}',fill='blue',font=F)
        t.thumbnail((620,900));tiles.append(t)
    json.dump(B,open('blobs.json','w'))
    for k in range(0,len(tiles),6):
        g=tiles[k:k+6];W=620*3;H=900*((len(g)+2)//3);o=Image.new('RGB',(W,H),'white')
        for j,t in enumerate(g): o.paste(t,((j%3)*620,(j//3)*900))
        o.save(f'rv{k//6}.png')
    print(len(keys),'regions',len(tiles))
