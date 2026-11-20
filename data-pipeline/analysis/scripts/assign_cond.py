# 카드 조건 배정 (PROJECT.md 4.3). 앞에서 정해지면 뒤를 보지 않는다:
#   1 꼬리 `:조건`   2 같은 쌍 조건표 cond_plan.tsv   2-1 같은 쌍의 다른 줄에 배경·영향 꼬리가 있으면 그 조건(자동, K 11-11)   3 2단 A 카드 → 관련   4 주체·대상 판정표 subject_plan.tsv   5 문항 req   6 규칙(시대값 → 시기, 나머지 → 관련)
# 모든 문항에 req 가 있으므로 6 은 req 를 정하거나 검사할 때만 쓴다 (--rule 로 규칙값과 어긋나는 줄을 본다).
# 정할 수 없는 줄은 analysis/_scratch/cond-problems.tsv 로 뽑는다.
import json,glob,re,collections,os,sys
ROOT=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
COND={c['이름'] for c in json.load(open('hardcodes/categories.json',encoding='utf-8'))['조건']['목록']}   # 조건 정본
reg={}
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().split('\n')[1:]:
    p=l.split('\t')
    if len(p)>=2: reg[p[0]]=p[1]
split={}
for l in open('analysis/split-applied.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=3: split[p[0]]=(p[1],p[2])
PAIR={}   # A-18 같은 쌍 조건표 (PROJECT.md 2.3): (제시 대표, 정답) → 조건. json 에 꼬리를 달지 않아도 카드에서 맞춘다 (K 11-06)
for l in open('analysis/scripts/cond_plan.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('제시(대표)\t'): continue
    p=l.split('\t'); PAIR[(p[0],p[1])]=p[2]
SUBJ={}   # A-19 주체 판정표 (PROJECT.md 4.3): (제시, 정답) → 주체/시기/관련
for l in open('analysis/scripts/subject_plan.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('제시\t'): continue
    p=l.split('\t'); SUBJ[(p[0],p[1])]=p[3]
SUBJ_REP=collections.defaultdict(set)   # 2.2 R1: 행위 없는 줄은 같은 쌍의 행위 꼴이 있는 것으로 본다 — (대표, 정답) 에 판정이 하나뿐이면 행위 없는 줄도 그 판정 (K 11-11)
for (_k,_a),_c in SUBJ.items(): SUBJ_REP[(split.get(_k,(_k,))[0],_a)].add(_c)
dt=re.compile(r'\s*(?:-\d{1,4}|\d{3,4})년.*$')
def top(c): return c.split(' > ')[0] if c else ''
def rule(kw,cat):
    """기본 조건. 시대값 정답이면 시기, 나머지는 관련 (상대·배경·영향은 사람이 req·꼬리로 적는다)."""
    return '시기' if top(cat) in ('시대','선사시대') else '관련'
def cards(q):
    """문항의 카드 자리마다 (칸, 줄번호, 부분번호, 단계번호, 제시, 정답, 꼬리, 2단A 여부)."""
    for k in ('passage-analyze','analyze'):
        for i,s in enumerate(q.get(k) or []):
            s=str(s)
            if ' - ' not in s: continue
            left,_,ans=s.rpartition(' - ')
            m=re.search(r'\[([^\]]*)\]\s*$',left)
            if m and not re.split(r'[:@]',m.group(1))[0].strip(): continue   # [] · [@분류] — 카드를 만들지 않는다 (PROJECT.md 6.2)
            body=m.group(1) if m else left.strip()
            for pi,part in enumerate(body.split(', ')):
                segs=part.split(' > ')
                for j,sg in enumerate(segs):
                    kw=re.split(r'[:@]',sg)[0].strip()
                    tail=(re.search(r':([^:@\]]+)',sg) or [None,None])[1]
                    last=(j==len(segs)-1)
                    a=dt.sub('',ans.split(',')[0].strip()) if last else re.split(r'[:@]',segs[j+1])[0].strip()
                    a=split.get(a,(a,))[0]
                    yield (k,i,pi,j,kw,a,tail.strip() if tail else None,not last)
DETAIL=('배경','영향')
_AUTO=None
def auto():
    """같은 쌍에 세부 조건(배경·영향) 꼬리가 한 종류로 달려 있으면 그 쌍의 모든 줄이 그 조건이다 (PROJECT.md 2.3, K 11-11).
    조건표에 적지 않아도 된다. 배경·영향이 둘 다 달린 쌍은 정하지 않고 CONFLICT 에 담는다 (detect_cond.py 가 센다)."""
    global _AUTO,CONFLICT
    if _AUTO is None:
        seen=collections.defaultdict(set)
        for f in sorted(glob.glob('sources/handchecked/*.json')):
            rd=re.search(r'(\d+)\.json$',f).group(1)
            for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
                for k,i,pi,j,kw,a,tail,isA in cards(q):
                    if tail in DETAIL: seen[(split.get(kw,(kw,))[0],a)].add((tail,f"{rd}-{q['number']}"))
        _AUTO={}; CONFLICT={}
        for key,v in seen.items():
            rels={x[0] for x in v}
            if len(rels)==1: _AUTO[key]=next(iter(rels))
            elif key not in PAIR: CONFLICT[key]=sorted(v)
    return _AUTO
CONFLICT={}
def assign(q):
    req=q.get('req')
    AUTO=auto()
    for c in cards(q):
        k,i,pi,j,kw,a,tail,isA=c
        cat=reg.get(a,'')
        rep=split.get(kw,(kw,))[0]
        if tail: rel,how=tail,'꼬리'
        elif (rep,a) in PAIR: rel,how=PAIR[(rep,a)],'쌍표'
        elif (rep,a) in AUTO: rel,how=AUTO[(rep,a)],'쌍 세부'
        elif isA: rel,how='관련','2단 A'
        elif q.get('form')!='순서형식' and (kw,a) in SUBJ: rel,how=SUBJ[(kw,a)],'주체표'
        elif q.get('form')!='순서형식' and kw==rep and len(SUBJ_REP.get((rep,a),()))==1: rel,how=next(iter(SUBJ_REP[(rep,a)])),'주체표(R1)'
        elif req: rel,how=('시기' if req=='순서' else req),'req'   # 순서 문항의 줄 카드는 시기 카드다 (PROJECT.md 4.3)
        else: rel,how=rule(kw,cat),'규칙'
        yield c,rel,how,cat
if __name__=='__main__':
    C=collections.Counter(); P=[]; OFF=collections.Counter()
    for f in sorted(glob.glob('sources/handchecked/*.json')):
        rd=re.search(r'(\d+)\.json$',f).group(1)
        for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
            qid=f"{rd}-{q['number']}"
            if q.get('req') and q['req'] not in COND and q['type']!='수집 제외': P.append((qid,'','','req 가 목록 밖',q['req'],'','',''))
            for c,rel,how,cat in assign(q):
                C[rel]+=1
                if rel not in COND: P.append((qid,c[0],c[1]+1,rel,how,c[4],c[5],cat))
                if how=='req' and rule(c[4],cat)!=rel: OFF[(rel,rule(c[4],cat))]+=1
    print(C)
    with open('analysis/_scratch/cond-problems.tsv','w',encoding='utf-8') as w:
        w.write('문항\t칸\t줄\t판정\t사유\t제시\t정답\t정답 분류\n')
        for r in P: w.write('\t'.join(map(str,r))+'\n')
    print('확인 필요',len(P))
    if '--rule' in sys.argv: print('req 와 규칙값이 다른 자리 (req, 규칙):',OFF.most_common())
