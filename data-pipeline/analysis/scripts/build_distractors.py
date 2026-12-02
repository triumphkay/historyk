# D-7 오답 보기 채우기 (PROJECT.md 3.2). output/cards.json · output/image_cards.json → output/distractors.json
#  출처 순서: 기출(그 문항의 다른 분석 줄 정답) → 손 지정(C-3) → 분류(같은 최하위 분류, 모자라면 한 층 위 = 상위 분류)
#            → 보충(K 가 쓴 것, hardcodes/distractor-supplement.json) → 인접(시기 카드: 가장 큰 층에서 한 칸씩 옆) → 연도 자동(날짜 있는 정답)
#  기본 6개 · 최소 4개 (K 11-16: 3개 이하면 검토. 선사시대는 나머지 셋). FILL=False 동안은 기출·손 지정·K 보충만.
#  K 검토(D-8): 기출·분류(최하위) 밖 출처(손 지정 중 정답 바뀜·상위 분류·인접·연도 자동)가 든 정답, 최소를 못 채운 정답
#  보고: analysis/_scratch/distractors-report.txt · 검토 목록: analysis/distractor-review.tsv
import json,glob,re,os,sys,collections,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
N,NMIN=6,4   # 오답 3개 이하면 검토 (K 11-16)
FILL=True    # K 11-17: 채운다 (분류 풀·상위 분류·인접·연도 자동). 11-16 에는 기출·K 보충·손 지정만이었다
GOUP=False   # K 11-18: 위 분류(기출 상위·상위 분류)로 올라가 채우지 않는다 — 분류가 다른 오답이라 문제가 된다. 모자란 분류는 K 가 보충(hardcodes/distractor-supplement.json)을 쓴다
SPLIT=AC.split
cards=json.load(open('output/cards.json',encoding='utf-8'))['cards']
icards=json.load(open('output/image_cards.json',encoding='utf-8'))['cards']
REG={}; POOLNAME=set()
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: REG[p[0]]=p[1]
    if len(p)>=4 and p[3] in ('정답','오답풀'): POOLNAME.add(p[0])
ALIAS=collections.defaultdict(set)
for l in open('hardcodes/aliases.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: ALIAS[p[0]].add(p[1]); ALIAS[p[1]].add(p[0])
# ---- 시대값 (timetable.json)
def yr(s):
    if not s: return None
    m=re.match(r'^(-?\d+)(?:-(\d+))?',str(s)); return int(m.group(1))+((int(m.group(2))-1)/12 if m.group(2) else 0)
TT=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
SPAN={}; UP={}; KIND={}; KINGSEQ=collections.defaultdict(list); AGEOF={}; KINGS_IN=collections.defaultdict(list); PRE=[]
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']
        if ep.get('epic')=='선사시대': PRE.append(X); KIND[X]='PRE'; continue
        KIND[X]='TOP'; ys=[]
        if g.get('from'): ys+= [yr(g['from']),yr(g['to'])]
        for s in (g.get('sub') or []):
            nm=s['name'] if isinstance(s,dict) else s; KIND[nm]='TOP'; UP[nm]={X}
            if isinstance(s,dict): SPAN[nm]=(yr(s['from']),yr(s['to']))
        for per in (g.get('period') or []):
            A=per.get('age',''); ys+=[yr(per.get('from')),yr(per.get('to'))]
            if A: AGE=f'{X} {A}'; KIND[AGE]='AGE'; SPAN[AGE]=(yr(per['from']),yr(per['to'])); UP[AGE]={X}
            for k in per.get('list',[]):
                R=f"{X} {k['name']}"; KIND[R]='RULER'; SPAN[R]=(yr(k.get('from')),yr(k.get('to')))
                UP[R]={X}|({f'{X} {A}'} if A else set())
                if R not in KINGSEQ[X]: KINGSEQ[X].append(R)
                if A: AGEOF.setdefault(R,f'{X} {A}'); KINGS_IN[f'{X} {A}'].append(R)
        ys=[y for y in ys if y is not None]
        if ys: SPAN[X]=(min(ys),max(ys))
for X in ('일제강점기','미군정기'): KIND[X]='TOP'
def mid(n): s=SPAN.get(n); return (s[0]+s[1])/2 if s and None not in s else None
AGESEQ=sorted([n for n,k in KIND.items() if k=='AGE'],key=lambda n:SPAN[n][0])
TOPSEQ=sorted([n for n,k in KIND.items() if k=='TOP' and n in SPAN],key=lambda n:SPAN[n][0])
def related_time(a,b):   # 위아래(고려 ⊃ 고려 전기 ⊃ 고려 성종)
    return a in UP.get(b,set()) or b in UP.get(a,set()) or bool(UP.get(a,set())&{b}) or any(a in UP.get(u,set()) for u in UP.get(b,set()))
# ---- 문항별 분석 줄 정답 (기출 출처)
DATE=re.compile(r'\s*(-\d{1,4}|\d{3,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
def clean(n): n=DATE.sub('',n.strip()).strip(); return SPLIT.get(n,(n,))[0]
QANS=collections.defaultdict(list); QIMG=collections.defaultdict(list)
import json_category as JC; CPATH=JC._cpath()
QL=collections.defaultdict(list); QLINE_RAW={}   # (회차,번호) → [(자리, 줄번호, 분류, [정답 — 줄여 쓰지 않은 그대로])] — 분류 = 그 줄의 @꼬리, 없으면 문항 type (K 11-16)
REGTAG='(레지스트리)'
def line_tag(left,t):
    tg=JC.right_tags(left)   # 2단 앞 자리 꼬리는 줄 끝 정답의 분류가 아니다 (4.2)
    if tg:
        ps=CPATH.get(tg[-1].strip(),[]); return ps[0] if len(ps)==1 else '@'+tg[-1].strip()
    if t=='고유키워드': return REGTAG   # K 11-19: 고유키워드 문항은 선택지마다 종류가 달라, 꼬리 없는 줄은 이름마다 레지스트리 분류로 본다
    return '시대' if t.startswith('시대') else t
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        key=(rd,q['number'])
        for k_,arr in (('지문',q.get('passage-analyze') or []),('선택지',q.get('analyze') or [])):
            for i_,s_ in enumerate(arr):
                s_=str(s_)
                if ' - ' not in s_: continue
                l_,_,r_=s_.rpartition(' - ')
                an=[DATE.sub('',x.strip()).strip() for x in r_.split(',') if x.strip()]   # 2단 [A > B] 의 B 는 넣지 않는다 — B 는 A 카드의 정답(카드 칸에서 들어간다)
                QLINE_RAW[(key,'지문' if k_=='지문' else f'선택지{i_+1}',i_+1)]=l_
                QL[key].append(('지문' if k_=='지문' else f'선택지{i_+1}',i_+1,'시대' if ':시기' in l_ else line_tag(l_,q.get('type') or ''),[x for x in an if x]))
        for s in list(q.get('passage-analyze') or [])+list(q.get('analyze') or []):
            s=str(s)
            if ' - ' not in s: continue
            left,_,right=s.rpartition(' - ')
            for p in right.split(','):
                if p.strip(): QANS[key].append(clean(p))
            for b in re.findall(r'>\s*([^,\]>]+)',left): QANS[key].append(clean(re.split(r'[:@]',b)[0]))
        for o in q.get('options') or []:
            m=re.match(r'(?:\([가-마]\)\s*)?\(이미지 - (.+)\)$',str(o).strip())   # 앞에 (가)~(마) 가 붙은 선택지도 (68-49, 11-18)
            if m: QIMG[key].append(m.group(1).strip())
# ---- 이름별 연도(가까운 것부터 고르기 위해)·빈도
YEAR={}
for n in KIND: YEAR[n]=mid(n)
FRONTY={}   # 제시(대표 + 행위)의 연도 — 시기 카드(2형) 정답의 날짜·시대값에서
for c in sorted(cards,key=lambda c:(c['act'] or '')!=''):   # 대표 키워드 자신의 연도는 행위 없는 카드부터 (`과거제` 는 고려 광종, `과거제 폐지` 는 1894)
    if c['form']!='2형': continue
    a=c['answers'][0]
    y=yr(a['dates'][0]) if a['dates'] else mid(a['name'])
    if y is None: continue
    FRONTY.setdefault(c['front_a'],y)
    if c['keyword'] not in YEAR: YEAR[c['keyword']]=y
for f,y in FRONTY.items(): YEAR.setdefault(f,y)
FREQ=collections.Counter()
for c in cards:
    for a in c['answers']: FREQ[a['name']]+=len(a['sources'])
# 연도를 모르는 정답 이름(외국·인물·단체 등)은 그 이름이 정답인 카드들의 제시 키워드 연도 중앙값으로 어림한다 — 가까운 시대의 이름부터 오답으로 고르기 위해
_ky=collections.defaultdict(list)
for c in cards:
    y=FRONTY.get(c['front_a'],YEAR.get(c['keyword']))   # 행위까지의 연도가 있으면 그것 (점검 11-17)
    if y is None: continue
    for a in c['answers']:
        if a['name'] not in YEAR: _ky[a['name']].append(y)
# 분석 줄에서 직접 — `[X] - 왕 1592년` 처럼 날짜나 왕·시대값이 붙은 줄의 괄호 이름(2단 B 포함)은 그 연도 (H-14 3, K 11-26).
# 제시 키워드에서 어림한 연도보다 믿을 만하다 — 진주 대첩이 1885, 우금치 전투가 1947 로 잡히던 것
_ly=collections.defaultdict(list)
for f in sorted(glob.glob('sources/handchecked/*.json')):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        for s_ in list(q.get('passage-analyze') or [])+list(q.get('analyze') or []):
            s_=str(s_)
            if ' - ' not in s_: continue
            l_,_,r_=s_.rpartition(' - ')
            m_=re.search(r'\[([^\]]*)\]\s*$',l_)
            if not m_: continue
            ys=[]
            for x in r_.split(','):
                dm=DATE.search(x.strip())
                if dm: ys.append(int(dm.group(1)))
                else:
                    nm=DATE.sub('',x.strip()).strip()
                    if KIND.get(nm) in ('RULER','AGE') and mid(nm) is not None: ys.append(mid(nm))
            if len(ys)!=1: continue
            for part in m_.group(1).split(', '):
                for seg in part.split(' > '):
                    nm=clean(re.split(r'[:@]',seg)[0])
                    if nm: _ly[nm].append(ys[0])
for n,ys in _ly.items():
    if n in KIND: continue
    ys.sort(); y=ys[len(ys)//2]
    if n not in FRONTY: YEAR[n]=y
LV={n:0 for n,v in YEAR.items() if v is not None}   # 연도의 믿을 만한 정도: 0 시대값·시기 카드 / 1 제시 키워드에서 / 2 함께 나온 이름에서
for n,ys in _ky.items():
    if n in _ly and n not in KIND: LV[n]=0; continue   # 분석 줄에 직접 붙은 연도가 먼저 (H-14 3)
    ys.sort(); YEAR[n]=ys[len(ys)//2]; LV[n]=1
# 그래도 모르는 이름은 문항 번호로 어림한다 — 시험지는 1번(선사)부터 50번(현대)까지 시대순이라, 번호가 비슷한(±2) 이름들의 연도 중앙값을 쓴다. 순서를 정하는 데만 쓴다
_qn=collections.defaultdict(list)
for (rd,no),names in QANS.items():
    for n in set(names): _qn[n].append(no)
_qmed={n:sorted(v)[len(v)//2] for n,v in _qn.items()}
_known=[(m,YEAR[n]) for n,m in _qmed.items() if LV.get(n,9)<=1 and KIND.get(n) is None]
for n,m in _qmed.items():
    if YEAR.get(n) is None:
        ys=sorted(y for q_,y in _known if abs(q_-m)<=2)
        if ys: YEAR[n]=ys[len(ys)//2]; LV[n]=2
# 이름별 대표 연도 표가 어림보다 먼저 (H-14 3, K 11-26) — 시대표 이름(KIND)·시기 카드 날짜(FRONTY)는 그대로
for l in open('hardcodes/keyword-years.tsv',encoding='utf-8').read().splitlines():
    p_=l.split('\t')
    if l.startswith('#') or len(p_)<2 or p_[0]=='이름' or not p_[1].strip(): continue
    if p_[0] in KIND or p_[0] in FRONTY: continue
    YEAR[p_[0]]=float(p_[1]); LV[p_[0]]=0
USED_RULER={a['name'] for c in cards for a in c['answers'] if KIND.get(a['name'])=='RULER'}
SAMEREP=collections.defaultdict(set)
for c in cards:
    for a in c['answers']: SAMEREP[c['keyword']]|=set(a['accept'])
# ---- C-3 손 지정 오답
HAND=collections.defaultdict(list)
for cid,v in json.load(open('analysis/c3-carry.json',encoding='utf-8'))['cards'].items():
    for o in v['old']:
        for h in o['hand_distractors']: HAND[cid].append((clean(h['answer']),h['option'].strip(),h['source']))
SUPP=json.load(open('hardcodes/distractor-supplement.json',encoding='utf-8'))
NOOPT=SUPP.get('보기 뺌',{}); NOOPT_USED=set()
YSPAN=SUPP.get('연도 기간',{}); KPICK=SUPP.get('오답 지정',{})   # K 11-18: 연도 오답에서 뺄 기간 · 카드 오답을 K 가 정한 이름으로
_qj='output/questions.json'   # K 11-18: 2형 질문이 왕·정부를 바로 묻는 꼴(`~한 왕은?`·`관련된 정부는?`·`당시 대한민국 정부는?` — `어느` 가 없는 것)이면 시기·나라 오답을 내지 않는다
QJ=json.load(open(_qj,encoding='utf-8'))['cards'] if os.path.exists(_qj) else {}   # build_all 이 질문을 먼저 한 번 만든다 (build_questions → build_distractors → build_questions). 2형 질문은 오답과 상관없이 정해진다
def ruler_q(cid,nm):
    q=QJ.get(cid,{}).get(nm,{}).get('question') or ''
    if not (KIND.get(nm)=='RULER' and q and '어느' not in q): return False
    return '정부' if q.rstrip('?').endswith('정부는') else ('왕' if q.rstrip('?').endswith('왕은') else True)   # K 11-19: 무엇을 묻는지도 돌려준다
PERSONX={'스티븐스 외교 고문'}   # 고유키워드지만 사람 (K 11-18)
def is_person(n): return (REG.get(n) or '').startswith('인물') or n in PERSONX or (KIND.get(n)=='RULER' and not n.endswith('정부'))
BROADAGE={'조선 후기':{'조선 세도정치기','조선 흥선대원군 섭정기'},'고려 후기':{'고려 원간섭기'}}   # K 11-18 G3: 교과서의 큰 시기가 시대표의 좁은 구간을 품는다 — 그 구간이 정답이면 큰 시기를 오답으로 내지 않는다   # K 11-18: 보기 중 또 맞는 답 — 그 카드에서만 뺀다 (키 review_key)
for c in cards:   # K 11-16: 정답이 바뀐 카드의 손 지정 — 새 정답으로 옮기거나 버린다
    mv=SUPP.get('손 지정 옮김',{}).get(c['front_a'])
    if c['front_a'] in SUPP.get('손 지정 버림',[]): HAND[c['card_id']]=[]
    elif mv: HAND[c['card_id']]=[(mv.get(a,a),o,src) for a,o,src in HAND.get(c['card_id'],[])]
DEC=json.load(open('hardcodes/review-decisions.json',encoding='utf-8'))['판정']   # K 검토 판정 (G-2)
DEC_USED=set(); DEC_BAD=[]
def dec_get(cid,nm,rk):
    """K 판정 — 키는 review_key(`제시|조건|정답`, 이미지 `img|그림|묻는 것|정답`). 분류를 고쳐 card_id 가 바뀌어도 판정이 남는다 (K 11-17). 옛 키 `card_id|정답` 도 받는다"""
    for k in (rk,f"{cid}|{nm}"):
        if k and k in DEC: return k,DEC[k]
    return None,None
TRANS=set(json.load(open('hardcodes/question-names.json',encoding='utf-8'))['목적어로 받는 행위'])
QNAME=json.load(open('hardcodes/question-names.json',encoding='utf-8'))['분류']
def qnoun(c):   # 질문에 쓰는 분류 이름 (build_questions 와 같은 방식)
    p=(c or '').split(' > ')
    for i in range(len(p),0,-1):
        if ' > '.join(p[:i]) in QNAME: return QNAME[' > '.join(p[:i])]
    return c or ''
# 검토 우선순위 (K 11-17): 1 = K 가 직접 확인할 것(모자람·의심), 2 = AI 가 채운 오답·모호한 기출. 검토 웹이 이 순서로 먼저 보인다
PRIO1=('오답 부족','연도 오답 부족','손 지정','상위 분류 —','오답끼리 상하위','K 점검')
PRIO2=('기출 밖 오답','분류 풀로 채움','연도 자동','기출 분류 다름','기출 상위 분류')
def prio(rs): return 1 if any(r.startswith(PRIO1) for r in rs) else 2 if any(r.startswith(PRIO2) for r in rs) else None
def frame(c):
    """2형 질문이 시기를 묻는 꼴(`어느 왕 때의 일인가`)이면 '시기'. build_questions.py 의 gen_2 와 같은 기준 — 주체는 동사 꼴이 될 때만 `~한 왕은?`"""
    if c['form']!='2형' or c['ask']=='관련': return c['ask']
    if c['ask']=='주체':
        t=c['keyword'].split(' ')
        if c['act'] in TRANS or (not c['act'] and len(t)==2 and t[1] in TRANS): return '주체'
    return '시기'
top=lambda c:(c or '').split(' > ')[0]
# 포함 관계 표 (H-14 1, K 11-26) — 한쪽이 정답이면 다른 쪽은 오답으로 쓰지 않는다
_CT=json.load(open('hardcodes/contains.json',encoding='utf-8'))
CONTAIN=collections.defaultdict(set)
for up_,downs_ in _CT['포함'].items():
    for d_ in downs_: CONTAIN[up_].add(d_); CONTAIN[d_].add(up_)
for a_,b_ in _CT['같은 것']: CONTAIN[a_].add(b_); CONTAIN[b_].add(a_)
def near_sort(names,y,seed):
    rng=random.Random(seed); names=sorted(set(names))   # 입력 순서(집합 순서는 실행마다 다르다)에 기대지 않게 먼저 정렬 — 같은 json 이면 늘 같은 오답
    if y is None: return sorted(names,key=lambda n:(-FREQ[n],n))
    return sorted(names,key=lambda n:((abs(YEAR[n]-y)*rng.uniform(0.85,1.15) if YEAR.get(n) is not None else 150-min(FREQ[n],50)),n))   # 연도 모르는 이름은 150년 거리로 치고 자주 나온 것부터
def outward(seq,x):
    if x not in seq: return []
    i=seq.index(x); out=[]
    for d in range(1,len(seq)):
        for j in (i-d,i+d):
            if 0<=j<len(seq): out.append(seq[j])
    return out
def topof(n): return next(iter(u for u in UP.get(n,()) if KIND.get(u)=='TOP'),'')
QTIME=json.load(open('hardcodes/question-names.json',encoding='utf-8'))['시대값']   # 2형 질문 낱말 (build_questions 의 time_word 와 같다)
NONNATION=lambda x: KIND.get(x)=='PRE' or QTIME.get(x)=='시기' or REG.get(x) in ('시대','선사시대')   # 나라가 아닌 시대값(일제강점기·미군정기·삼국시대·선사) — 나라를 묻는 카드의 오답에 내지 않는다 (K 11-17). 대한제국도 시기다 (K 10-19)
ACTW={w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#')}
NOSPLIT={l.split('\t')[0] for l in open('analysis/scripts/nosplit.tsv',encoding='utf-8').read().splitlines()[1:] if l.strip()}
def bare(x):   # 행위를 뗀 꼴 — 같은 것의 행위 있는 꼴·없는 꼴을 가리는 데만 쓴다 (2.2 R1). K 가 고유한 키워드로 정한 구(nosplit.tsv)는 그대로
    if x in NOSPLIT: return x
    if x in SPLIT: return SPLIT[x][0]
    t=x.rsplit(' ',1); return t[0] if len(t)==2 and t[1] in ACTW else x
def rep_show(x):
    """오답 보기에 보일 이름 (K 11-17 B). 행위가 붙은 정답 이름(`회사령 공포`·`송죽회 결성`)은 대표 키워드만 — 분류가 대표 키워드의 것이므로(2.2)
    그 분류를 묻는 카드에서는 대표 키워드가 보기다. 사건·고유키워드는 행위까지가 그 일이고, 정책은 행위까지가 이름이라(`산미 증식 계획`·`공사 노비법 혁파`) 그대로"""
    if x in SPLIT: r=SPLIT[x][0]
    else:
        t=x.rsplit(' ',1); r=t[0] if len(t)==2 and t[1] in ACTW else x
    c=REG.get(x) or REG.get(r) or ''
    if r==x or x in NOSPLIT or c.startswith(('사건','고유키워드','시대','제도 > 정책')): return x
    return r
def shortnm(n): X=topof(n); return n[len(X)+1:] if X else n
def same_person(a,b):   # 조선 고종 ↔ 대한제국 고종: 이름이 같고 재위가 이어진다
    if KIND.get(a)!='RULER' or KIND.get(b)!='RULER' or shortnm(a)!=shortnm(b) or a==b: return False
    sa,sb=SPAN.get(a),SPAN.get(b)
    return bool(sa and sb and None not in sa+sb and min(abs(sa[1]-sb[0]),abs(sb[1]-sa[0]))<=1)
def age_outward(age):   # 같은 나라의 시대부터 한 칸씩, 그다음 다른 나라
    X=topof(age); o=outward(AGESEQ,age)
    return [a for a in o if topof(a)==X]+[a for a in o if topof(a)!=X]
def combined_age(display,name):
    X=next(iter(u for u in UP.get(name,()) if KIND.get(u)=='TOP'),'')
    return display[:-(len(name)-len(X))].strip() if display!=name else None
def compat(ca,cb):
    """기출 보기가 정답과 같은 종류인가 (3.2 '정답과 같은 종류여야 오답이 성립한다'). 대분류가 같아야 하고,
    나라↔나라 아닌 단체, 왕↔왕 아닌 인물은 섞지 않는다. 문화는 둘째 층(유산·기록·종교 …)까지 같아야 한다."""
    if not ca or not cb or top(ca)!=top(cb): return False
    sec=lambda c:(c.split(' > ')+[''])[1]
    if top(ca)=='단체' and (sec(ca)=='국가')!=(sec(cb)=='국가'): return False
    if top(ca)=='인물' and (sec(ca)=='왕')!=(sec(cb)=='왕'): return False
    if top(ca)=='문화' and sec(ca)!=sec(cb): return False
    return True
# ---- 문항별 정답 칸 (K 11-16): 줄이 아니라 카드 정답 하나하나가 칸이다. 칸의 분류:
#   2형(시대를 묻는) 카드 → '시대' · 2단 [A > B] 의 A 카드 → 그 카드 분류(B 의 분류) · 그 밖 → 그 줄의 @꼬리, 없으면 문항 type
#   카드가 없는 줄([] 등)은 줄 정답을 그 줄 분류로 넣는다. `:시기` 줄은 '시대'
LTAG={(k,pl,ln):tg for k,L in QL.items() for pl,ln,tg,an in L}
QLINE=QLINE_RAW

LANS={(k,pl,ln):set(an) for k,L in QL.items() for pl,ln,tg,an in L}   # 줄 오른쪽(` - ` 뒤) 정답
def is_inner(k,s,a):   # 카드 정답이 줄 오른쪽이 아니라 괄호 안(2단 [A > B] 의 B)에서 왔나 — how 가 '2단 A' 가 아니어도(꼬리 등) 그렇다
    return s['how']=='2단 A' or not (set(a['accept'])|{a['name']})&LANS.get((k,s['place'],s['line']),set())
SLOT=collections.defaultdict(list); COVER=set()
RAWREG={(k,pl,ln) for (k,pl,ln),tg in LTAG.items() if tg==REGTAG}   # 고유키워드 문항의 꼬리 없는 줄 — 정답이 고유키워드인 카드는 지금처럼 이 줄들을 모두 기출로 쓴다 (K 11-19)
for c in cards:
    for a in c['answers']:
        for s in c['sources']:
            if f"{s['exam']}-{s['no']}" not in a['sources']: continue
            k=(s['exam'],s['no'])
            inner=is_inner(k,s,a)
            tg='시대' if c['form']=='2형' else (c['category'] if inner else LTAG.get((k,s['place'],s['line'])))
            if tg==REGTAG: tg=c['category']
            SLOT[k].append((c['card_id'],s['place'],s['line'],tg,a['name']))
            if not inner: COVER.add((k,s['place'],s['line']))
for k,L in QL.items():
    for pl,ln,tg,an in L:
        if (k,pl,ln) not in COVER:
            for x in an: SLOT[k].append((None,pl,ln,(REG.get(x) or '고유키워드') if tg==REGTAG else (JC.KFK.get(x,tg) if tg not in ('시대',) and not JC.right_tags(QLINE.get((k,pl,ln),'')) else tg),x))   # 꼬리 없는 줄은 K 판정 먼저 (H-14 2)
def slot_tag(s,form,category,a):
    k=(s['exam'],s['no'])
    tg='시대' if form=='2형' else (category if is_inner(k,s,a) else LTAG.get((k,s['place'],s['line'])))
    return category if tg==REGTAG else tg
def exam_up(srcs,cid,lvl):
    """같은 문항의 다른 정답 중 위 분류 lvl 에 드는 것 (K 11-17: 65-33 의 정미의병 카드 — 같은 문항의 의열단·대한광복회·독립의군부).
    같은 분류 오답이 모자라 위 분류로 올라갈 때, 연도가 가까운 아무 이름보다 시험이 함께 낸 이름을 먼저 쓴다"""
    out=[]
    for s in srcs or []:
        for ocid,pl,ln,tg,x in SLOT.get((s['exam'],s['no']),[]):
            if ocid is not None and ocid==cid: continue
            if tg and (tg==lvl or tg.startswith(lvl+' > ')): out.append(x)
    return list(dict.fromkeys(out))
def exam_of(srcs,cid=None,form=None,category=None,a=None):
    """같은 문항의 다른 카드 정답 — 자기 칸과 분류가 같은 칸만 (K 11-16)"""
    out=[]
    for s in srcs:
        tag=slot_tag(s,form,category,a) if a else None
        for ocid,pl,ln,tg,x in SLOT.get((s['exam'],s['no']),[]):
            if ocid is not None and ocid==cid: continue
            if tag is not None and tg!=tag and not (tag=='고유키워드' and ((s['exam'],s['no']),pl,ln) in RAWREG): continue
            out.append(x)
    return list(dict.fromkeys(out))
def build(cid,ans,display,form,category,qkeys,bad,seed,yhint=None,cond=None,front=None,ask=None,srcs=None,ansobj=None,rq=False):
    """ans 하나의 오답 보기. 반환 (options, review 사유)"""
    K=KIND.get(ans); picked=[]; why=[]; names=set()
    nat=(qnoun(category or REG.get(ans,''))=='나라') if form!='2형' else (K=='TOP' and QTIME.get(ans,QTIME['TOP'])=='나라')   # 질문 낱말이 `나라` 인 카드
    comb=combined_age(display,ans) if form=='2형' and K=='RULER' and not rq else None   # K 11-19: `왕은?` 질문이면 합친 값을 쓰지 않는다
    C0=category or REG.get(ans,'')
    _m=re.search(r'(\S+)의 어느 왕 때',QJ.get(cid,{}).get(ans,{}).get('question') or '')
    natq=_m.group(1) if _m and KIND.get(_m.group(1))=='TOP' else None   # K 12-02: 질문에 나라를 넣어 묻는 카드(`고구려의 어느 왕 때` — 양쪽 당사자, D-11)는 그 나라 왕만 보기에 낸다
    def ok(x):
        if not x or x==ans or x in bad or x in names or x in ALIAS.get(ans,()): return False
        if x in CONTAIN.get(ans,()) or any(x in CONTAIN.get(o['name'],()) for o in picked): return False   # 포함 관계 (H-14 1)
        if ans in x.split('·') or x in ans.split('·'): return False   # `성균관·향교` 처럼 정답이 이름 조각이면 (H-14 1)
        if KIND.get(x) and KIND.get(ans) and related_time(x,ans): return False
        if KIND.get(x) and any(KIND.get(o['name']) and related_time(x,o['name']) for o in picked): return False   # 오답끼리 상하위면 함께 내지 않는다 — 가야와 대가야·금관가야 (K 11-17)
        if same_person(x,ans) and ask!='시기': return False   # 조선 고종 ↔ 대한제국 고종: 시기를 묻는 문제(`어느 왕 때`)면 내도 된다 (K 11-16). `~한 왕은?`·`관련된 왕은?` 꼴과 1형에서는 뺀다
        if nat and NONNATION(x): return False   # 나라를 물으면 나라 오답만 (K 11-17)
        if nat and cond!='상대' and KIND.get(ans)=='TOP' and not KIND.get(x): return False   # 우리 나라가 정답이면 상대국(몽골·여진·거란·당나라 …)은 오답으로 내지 않는다 (K 11-18 점검: 경시서·고구려 계승·관영 상점)
        if form!='2형' and not C0.startswith('고유키워드') and is_person(x)!=is_person(ans): return False   # K 11-18 교차 검증: 1형 보기에 사람과 사람 아닌 것(사건·단체·건축물)을 섞지 않는다 — 기출 보기도 뺀다. 고유키워드 카드는 1형으로 내지 않으므로 그대로
        if form!='2형' and KIND.get(x)=='AGE' and not KIND.get(ans): return False   # 같은 뜻: 시대값이 아닌 정답(사건 등)에 시기(흥선대원군 섭정기 …)를 오답으로 내지 않는다
        if natq and topof(x)!=natq: return False   # K 12-02
        if rq=='왕' and x.endswith('정부') or rq=='정부' and KIND.get(x)=='RULER' and not x.endswith('정부'): return False   # K 11-19: `왕은?` 에 정부, `정부는?` 에 왕을 섞지 않는다
        if rq and KIND.get(x)!='RULER': return False   # K 11-18: `~한 왕은?`·`정부는?` 질문이면 왕·정부만 — 시기(흥선대원군 섭정기·일제강점기 …)·나라·미군정기는 내지 않는다 (11-16 의 `기출이면 섞어 쓴다` 보다 앞선다)
        if form=='2형' and x in BROADAGE and (AGEOF.get(ans) or ans) in BROADAGE[x]: return False   # K 11-18 G3
        if cond=='상대' and (KIND.get(x)=='TOP')!=(KIND.get(ans)=='TOP'): return False   # 상대가 외국이면 오답도 외국 (고려·조선 같은 우리 쪽 나라는 내지 않는다)
        return True
    nd=form!='2형' and C0 and not C0.startswith(('사건','고유키워드','시대'))   # 사건이 아닌 것을 묻는 카드 — 행위 붙은 오답 이름은 대표 키워드로 보인다 (K 11-17 B)
    shown=set()
    def add(x,src,disp=None):
        if len(picked)>=N or not ok(x): return
        d=disp or (rep_show(x) if nd else x)
        if d in shown or (d!=x and (d==ans or d==display or d in bad or d in names or d in ALIAS.get(ans,()))): return   # 대표 키워드로 보이면 정답·다른 보기와 같아질 수 있다
        if any(bare(o['name'])==x or bare(x)==o['name'] for o in picked): return   # 같은 것의 행위 있는 꼴·없는 꼴은 보기에 하나만 — `좌우 합작 7원칙 발표`·`좌우 합작 7원칙` (11-18)
        picked.append(dict(name=x,display=d,source=src)); names.add(x); shown.add(d)
    if K=='PRE':
        for x in PRE: add(x,'선사')
        return picked,[]
    exam=exam_of(srcs,cid,form,category,ansobj) if srcs is not None else [x for k in qkeys for x in QANS.get(k,[])]
    if form=='2형':
        if comb:   # 합친 값: 시대가 다른 왕 (같은 시대의 왕은 내지 않는다)
            for x in exam:
                if KIND.get(x)=='RULER' and AGEOF.get(x) and AGEOF[x]!=comb: add(x,'기출',f"{AGEOF[x]} {x[len(next(iter(u for u in UP[x] if KIND.get(u)=='TOP')))+1:]}")
            for age in (age_outward(comb) if FILL else []):
                ks=[k for k in KINGS_IN[age] if k in USED_RULER]
                y=YEAR.get(ans)
                for k in near_sort(ks,y,seed)[:1]:
                    X=next(iter(u for u in UP[k] if KIND.get(u)=='TOP')); add(k,'인접',f"{age} {k[len(X)+1:]}")
        else:
            # 미군정기와 대한민국의 정부들은 한 줄(미군정기 → 이승만 정부 → …)로 본다 — 기출이 그렇게 섞어 내고 옛 손 지정 오답도 그렇다
            gov=lambda n:n=='미군정기' or (KIND.get(n)=='RULER' and topof(n)=='대한민국')
            same=lambda x:KIND.get(x)==K or (gov(x) and gov(ans)) or KIND.get(x) is not None   # K 11-16: 같은 문항의 다른 줄 정답이면 나라·시기·왕이 섞여도 오답으로 쓴다 — 채우기를 켜도 그대로 (11-17) (겹치는 시기는 ok() 가 뺀다)
            for x in exam:
                if K=='AGE' and KIND.get(x)=='RULER' and AGEOF.get(x) and not gov(x) and len(set(KINGS_IN[AGEOF[x]]))>1: x=AGEOF[x]   # 정답이 시기면 왕 오답은 그 왕의 시기로 (K 11-16: 9산 선문 → 신라 하대 의 오답 신라 신문왕 → 신라 중대). 대한민국 정부, 시기에 왕이 하나뿐인 것(조선 개항기 = 조선 고종)은 왕 이름 그대로
                if K=='TOP' and KIND.get(x) in ('RULER','AGE') and topof(x): x=topof(x)   # 나라를 물으면 시대·왕 오답은 그 나라로 (K 11-17)
                if same(x): add(x,'기출')
            for x in HAND.get(cid,[]):
                if x[0]==ans and same(x[1]): add(x[1],'손 지정')
            if FILL and gov(ans):
                GOVSEQ=['미군정기']+KINGSEQ['대한민국']
                if ans=='미군정기': add('일제강점기','인접')
                for x in outward(GOVSEQ,ans): add(x,'인접')
            seq={'RULER':KINGSEQ.get(next(iter(u for u in UP.get(ans,()) if KIND.get(u)=='TOP'),''),[]),'AGE':AGESEQ,'TOP':TOPSEQ}.get(K,[])
            if K=='TOP' and QTIME.get(ans)=='시기' and '조선' in seq: seq=seq[seq.index('조선'):]   # 시기 값(대한제국·일제강점기·미군정기)의 인접은 조선 앞으로 가지 않는다 (K 11-18)
            for x in ((age_outward(ans) if K=='AGE' else outward(seq,ans)) if FILL else []): add(x,'인접')
            if FILL and K=='RULER' and len(picked)<N:   # 나라에 왕이 적으면(대한제국·후고구려) 앞뒤 나라의 왕으로 이어 간다 — 왕이면 왕, 정부면 정부
                gov=ans.endswith('정부')
                for X in outward(TOPSEQ,topof(ans)):
                    ks=KINGSEQ.get(X,[]); ks=[k for k in ks if k.endswith('정부')==gov]
                    if not ks: continue
                    near=ks[::-1] if SPAN.get(X,(0,0))[0]<SPAN.get(topof(ans),(0,0))[0] else ks
                    for k in near: add(k,'인접')
                    if len(picked)>=N: break
    else:
        C=category or REG.get(ans,'')
        for x in exam: add(topof(x) if C=='단체 > 국가' and KIND.get(x) in ('RULER','AGE') and topof(x) else x,'기출')   # 분류를 따지지 않는다 — 다른 분류인 줄은 exam_of 가 꼬리로 이미 뺐다 (K 11-16). 나라를 물으면 시대·왕 오답은 그 나라로 (K 11-17)
        for x in HAND.get(cid,[]):
            if x[0]==ans: add(x[1],'손 지정')
        y=min([(LV.get(ans,9),0,YEAR.get(ans)),(LV.get(yhint,9),1,YEAR.get(yhint))])[2]; lvl=C   # 정답과 제시 키워드 중 더 믿을 만한 연도
        pool=[n for n in POOLNAME if REG.get(n)==C and (C!='단체 > 국가' or KIND.get(n) not in ('RULER','AGE','PRE'))]   # 나라를 물으면 나라 이름만 (K 11-17 — 청동기 같은 시대값이 섞이지 않게)
        for x in SUPP['카드'].get(front or '',[]): add(x,'보충')   # 카드 단위 보충(K 가 그 카드에 고른 것)은 분류 풀보다 먼저 (K 11-18)
        for x in (near_sort(pool,y,seed) if FILL else []): add(x,'분류')
        for x in SUPP['분류'].get(C,[]): add(x,'보충')   # 분류 단위 보충 (hardcodes/distractor-supplement.json)
        while GOUP and FILL and len(picked)<N and ' > ' in lvl and not SUPP['분류'].get(C):   # 위 분류로 올라가지 않는다 (GOUP=False, K 11-18). 그전에도 분류 단위 보충이 있는 분류는 가지 않았다
            lvl=lvl.rsplit(' > ',1)[0]
            for x in near_sort(exam_up(srcs,cid,lvl),y,seed): add(x,'기출 상위')   # 같은 문항에서 시험이 함께 낸 위 분류 이름 먼저, 연도가 가까운 것부터 (K 11-17)
            pool=[n for n in POOLNAME if (REG.get(n) or '')==lvl or (REG.get(n) or '').startswith(lvl+' > ')]
            for x in near_sort(pool,y,seed): add(x,'상위 분류')
    for o in picked:
        if o['source'] in ('인접','상위 분류'): why.append('기출 밖 오답'); break
    if any(o['source']=='기출 상위' for o in picked): why.append('기출 상위 분류')   # 같은 문항의 위 분류 이름 — 시험이 함께 냈지만 분류가 다르다 (우선순위 2)
    if any(o['source']=='분류' for o in picked): why.append('분류 풀로 채움')   # 다른 문항에 나온 이름으로 AI 가 채운 것 (K 11-17 우선 검토)
    C1=category or REG.get(ans,'')
    if form=='1형' and any(o['source']=='상위 분류' and qnoun(REG.get(o['name'],''))!=qnoun(C1) for o in picked[:NMIN]): why.append('상위 분류 — 질문 낱말과 다름')   # 문제에 나오는 앞 4개만 본다 — 예비 칸은 빼고 (11-17)
    t4=[o['name'] for o in picked[:4]]
    if any(KIND.get(p) and KIND.get(r) and related_time(p,r) for i,p in enumerate(t4) for r in t4[i+1:]): why.append('오답끼리 상하위')
    if form=='1형' and C1 and any(o['source']=='기출' and REG.get(o['name']) and REG[o['name']].split(' > ')[0]!=C1.split(' > ')[0] for o in picked): why.append('기출 분류 다름')
    if len(picked)<NMIN: why.append(f'오답 부족 ({len(picked)}개)')
    return picked,why
def dparse(d):   # '1950-01-15' → (1950,1) · '-108' → (-108,None). 일까지 적힌 날짜는 월까지만 묻는다
    neg=d.startswith('-'); p=d.lstrip('-').split('-'); return (-int(p[0]) if neg else int(p[0])),(int(p[1]) if len(p)>1 else None)
def dfmt(y,m): return (f"기원전 {-y}년" if y<0 else f"{y}년")+(f" {m}월" if m else '')
def dkey(y,m): return f"{y}-{m:02d}" if m else str(y)
def year_opts(cid,a,seed):
    """연도 문제의 오답 (K 11-16: json 에서 연도가 필요한 줄이면 카드에서도 연도를 묻는다). 정답 날짜의 정밀도(연 / 연·월)에 맞춘다.
    출처: 기출 연도(같은 시대값을 정답으로 가진 다른 카드의 날짜) → 연도 자동(그 시대값 기간 안에서 만든 날짜)"""
    if not a.get('dates'): return [],[]
    ans=a['name']; Y,M=dparse(a['dates'][0]); have={dparse(d) for d in a['dates']}
    out=[]; why=[]; seen=set(have)|{(y,None) for y,_ in have}
    ys=YSPAN.get(a.get('review_key'))   # K 11-18 G5: 여러 해에 걸친 일은 그 기간 안의 날짜를 오답으로 쓰지 않는다
    if ys: f0=dparse(ys[0]); t0=dparse(ys[1]); lo=(f0[0],f0[1] or 1); hi=(t0[0],t0[1] or 12)
    def add(y,m,src):
        if len(out)>=N or (y,m) in seen: return
        if m is None and any(y==hy for hy,_ in have): return
        if ys and ((lo[0]<=y<=hi[0]) if m is None else (lo<=(y,m)<=hi)): return
        seen.add((y,m)); out.append(dict(date=dkey(y,m),display=dfmt(y,m),source=src))
    oth={dparse(d) for c in cards for b in c['answers'] if b['name']==ans for d in b['dates']}
    sp=SPAN.get(ans); inspan=lambda y,m:bool(sp and None not in sp and sp[0]-0.01<=y+((m or 1)-1)/12<=sp[1]+0.01)
    if M is None:
        for y in sorted({y for y,_ in oth},key=lambda y:(abs(y-Y),y)): add(y,None,'기출 연도')
        if FILL and len(out)<N and sp and None not in sp:
            rng=random.Random(seed); cand=[y for y in range(int(sp[0]),int(sp[1])+1) if y!=0]; rng.shuffle(cand)
            cand.sort(key=lambda y:abs(y-Y)>30)   # K 11-19: 정답 ±30년 안을 먼저 (그 안의 순서는 무작위 그대로)
            for y in cand:
                if inspan(y,None) or int(sp[0])<=y<=int(sp[1]): add(y,None,'연도 자동')
    else:
        for y,m in sorted({x for x in oth if x[1]},key=lambda x:(abs((x[0]-Y)*12+x[1]-M),x)): add(y,m,'기출 연도')
        for y,m in [] if not FILL else [(Y,M+6 if M<=6 else M-6),(Y-1,M),(Y+1,M),(Y-2,M),(Y+2,M),(Y-3,M),(Y+3,M),(Y-4,M),(Y+4,M)]:
            if inspan(y,m): add(y,m,'연도 자동')
    if (ys or len(out)<NMIN) and FILL and len(out)<N:   # K 11-18: 기간을 빼서 모자라면(또는 시대가 짧아 4개도 못 채우면) 가까운 해로 채운다 — 시대 밖이어도 (연만: Y±k, 연·월: (Y±k, M))
        for k in range(1,80):
            for y in (Y-k,Y+k):
                if y!=0: add(y,M,'연도 자동')
            if len(out)>=N: break
    out.sort(key=lambda o:(o['source']!='기출 연도',))
    if any(o['source']=='연도 자동' for o in out): why.append('연도 자동')
    if len(out)<NMIN: why.append(f'연도 오답 부족 ({len(out)}개)')
    return out,why
# ---- 글 카드
OUT={}; review=[]; stat=collections.Counter(); short=collections.Counter()
for c in cards:
    qkeys=[(s['exam'],s['no']) for s in c['sources']]
    bad=set(c['exclude_options'])|SAMEREP[c['keyword']]|{c['keyword'],c['front_a']}
    for a in c['answers']: bad|=set(a['accept'])
    e=OUT[c['card_id']]=dict(kind='글',form=c['form'],answers={})
    nocard=set(x for a in c['answers'] for x in NOOPT.get(a.get('review_key'),[])) if c.get('multi') else set()   # 복수 정답 카드는 보기를 합치므로 카드 전체에 뺀다
    for a in c['answers']:
        if a.get('review_key') in NOOPT: NOOPT_USED.add(a['review_key'])
        opts,why=build(c['card_id'],a['name'],a['display'],c['form'],c['category'],qkeys,bad|nocard|set(NOOPT.get(a.get('review_key'),[])),c['card_id']+a['name'],c['front_a'] if c['front_a'] in FRONTY else c['keyword'],c['cond'],c['front_a'],frame(c),srcs=[s for s in c['sources'] if f"{s['exam']}-{s['no']}" in a['sources']],ansobj=a,rq=c['form']=='2형' and ruler_q(c['card_id'],a['name']))
        yo,yw=year_opts(c['card_id'],a,c['card_id']+a['name'])
        if QJ.get(c['card_id'],{}).get(a['name'],{}).get('year_only'): why=[]   # K 12-02: 연도만 묻는 정답 — 왕·시기 질문은 내지 않으므로 그 오답의 검토 사유는 달지 않는다 (연도 오답 사유 yw 는 그대로)
        hd=[h for h in HAND.get(c['card_id'],[]) if h[0] not in {b['name'] for b in c['answers']}]
        if hd: why.append('손 지정 — 정답 바뀜: '+', '.join(f"{h[0]}→{h[1]}" for h in hd))
        if a.get('review_key') in KPICK: opts=[dict(name=x,display=x,source='K 지정') for x in KPICK[a['review_key']]]   # K 11-18 점검 메모 (오답 지정)
        k,d=dec_get(c['card_id'],a['name'],a.get('review_key'))
        st=None; pre=why+yw   # 판정 전 사유 — 확인·수정한 정답도 DB review 에 남겨 우선순위를 잃지 않는다 (HANDOFF 데이터 세션 요청, 11-17)
        if d:
            DEC_USED.add(k); st={'통과':'확인'}.get(d.get('status'),d.get('status'))
            if d.get('options'): opts=[dict(name=x,display=x,source='K 지정') for x in d['options']]
            if d.get('year_options'): yo=[dict(date=x,display=dfmt(*dparse(x)),source='K 지정') for x in d['year_options']]
            if st in ('확인','수정'): why,yw=[],[]                       # K 가 보고 끝낸 것
            elif st=='점검' and not why+yw: why=['K 점검']              # 사유가 없던 카드도 점검 목록에 남긴다
            elif st not in ('점검',None): DEC_BAD.append(f"{k}: status {d.get('status')}")
        rq_=c['form']=='2형' and ruler_q(c['card_id'],a['name'])
        e['answers'][a['name']]=dict(display=a['name'] if rq_ and a['display']!=a['name'] else a['display'],options=opts,year_options=yo,review=why+yw,review_all=(pre if st in ('확인','수정') else why+yw),decision=st,note=(d or {}).get('note',''))
    need=NMIN
    if c.get('multi'):   # 복수 정답 카드 (PROJECT.md 5.1, K 11-17): 보기 5개 = 정답 모두 + 오답 (5 − 정답 수). 오답·검토 사유는 카드에 한 벌 — 모든 정답 줄에 같은 오답, 사유는 첫 정답 줄에만
        need=5-len(c['answers']); e['multi']=True
        merged=[]; seen=set()
        for a in c['answers']:
            for o in e['answers'][a['name']]['options']:
                if o['name'] not in seen: seen.add(o['name']); merged.append(o)
        merged=sorted(merged,key=lambda o:o['source'] not in ('기출','손 지정','K 지정'))
        keep=[]
        for o in merged:   # 정답마다 고른 오답을 합치면 상하위가 섞일 수 있다 — 먼저 온 것만 (K 11-17)
            if o['source']=='K 지정' or not KIND.get(o['name']) or not any(KIND.get(k['name']) and related_time(o['name'],k['name']) for k in keep): keep.append(o)
        merged=keep[:N]   # 정답마다 채운 분류 오답보다 기출이 먼저
        rs=list(dict.fromkeys(w for a in c['answers'] for w in e['answers'][a['name']]['review'] if not w.startswith('오답 부족')))
        rs_all=list(dict.fromkeys(w for a in c['answers'] for w in e['answers'][a['name']]['review_all'] if not w.startswith('오답 부족')))
        if len(merged)<need: rs.append(f'오답 부족 ({len(merged)}개)'); rs_all.append(f'오답 부족 ({len(merged)}개)')
        a0=next((e['answers'][a['name']] for a in c['answers'] if e['answers'][a['name']]['decision']),e['answers'][c['answers'][0]['name']])   # 판정은 카드 전체에 쓴다 — 웹은 첫 정답의 키로 쓰고, 정답 순서가 바뀌어도 판정이 있는 정답의 것을 쓴다 (HANDOFF H-4·H-6)
        if any((dec_get(c['card_id'],a['name'],a.get('review_key'))[1] or {}).get('options') for a in c['answers']): merged=a0['options']
        if a0['decision'] in ('확인','수정'): rs=[]
        elif a0['decision']=='점검' and not rs: rs=['K 점검']
        if a0['decision']=='점검' and not rs_all: rs_all=['K 점검']
        if a0['decision'] not in ('확인','수정'): rs_all=rs
        for i,a in enumerate(c['answers']):
            e['answers'][a['name']]['options']=merged; e['answers'][a['name']]['review']=rs if i==0 else []; e['answers'][a['name']]['review_all']=rs_all if i==0 else []
            e['answers'][a['name']]['decision']=a0['decision']; e['answers'][a['name']]['note']=a0['note']   # 복수 정답 카드의 판정은 카드 전체의 것
    for i,a in enumerate(c['answers']):
        x_=e['answers'][a['name']]; x_['priority']=prio(x_['review_all'])   # 판정 전 사유로 매긴다 — 확인·수정해도 그대로
        if x_['review']: review.append((c,a,x_['options'],x_['year_options'],x_['review']))
        if c.get('multi') and i: continue
        stat.update(o['source'] for o in x_['options'])
        if len(x_['options'])<need and KIND.get(a['name'])!='PRE': short[c['form']]+=1
# ---- 이미지 카드
for c in icards:
    qkeys=[(s['exam'],s['no']) for s in c['sources']]
    e=OUT[c['card_id']]=dict(kind='이미지',form='3형',answers={})
    for nm in c['answers']:
        ban=set(NOOPT.get(c.get('review_keys',{}).get(nm),[]))   # K 11-19: 이미지 카드도 `보기 뺌`
        if ban: NOOPT_USED.add(c['review_keys'][nm])
        if c['ask']=='이름':
            bad={nm}|ALIAS.get(nm,set())|ban; picked=[]; names=set()
            def add(x,src):
                if len(picked)<N and x and x not in bad and x not in names: picked.append(dict(name=x,display=x,source=src)); names.add(x)
            spec=(REG.get(nm) or '').count(' > ')>=2; later=[]   # K 11-19: 세부 분류(불상·탑·그림 …)가 있는 카드
            for k in qkeys:
                for x in QIMG.get(k,[]):
                    if spec and REG.get(x) and REG.get(x)!=REG.get(nm): continue   # 분류가 다른 기출 보기는 쓰지 않는다
                    if spec and not REG.get(x): later.append(x); continue   # 분류 없는 기출 이름은 같은 분류 풀 뒤로
                    add(x,'기출')
            C=c['category'] or '문화 > 유산'; lvl=C
            if not FILL: pass
            elif REG.get(nm):
                pool=sorted({x for v in QIMG.values() for x in v if REG.get(x)==C}|{n for n in POOLNAME if REG.get(n)==C})
                for x in near_sort(pool,YEAR.get(nm),c['card_id']): add(x,'분류')
            elif GOUP:   # 레지스트리에 분류가 없는 이미지 이름: 다른 이미지 이름에서 채우고 표시를 남긴다 (GOUP=False 면 하지 않는다, K 11-18)
                hop1={x for k in qkeys for x in QIMG.get(k,[])}
                hop2=sorted({x for v in QIMG.values() if hop1&set(v) for x in v})   # 기출 보기와 함께 나온 이미지(같은 갈래일 가능성이 높다)부터
                for x in hop2: add(x,'상위 분류')
                for x in near_sort(sorted({x for v in QIMG.values() for x in v}),YEAR.get(nm),c['card_id']): add(x,'상위 분류')
            for x in later: add(x,'기출')
            while GOUP and FILL and len(picked)<N and ' > ' in lvl:
                lvl=lvl.rsplit(' > ',1)[0]
                pool=sorted({x for v in QIMG.values() for x in v if (REG.get(x) or '').startswith(lvl)}|{n for n in POOLNAME if (REG.get(n) or '').startswith(lvl)})
                for x in near_sort(pool,YEAR.get(nm),c['card_id']): add(x,'상위 분류')
            why=(['기출 밖 오답'] if any(o['source']=='상위 분류' for o in picked) else [])+([f'오답 부족 ({len(picked)}개)'] if len(picked)<NMIN else [])
            opts=picked
        else:
            tc=OUT.get(c.get('text_card') or '',{}).get('answers',{}).get(nm)
            if tc: opts,why=[o for o in tc['options'] if o['name'] not in ban],list(tc['review'])
            else:
                form='2형' if KIND.get(nm) in ('RULER','AGE','PRE') else '1형'
                opts,why=build(c['card_id'],nm,nm,form,c['category'],qkeys,{nm}|ban,c['card_id'],rq=form=='2형' and ruler_q(c['card_id'],nm))
        k,d=dec_get(c['card_id'],nm,c.get('review_keys',{}).get(nm)); st=None; pre=list(why)
        if d:
            DEC_USED.add(k); st={'통과':'확인'}.get(d.get('status'),d.get('status'))
            if d.get('options'): opts=[dict(name=x,display=x,source='K 지정') for x in d['options']]
            if st in ('확인','수정'): why=[]
            elif st=='점검' and not why: why=['K 점검']
        ra=pre if st in ('확인','수정') else why
        e['answers'][nm]=dict(display=nm,options=opts,year_options=[],review=why,review_all=ra,decision=st,note=(d or {}).get('note',''),priority=prio(ra))
        stat.update(o['source'] for o in opts)
        if why: review.append((dict(card_id=c['card_id'],front_a=f"[이미지] {c['image']} ({c['ask']})",form='3형',excluded=c['excluded']),dict(name=nm,display=nm),opts,[],why))
json.dump(dict(built=__import__('datetime').date.today().isoformat(),note='D-7 오답 보기. 출처: 기출·손 지정·분류·기출 상위(같은 문항의 위 분류)·상위 분류·인접·선사·기출 연도·연도 자동. review 가 있으면 K 검토(D-8)',cards=OUT),
    open('output/distractors.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open('analysis/distractor-review.tsv','w',encoding='utf-8') as w:
    w.write('card_id\t형\t학습제외\t제시\t정답\t사유\t오답 보기(출처)\t연도 보기(출처)\tK 판정\n')
    for c,a,opts,yo,why in sorted(review,key=lambda r:(r[0]['form'],r[0]['front_a'])):
        w.write('\t'.join([c['card_id'],c['form'],'제외' if c.get('excluded') else '',c['front_a'],a['display'],' · '.join(why),
            ', '.join(f"{o['display']}({o['source']})" for o in opts),', '.join(f"{o['display']}({o['source']})" for o in yo),''])+'\n')
R=collections.Counter(w for *_,why in review for w in why for w in [re.sub(r'\s*\(.*|:.*','',w)])
lines=[f"K 판정 {len(DEC)} (쓰임 {len(DEC_USED)} · {dict(collections.Counter({'통과':'확인'}.get(v.get('status'),v.get('status')) for v in DEC.values()))} · 판정 짝 없음 {len(set(DEC)-DEC_USED)}: {sorted(set(DEC)-DEC_USED)[:20]} · 모르는 status {DEC_BAD[:10]})",f"오답 보기: 글 카드 {len(cards)} · 이미지 카드 {len(icards)} · 정답 {sum(len(v['answers']) for v in OUT.values())}",
 f"보기 출처: {dict(stat)}", f"최소 4개 못 채움: {dict(short)} (이미지 포함 전체는 검토 목록)",
 f"K 검토 대상 정답 {len(review)} — 사유별 {dict(R)}",
 f"학습 대상만: {sum(1 for c,*_ in review if not c.get('excluded'))}",
 f"보기 뺌 {len(NOOPT)} (짝 없음 {len(set(NOOPT)-NOOPT_USED)}: {sorted(set(NOOPT)-NOOPT_USED)[:20]})"]
open('analysis/_scratch/distractors-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
