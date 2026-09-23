"""sources/images/i*.png -> 유물별 고유 이미지(images/unique) + IMAGE_MAP.csv
규칙: 파일명 i+회차2+문항2+보기2 (00=지문). 같은 유물은 최신 회차 사진을 쓰되,
예전 사진이 1.3배 이상 크면(해상도) 그것을 쓴다. 이름은 verified 보기 hint 기준."""
import json,re,os,shutil,csv
from collections import defaultdict
from PIL import Image
B=os.path.expanduser('~/mnt/historyk/data-pipeline')
ALIAS={'발해영광탑':'영광탑','고려상감청자':'청자상감운학문매병'}   # 같은 유물 (K 확인)
NAME_FIX={'i621302':'무령왕릉 석수'}   # 문항 보기 이름과 사진이 다른 경우 (62-13 ㄴ: 이름은 무령왕릉, 사진은 석수)
EXTRA={}   # 같은 이름인데 따로 둘 사진 (파일명 앞 7자리: 표시 이름)
V={}
for s in range(57,78):
    d=json.load(open(f'{B}/analysis/verified/{s}.json'));d=d['questions'] if isinstance(d,dict) else d;V[s]={x['number']:x for x in d}
rows=[]
for f in sorted(os.listdir(f'{B}/sources/images')):
    m=re.fullmatch(r'i(\d\d)(\d\d)(\d\d)\.\w+',f)
    if not m: continue
    s,q,n=map(int,m.groups());x=V[s][q]
    name=[p['hint'] for p in x['passage'] if '동검' in p['hint']][0] if n==0 else [o['hint'] for o in x['options'] if o['n']==n][0]
    name=NAME_FIX.get(f.split('.')[0],name)
    w,h=Image.open(f'{B}/sources/images/{f}').size;rows.append(dict(f=f,s=s,q=q,n=n,name=name,px=w*h))
K=lambda r:EXTRA.get(r['f'].split('.')[0]) or ALIAS.get(re.sub(r'\s','',r['name']),re.sub(r'\s','',r['name']))
G=defaultdict(list)
for r in rows: G[K(r)].append(r)
U=f'{B}/sources/images/unique'
if os.path.isdir(U):
    for x in os.listdir(U): os.replace(f'{U}/{x}',f'{B}/analysis/_tmp_old_unique_{x}') if False else None
os.makedirs(U,exist_ok=True)
out=[]
for k,v in G.items():
    v.sort(key=lambda r:(r['s'],r['q']),reverse=True);best=v[0]
    for r in v[1:]:
        if r['px']>=best['px']*1.3: best=r
    if k in EXTRA.values(): disp=k
    else:
        names=[r['name'] for r in v if ALIAS.get(re.sub(r'\s','',r['name'])) is None] or [r['name'] for r in v]
        disp=min(names,key=len)
    uf=f"{disp}.{best['f'].split('.')[-1]}"
    shutil.copy2(f"{B}/sources/images/{best['f']}",f'{U}/{uf}')
    out.append(dict(유물명=disp,대표파일=uf,원본=best['f'],출현수=len(v),전체=' '.join(r['f'] for r in v)))
out.sort(key=lambda r:r['유물명'])
with open(f'{B}/sources/images/IMAGE_MAP.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
keep={r['대표파일'] for r in out};stale=[x for x in os.listdir(U) if x not in keep]
print(f'고유 {len(out)}장 (원본 {len(rows)}장)', '| 정리 필요:' if stale else '', stale)
