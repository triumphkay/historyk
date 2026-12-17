# H-18: 유물 사진의 배경(회색·하늘색 그라데이션)을 흰색으로. python3.13 (PIL·numpy)
import sys,json,os,numpy as np
from PIL import Image,ImageFilter
from collections import deque
def whiten(src,dst,thr=22):
    im=Image.open(src).convert('RGB'); a=np.asarray(im).astype(float); h,w,_=a.shape
    b=max(2,min(h,w)//40)
    m=np.zeros((h,w),bool); m[:b]=m[-b:]=True; m[:,:b]=m[:,-b:]=True
    ys,xs=np.nonzero(m); X=np.c_[xs/w,ys/h,np.ones(len(xs))]
    bp=a[ys,xs]
    if (bp.min(axis=1)>238).mean()>0.9: return 'white'
    # 테두리 색으로 선형 배경 모델 (튀는 값 한 번 걸러 다시 맞춤)
    C,_,_,_=np.linalg.lstsq(X,bp,rcond=None); r=np.abs(X@C-bp).max(axis=1); k=r<np.percentile(r,70)+1
    C,_,_,_=np.linalg.lstsq(X[k],bp[k],rcond=None)
    rr=np.abs(X@C-bp).max(axis=1)
    if (rr<thr).mean()<0.75: return 'busy'   # 테두리가 한 가지 배경이 아니다 (그림·탁본 등)
    yy,xx=np.mgrid[0:h,0:w]; model=np.stack([xx/w,yy/h,np.ones((h,w))],-1)@C
    close=np.abs(a-model).max(axis=2)<thr
    bg=np.zeros((h,w),bool); q=deque()
    for y,x in zip(ys,xs):
        if close[y,x] and not bg[y,x]: bg[y,x]=True; q.append((y,x))
    while q:
        y,x=q.popleft()
        for dy,dx in((1,0),(-1,0),(0,1),(0,-1)):
            Y,X2=y+dy,x+dx
            if 0<=Y<h and 0<=X2<w and close[Y,X2] and not bg[Y,X2]: bg[Y,X2]=True; q.append((Y,X2))
    frac=bg.mean()
    if frac<0.15 or frac>0.9: return f'skip{frac:.2f}'
    al=Image.fromarray((bg*255).astype('uint8')).filter(ImageFilter.GaussianBlur(1.2))
    al=np.asarray(al)[...,None]/255.0
    out=a*(1-al)+255*al
    Image.fromarray(out.round().astype('uint8')).save(dst); return f'ok{frac:.2f}'
if __name__=='__main__':
    out=sys.argv[1]; res={}
    cards=json.load(open('output/image_cards.json'))['cards']
    for c in cards:
        if c['ask']!='이름' or (c.get('category') or '').startswith('문화 > 유산 > 그림'): continue
        for f in c['files']:
            res[f]=(c['image'],whiten('sources/images/'+f,os.path.join(out,f)))
    json.dump(res,open(os.path.join(out,'result.json'),'w'),ensure_ascii=False,indent=0)
    import collections; print(collections.Counter(v[1][:2] for v in res.values()))
