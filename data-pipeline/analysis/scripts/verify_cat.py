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
    for q in json.load(open(f,encoding='utf-8')):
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
for r in big[:40]: print(f"  {r[0]} | {r[1]} | type {r[4]} | {' '.join(r[5][:4])}")
print(f"분류 ↔ 문항 type 어긋남 {len(rows)} (오답이 달라지는 것 {len(big)} · 갈래만 다른 것 {len(rows)-len(big)}) — 판정 끝난 것은 cat_ok.tsv")
