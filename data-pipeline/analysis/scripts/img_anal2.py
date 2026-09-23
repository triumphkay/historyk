import json,csv,re,difflib,sys;sys.path.insert(0,'/tmp/img')
from hdr import load
from q import pdf
R=json.load(open('regions.json'))
occ=json.load(open('/mnt/user-data/uploads/historyk/data-pipeline/analysis/_img_occ.json'))
N=lambda s:re.sub(r'[\s·,.()\-\'"‘’“”]','',s)
def found(kw,t):
    best=0
    for part in re.split(r'[·]',re.sub(r'\(.*?\)','',kw)):
        p=N(part)
        if len(p)<2: continue
        if p in t: return 1.0
        sm=difflib.SequenceMatcher(None,p,t,autojunk=False);b=sm.find_longest_match(0,len(p),0,len(t)).size
        best=max(best,b/len(p))
    return round(best,2)
out=[]
for o in occ:
    pi,box,src=R[str(o['s'])][str(o['q'])]
    x0,y0,x1,y1=box
    wd=[w for w in load(o['s'],pi) if x0-5<=w[1]<x1 and y0<=w[2]<y1]
    t=N(''.join(w[0] for w in sorted(wd,key=lambda w:(w[2]//20,w[1]))))
    pg=pdf(o['s'])[pi];S=200/72
    tl=N(pg.get_textbox(__import__('fitz').Rect(x0/S,y0/S,x1/S,min(y1,99999)/S))) if len(pg.get_text())>100 else ''
    o['pi']=pi;o['box']=box;o['f']=max(found(o['kw'],t),found(o['kw'],tl));out.append(o)
json.dump(out,open('anal.json','w'),ensure_ascii=False)
from collections import Counter
print(Counter(('있음' if o['f']>=0.75 else '없음', '지문' if o['slot']==0 else '보기') for o in out))
for o in out:
    if 0.5<=o['f']<0.75 or (o['f']>=0.75 and o['f']<1): print(' 애매',o['s'],o['q'],o['kw'],o['f'])
