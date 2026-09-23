import fitz,re,glob,sys
P='/mnt/user-data/uploads/historyk/data-pipeline/sources/pdf/'
def pdf(s): return fitz.open(glob.glob(P+f'{s}회*')[0])
def locate(doc,q):
    """return (page, rect) of question q"""
    for pi,pg in enumerate(doc):
        W=pg.rect.width
        heads=[]
        for w in pg.get_text('words'):
            if re.fullmatch(r'\d{1,2}\.',w[4]) and (w[0]<60 or abs(w[0]-W/2)<40):
                heads.append((int(w[4][:-1]),w[0],w[1]))
        for n,x,y in heads:
            if n==q:
                col=[h for h in heads if abs(h[1]-x)<20 and h[2]>y]
                y2=min([h[2] for h in col],default=pg.rect.height-40)
                x0=0 if x<W/2-40 else W/2-10
                return pi,fitz.Rect(x0,y-8,x0+W/2+10,y2-4)
if __name__=='__main__':
    for a in sys.argv[1:]:
        s,q=map(int,a.split(':'));d=pdf(s);r=locate(d,q)
        print(a,r)
        if r: d[r[0]].get_pixmap(clip=r[1],dpi=110).save(f'q{s}_{q}.png')

import subprocess,csv,io
def ocr_heads(pg,dpi=150):
    pm=pg.get_pixmap(dpi=dpi);pm.save('/tmp/img/_p.png');sc=72/dpi
    out=subprocess.run(['tesseract','/tmp/img/_p.png','-','--psm','11','tsv'],capture_output=True,text=True).stdout
    H=[];W=pg.rect.width
    for r in csv.DictReader(io.StringIO(out),delimiter='\t',quoting=3):
        t=(r.get('text') or '').strip()
        if re.fullmatch(r'\d{1,2}\.',t):
            x=int(r['left'])*sc;y=int(r['top'])*sc
            if x<70 or abs(x-W/2)<45: H.append((int(t[:-1]),x,y))
    return H
def locate2(doc,q):
    r=locate(doc,q)
    if r: return r
    for pi,pg in enumerate(doc):
        W=pg.rect.width;heads=ocr_heads(pg)
        for n,x,y in heads:
            if n==q:
                col=[h for h in heads if abs(h[1]-x)<25 and h[2]>y+10]
                y2=min([h[2] for h in col],default=pg.rect.height-40)
                x0=0 if x<W/2-45 else W/2-10
                return pi,fitz.Rect(x0,y-8,x0+W/2+10,y2-4)
def locate3(doc,q):
    r=locate(doc,q)
    if r: return r
    g=int((q-1)/4.3)
    for pi in [g,g+1,g-1]:
        if not 0<=pi<len(doc): continue
        pg=doc[pi];W=pg.rect.width;heads=ocr_heads(pg,110)
        for n,x,y in heads:
            if n==q:
                col=[h for h in heads if abs(h[1]-x)<25 and h[2]>y+10]
                y2=min([h[2] for h in col],default=pg.rect.height-40)
                x0=0 if x<W/2-45 else W/2-10
                return pi,fitz.Rect(x0,y-8,x0+W/2+10,y2-4)
