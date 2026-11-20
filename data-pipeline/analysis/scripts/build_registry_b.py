import json,re,glob,collections,sqlite3,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S='analysis/_scratch/'
os.makedirs(S,exist_ok=True)
D=json.load(open(S+'u.json')); keep=D['keep']; jkw=D['jkw']; ar=D['ar']; ae=D.get('ae',{}); pre=set(D['pre'])
NOSPLIT={l.split('\t')[0] for l in open('analysis/scripts/nosplit.tsv',encoding='utf-8').read().splitlines()[1:] if l.strip()}
_KF=[l.rstrip('\n').split('\t') for l in open('analysis/scripts/kfix.tsv',encoding='utf-8') if l.strip() and not l.startswith('#')][1:]   # 첫 줄은 머리글
KFIX={r[0]:r[1] for r in _KF}
dt=re.compile(r'\s(?:-\d{1,4}|\d{3,4})년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
ACT=[w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#')]  # 행위어는 hardcodes/actions.txt 하나에서 읽는다
HARD=['전투','정변','반정','봉기','대첩','양요','왜란','호란','사화','환국','천도','점령','수복','함락','획득']   # 이 끝말이 붙은 구는 그 자체가 사건 이름이다 — 떼면 뜻이 달라진다 (PROJECT.md 2.2: 사비 천도)
pat=re.compile(r'^(.*?)\s*('+'|'.join(sorted(ACT,key=len,reverse=True))+r')$')
split={};cand={}
for k in keep:
    if k in NOSPLIT: continue   # 쪼개지 않기로 판정한 구
    if re.search(r'('+'|'.join(HARD)+r')$',k): continue
    m=pat.match(k)
    if m and m.group(1).strip():
        n=m.group(1).strip()
        if jkw.get(n,0)+ar.get(n,0)+ae.get(n,0)>0: split[k]=n
        else: cand.setdefault(n,{})[m.group(2)]=k
# 2.2 보충: 명사 단독이 없어도 같은 명사에 서로 다른 행위가 2가지 이상 붙으면 나눈다
for n,acts in cand.items():
    if len(acts)>=2:
        for k in acts.values(): split[k]=n
# 행위가 두 번 붙은 구(별기군 창설 건의)는 끝까지 따라가 대표 키워드에 닿게 한다
def _root(k,seen=()):
    n=split.get(k)
    return k if not n or n in seen else _root(n,seen+(k,))
split={k:_root(k) for k in split}
U2=sorted({split.get(k,k) for k in keep})
cls=collections.defaultdict(collections.Counter)
for _o in json.load(open('analysis/old-cards-snapshot.json',encoding='utf-8'))['cards']: cls[_o['keyword']][(_o['type'],_o['type_sub'] or '')]+=1   # 옛 카드의 타입 승계 (옛 DB 에서 떠 둔 것, 11-16)
def inherit(k):
    v=cls.get(k)
    if not v: return None
    best=None
    for (t,s),n in sorted(v.items(),key=lambda x:(-x[1],-len(x[0][1]))):
        cl=t+(' > '+s if s else '')
        if cl.startswith(('설명','고유키워드')) and len(v)>1: continue
        best=best or cl
    return '사건 > 운동' if best=='사건 > 활동' else best
def _walk(t,parent=None):
    """categories.json 의 트리를 펼친다. 하위가 없으면 이름(문자열), 있으면 {이름: [하위]} 다."""
    items=t.items() if isinstance(t,dict) else [(x,[]) if isinstance(x,str) else next(iter(x.items())) for x in t]
    for k,v in items:
        p=f'{parent} > {k}' if parent else k
        yield (p,parent)
        yield from _walk(v,p)
def _norm(p):
    """뿌리 `고유키워드 >` 는 생략한다. 고유키워드 자체는 그대로."""
    return p[len('고유키워드 > '):] if p.startswith('고유키워드 > ') else p
TREE=({_norm(p) for p,_ in _walk(json.load(open('hardcodes/categories.json',encoding='utf-8'))['트리'])}|{_norm(p) for p,_ in _walk({k:v for k,v in json.load(open('hardcodes/categories.json',encoding='utf-8'))['시대값'].items() if k!='안내'})})-{'고유키워드'}   # 시대값: 분류는 아니지만 시기 카드 정답 표시로 남긴다
T2C={'왕':'인물 > 왕','인물':'인물','국가':'단체 > 국가','사건':'사건','정부':'시대 > 정권','단체':'단체 > 기관','지역':'지역 > 국내','기구':'제도 > 기구','문화유산':'문화 > 유산','운동':'사건 > 운동','군사조직':'단체 > 군사조직','선사시대':'선사시대','상대국가':'단체 > 국가','제도':'제도 > 정책','개혁':'개혁','종교':'문화 > 사상','조약':'제도 > 조약','역사서':'문화 > 기록 > 역사서','궁궐':'문화 > 유산 > 건축','헌법':'제도 > 헌법','신문':'문화 > 기록 > 신문','신분':'단체 > 신분','의병':'단체 > 의병','세시풍속':'문화 > 풍속','사절단':'단체 > 사절단','시기':'시대'}
votes=collections.defaultdict(collections.Counter)
TV=collections.defaultdict(collections.Counter)   # 정답 선택지의 type 표
for f in glob.glob('sources/handchecked/*.json'):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        t=q.get('type')
        if t=='수집 제외': continue
        # type 은 정답 선택지의 분류다 — 정답 선택지 줄에만 표를 준다. 시대 갈래는 2형용이라 1형 분류에 넣지 않는다
        az=q.get('analyze') or []; a0=q.get('answer')
        ai={i-1 for i in (q.get('actual-answer') or [])} if q.get('form')=='보기형식' else ({a0-1} if isinstance(a0,int) and a0>=1 else set())
        tv=t if (t in TREE and not t.startswith('시대')) else None
        for fld in ('passage-analyze','analyze'):
            for xi,x in enumerate(q.get(fld) or []):
                l=str(x)
                if ' - ' not in l: continue
                if fld=='analyze' and xi in ai and tv:
                    for a in l.rsplit(' - ',1)[1].split(','):
                        a=dt.sub('',a.strip()).strip()
                        if a: TV[split.get(a,a)][tv]+=1
                m=re.search(r'\[([^\]]*)\]',l); tail=None; ctail=None
                if m:
                    for p in m.group(1).split(','):
                        seg=p.split(' > ')[-1]   # 정답(` - ` 오른쪽)으로 가는 마지막 단계의 꼬리만 본다
                        mc=re.search(r'@([^:@]+)',seg); mr=re.search(r':([^:@]+)',seg)
                        if mc: ctail=mc.group(1).strip()
                        if mr: tail=mr.group(1).strip()
                # @분류 꼬리가 있으면 그 줄의 정답 분류를 덮어쓴다. 없으면 문항 type, 그다음 :시기 → 시대
                cl=(T2C.get(ctail,ctail) if ctail else None) or tv or (T2C.get(tail) if tail else None)
                if not cl: continue
                for a in l.rsplit(' - ',1)[1].split(','):
                    a=dt.sub('',a.strip()).strip()
                    if a: votes[split.get(a,a)][cl]+=1
json.dump({'split':split,'U2':U2,'votes':{k:dict(v) for k,v in votes.items()},'tv':{k:dict(v) for k,v in TV.items()},
           'inh':{k:inherit(k) for k in U2 if inherit(k)}},open(S+'m.json','w'),ensure_ascii=False)
print('split',len(split),'U2',len(U2))
