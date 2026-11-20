# 분류 ↔ json 문항 type 검사 (K 11-16). 키워드 목록표의 분류가 그 이름이 나온 문항의 type 과 다른데,
# 그 문항의 다른 정답 셋 이상은 type 과 맞는 것(한 종류로 묶인 문항)을 보고한다. 시험이 일부러 섞은 문항은 뺀다.
# 판정이 끝난 것은 analysis/scripts/cat_ok.tsv 에 적으면 보고에서 빠진다. 표: analysis/_scratch/cat-vs-type.tsv
import json,glob,re,collections,os,sys
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
OK=set()
if os.path.exists('analysis/scripts/cat_ok.tsv'):
    for l in open('analysis/scripts/cat_ok.tsv',encoding='utf-8').read().splitlines():
        if l and not l.startswith('#') and not l.startswith('키워드\t'): OK.add(l.split('\t')[0])
sys.path.insert(0,'analysis/scripts'); import assign_cond as AC
REG={}; SRC={}
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t'); REG[p[0]]=p[1] if len(p)>1 else ''; SRC[p[0]]=p[2] if len(p)>2 else ''
KF={}
for l in open('analysis/scripts/kfix.tsv',encoding='utf-8').read().splitlines():
    if l.startswith('#') or '\t' not in l: continue
    p=l.split('\t'); KF[p[0]]=p
DATE=re.compile(r'\s*(-\d{1,4}|\d{3,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
cl=lambda n:AC.split.get(DATE.sub('',n.strip()).strip(),(DATE.sub('',n.strip()).strip(),))[0]
SKIP=('시대','고유키워드','수집 제외','선사시대')
def ok(t,c): return c==t or c.startswith(t+' > ') or t.startswith(c+' > ')
use=collections.defaultdict(list); QN={}
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=re.search(r'(\d+)\.json$',f).group(1)
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        t=q.get('type') or ''
        if not t or t.startswith(SKIP) or q.get('req')=='시기' or q.get('form') in ('순서형식','연표형식'): continue
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                s=str(s)
                if ' - ' not in s: continue
                left,_,right=s.rpartition(' - ')
                if re.search(r':[가-힣]+\]?\s*$',left) or re.search(r'@',left): continue   # 꼬리로 조건·분류를 따로 정한 줄은 type 과 다를 수 있다
                for p in right.split(','):
                    if p.strip(): use[cl(p)].append((f"{rd}-{q['number']}",t,'지문' if k=='passage-analyze' else f'선택지{i+1}'))
                    QN.setdefault(f"{rd}-{q['number']}",[]).append(cl(p))
rows=[]
for n,us in use.items():
    c=REG.get(n,'')
    if not c or c.startswith(('고유키워드','시대')) or n in OK: continue   # 시대값은 시기 축이라 type(왕·국가·정권)과 서로 바꿔 쓴다
    types=collections.Counter(t for _,t,_ in us)
    if any(ok(t,c) for t in types): continue
    # 시험이 일부러 다른 종류를 섞은 문항은 빼고, 같은 문항의 다른 정답 셋 이상이 type 과 맞는(한 종류로 묶인) 문항에서만 어긋난 것을 본다
    homo=[(qq,t) for qq,t,_ in us if sum(1 for m in set(QN[qq]) if m!=n and REG.get(m) and ok(t,REG[m]))>=3]
    if not homo: continue
    us=[u for u in us if (u[0],u[1]) in set(homo)]; types=collections.Counter(t for _,t,_ in us)
    rows.append((n,c,SRC.get(n,''),'판정표' if n in KF else '자동',dict(types),sorted({q for q,_,_ in us})[:6]))
rows.sort(key=lambda r:(r[3]!='판정표',r[1],r[0]))
with open('analysis/_scratch/cat-vs-type.tsv','w',encoding='utf-8') as w:
    w.write('키워드\t지금 분류\t분류 출처\t판정표?\tjson 문항 type(횟수)\t문항\n')
    for r in rows: w.write('\t'.join([r[0],r[1],r[2],r[3],', '.join(f'{k} {v}' for k,v in r[4].items()),' '.join(r[5])])+'\n')
top=lambda c:c.split(' > ')[0]+(' > '+c.split(' > ')[1] if c.startswith('문화 > ') and c.count(' > ') else '')
big=[r for r in rows if all(top(t)!=top(r[1]) for t in r[4])]
# 3.2 (K 11-17): 같은 줄기면 가장 세부를 쓴다. 세부 쪽이 더 많이 나오지 않았는데 질문 낱말까지 바뀐 이름은 상위가 맞는 줄에 꼬리가 빠졌을 수 있다
import json_category as JC
QN=json.load(open('hardcodes/question-names.json',encoding='utf-8'))['분류']
def noun(c):
    p=(c or '').split(' > ')
    for i in range(len(p),0,-1):
        if ' > '.join(p[:i]) in QN: return QN[' > '.join(p[:i])]
    return c
deep=[]
for n,us in JC.uses(AC.split).items():
    nm=n if isinstance(n,str) else n[0]
    if nm in OK: continue
    cs=collections.Counter(c for c,*_ in us)
    if len(cs)<2: continue
    d=sorted(cs,key=lambda x:x.count(' > '))[-1]
    if not all(d==k or d.startswith(k+' > ') for k in cs): continue
    o=max((k for k in cs if k!=d),key=lambda k:cs[k])
    if cs[d]<=cs[o] and noun(d)!=noun(o): deep.append((nm,d,dict(cs)))
for r in big[:40]: print(f"  {r[0]} | {r[1]} | type {r[4]} | {' '.join(r[5][:4])}")
for r in deep: print(f"  세부 분류 {r[0]} → {r[1]} | {r[2]}")
# K 11-17: kfix.tsv 의 K 판정과 지금 분류가 다른 이름 — json 이 이겼다는 뜻이다. 꼬리 없는 줄(오답 선택지·지문의 다른 이름)이 문항 type 을 받은 것일 수 있다.
# K 판정대로 그 줄에 꼬리를 달거나(3.2), 판정이 낡았으면 kfix 를 고친다. 판정 끝난 것은 cat_ok.tsv
kdiff=sorted((n,p[1],REG.get(n)) for n,p in KF.items() if len(p)>2 and p[2]=='K' and REG.get(n) and REG[n]!=p[1] and n not in OK)
for r in kdiff: print(f"  K 판정과 다름 {r[0]} | K {r[1]} | 지금 {r[2]}")
print(f"분류 ↔ 문항 type 어긋남 {len(rows)} (오답이 달라지는 것 {len(big)} · 갈래만 다른 것 {len(rows)-len(big)}) · 덜 나온 세부 분류로 질문 낱말이 바뀐 이름 {len(deep)} · K 판정과 다른 분류 {len(kdiff)} — 판정 끝난 것은 cat_ok.tsv")
