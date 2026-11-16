import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import json,re,collections,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S='analysis/_scratch/'
os.makedirs(S,exist_ok=True)
M=json.load(open(S+'m.json')); U2=M['U2']; split=M['split']; votes=M['votes']; inh=M['inh']; TVOTE=M.get('tv',{})
D=json.load(open(S+'u.json')); pre=set(D['pre'])
_KF=[l.rstrip('\n').split('\t') for l in open('analysis/scripts/kfix.tsv',encoding='utf-8') if l.strip() and not l.startswith('#')][1:]   # 첫 줄은 머리글
KFIX={r[0]:r[1] for r in _KF}
KWHO={r[0]:(r[2] if len(r)>2 and r[2] else 'K') for r in _KF}   # 판정: K / AI
ERA=r'^(고구려|백제|신라|가야|발해|고려|조선|대한제국|일제강점기|대한민국|미군정기|후백제|후고구려|통일신라|고조선|부여|옥저|동예|삼한|대가야|금관가야|탐라|원삼국)'
R=[(r'^(구석기|신석기|청동기|철기)$','선사시대'),(ERA+r'.*정부$','시대 > 정권'),(r'^미군정기?$','시대 > 정권'),
 (ERA+r'.*(왕|마립간|여왕)$','인물 > 왕'),(ERA+r'.*(섭정기|통치기|전기|후기|개항기|세도정치기|원간섭기|무신집권기)$','시대'),(ERA+r'$','단체 > 국가'),
 (r'(전투|대첩|양요|왜란|호란|전쟁|침입|침략)$','사건 > 전투'),(r'(봉기|민란|의거|항쟁|난)$','사건 > 봉기'),
 (r'(정변|반정|사화|환국|예송)$','사건 > 정변'),(r'(천도|점령|수복|함락|획득)$','사건'),   # 지명 + 사건 끝말: 그 구 전체가 사건 (2.2)(r'운동$','사건 > 운동'),(r'(회의|회담|공동회)$','사건 > 회담'),
 (r'(조약|협정|각서|장정|조규|의정서|늑약)$','제도 > 조약'),(r'개정 헌법$','제도 > 헌법'),(r'선거$','사건'),
 (r'(법|령|규칙)$','제도 > 법령'),(r'(신문|일보|주보|순보|학보)$','문화 > 기록 > 신문'),
 (r'(대전|대전통편|대전회통|속대전|경제육전)$','문화 > 기록 > 법전'),(r'(여지도|지도)$','문화 > 기록 > 지도'),(r'대장경$','문화 > 기록 > 불경'),(r'(사기|실록|유사|강목|사략)$','문화 > 기록 > 역사서'),(r'(탑|석탑|승탑|부도)$','문화 > 유산 > 탑'),
 (r'(불상|여래상|보살상|입상|좌상|사유상)$','문화 > 유산 > 불상'),(r'(순수비|정계비)$','문화 > 유산 > 비석'),
 (r'(궁|산성|읍성|행궁)$','문화 > 유산 > 건축'),(r'(통보|중보)$','문화 > 유산 > 화폐'),(r'(교|사상)$','문화 > 사상'),
 (r'(군|부대|의군부|의병|별초)$','단체 > 군사조직'),(r'(회|단|당|협회|총회|연맹|동맹|사)$','단체 > 기관'),
 (r'(청|부|서|원|감|국|방|창|고|위|소)$','제도 > 기구')]

# 시대축: timetable.json 이 분류를 정한다. 왕은 분류를 `인물 > 왕` 하나로 두고,
# 날짜·순서는 timetable 이 이름으로 조회한다 (PROJECT.md 4.4).
AX={}
for e in json.load(open('hardcodes/timetable.json',encoding='utf-8')):
    AX.setdefault(e['epic'],'시대')
    for g in e.get('group',[]):
        for sb in g.get('sub',[]): AX.setdefault(sb['name'],'단체 > 국가')   # 하위 국가(금관가야·대가야): 상위(가야) 답과 일치로 본다 (PROJECT.md 2.4)
    for g in e.get('group',[]):
        it=g.get('item')
        for pd in g.get('period',[]):
            ag=pd.get('age')
            if ag:
                AX.setdefault(ag,'시대'); AX.setdefault(f'{it} {ag}'.strip(),'시대')
            for kk in pd.get('list',[]):
                nm=kk.get('name')
                if not nm: continue
                cl='시대 > 정권' if nm.endswith('정부') else '인물 > 왕'
                AX.setdefault(f'{it} {nm}'.strip(),cl)
                if ag: AX.setdefault(f'{it} {ag} {nm}'.strip(),cl)
                for al in kk.get('alias',[]):
                    AX.setdefault(f'{it} {al}'.strip(),cl)

ACTW=[w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#')]  # 행위어는 hardcodes/actions.txt 하나에서 읽는다

rows=[];agg=collections.Counter()
for k in U2:
    if k in KFIX: cl,how=KFIX[k],'K 판정'   # AI 판정도 사람 판정 자리로 다룬다 — 표시만 아래에서 가른다
    elif k in AX: cl,how=AX[k],'시대축'
    # 선사시대 문항의 제시 키워드(주먹도끼 등)는 분류를 받지 않는다 — 선사 카드는 `어느 시대인가` 하나뿐이다 (PROJECT.md 2.4)
    elif inh.get(k): cl,how=inh[k],'승계'
    elif votes.get(k): cl,how=max(votes[k].items(),key=lambda x:x[1])[0],'역추적'
    else:
        cl=''
        for rx,x in R:
            if re.search(rx,k): cl=x; break
        if not cl:
            # `명사 + 행위` 인데 명사가 홀로 쓰인 적이 없어 분해되지 않은 구.
            # 명사 쪽에 규칙을 걸어 분류를 따른다 (PROJECT.md 2.2 — 분해 가능한 구는 명사의 분류를 따른다)
            m2=re.search(r'^(.*?)\s('+'|'.join(sorted(ACTW,key=len,reverse=True))+r')$',k)
            if m2:
                for rx,x in R:
                    if re.search(rx,m2.group(1)): cl=x; break
        if cl: how='자동'
        elif len(k.split())>=3 or re.search(r'(으로|에서|하는|된|한|의)\s',k): cl,how='고유키워드','서술구'
        else: cl,how='','미정'
    # 거친 값이 이겼더라도 이름 규칙이 **같은 줄기의 더 깊은 값**을 주면 그쪽을 쓴다.
    # `다보탑` 이 `문화 > 유산` 에 머물지 않고 `문화 > 유산 > 탑` 으로 내려간다.
    # K 판정과 시대축은 사람이 정한 것이므로 건드리지 않는다.
    if cl and how in ('승계','역추적'):
        for rx,x in R:
            if re.search(rx,k):
                if x.startswith(cl+' > '): cl,how=x,how+'+세분'
                break
    if cl.startswith('설명'): cl='고유키워드'   # 설명 분류는 없앴다 — 옛 카드 DB 승계값이 남아 있으면 고유키워드로
    agg[how]+=1; rows.append((k,cl,how))
def _walk(t,parent=None):
    """categories.json 의 트리를 펼친다. 하위가 없으면 이름(문자열), 있으면 {이름: [하위]} 다."""
    items=t.items() if isinstance(t,dict) else [(x,[]) if isinstance(x,str) else next(iter(x.items())) for x in t]
    for k,v in items:
        p=f'{parent} > {k}' if parent else k
        yield (p,parent)
        yield from _walk(v,p)
# json type 과 맞춰 본다. 문항마다 높이가 다른 분류가 붙어도 한 줄기 위에 있으면 가장 깊은 것을 쓴다.
# 줄기가 갈리면 충돌이다 — 값은 그대로 두고 목록으로 뺀다 (analysis/_scratch/category-conflicts.tsv).
def _chain(tags):
    t=sorted(tags,key=lambda x:x.count(' > '))
    return all(t[j]==t[i] or t[j].startswith(t[i]+' > ') for i in range(len(t)) for j in range(i+1,len(t)))
CONF=[]
for i,(k,cl,how) in enumerate(rows):
    tv=set(TVOTE.get(k,{}))
    if not tv: continue
    tags=tv|({cl} if cl and cl!='고유키워드' else set())
    if _chain(tags):
        deep=max(tags,key=lambda x:x.count(' > '))
        if deep!=cl: rows[i]=(k,deep,how+'+type' if cl else 'type')
    elif how in ('K 판정','시대축') or not _chain(tv):
        CONF.append((k,cl,how,sorted(tv)))          # 사람이 정한 값과 갈리거나, type 끼리 갈린다
    else:
        deep=max(tv,key=lambda x:x.count(' > ')); rows[i]=(k,deep,'type')   # 기계가 정한 값보다 type 을 따른다
with open(S+'category-conflicts.tsv','w',encoding='utf-8') as f:
    f.write('키워드\t목록표 분류\t출처\tjson type\n')
    for k,cl,how,tv in CONF: f.write(f"{k}\t{cl}\t{how}\t{' / '.join(tv)}\n")
# `명사 + 행위` 구는 명사의 분류를 따른다 (PROJECT.md 2.2). 명사가 아직 단독으로 쓰이지 않아
# 쪼개지지 않은 구도 같다. 명사의 분류는 K 판정이나 이 표에서 정해진 값을 쓴다. 구 자체가 K 판정이면 건드리지 않는다.
_cls={k:cl for k,cl,how in rows}
_pat=re.compile(r'^(.*?)\s('+'|'.join(sorted(ACTW,key=len,reverse=True))+r')$')
for i,(k,cl,how) in enumerate(rows):
    if how=='K 판정': continue
    m=_pat.match(k)
    if not m: continue
    if re.search(r'(천도|점령|수복|함락|획득|전투|대첩)$',k): continue   # 분해 불가 끝말 — 명사의 분류를 따르지 않는다
    ncl=KFIX.get(m.group(1)) or _cls.get(m.group(1))
    if ncl and ncl!=cl: rows[i]=(k,ncl,'명사 따름')
# json 기준 분류가 먼저다 (K 11-16): 줄의 @분류 꼬리, 없으면 문항 type. 판정표(kfix)·승계는 json 에 분류가 없는 이름에만 쓴다. 시대축은 그대로
import json_category as JC
JCAT=JC.derive(split); JSPLIT=[]
for i,(k,cl,how) in enumerate(rows):
    if how=='시대축' or k not in JCAT: continue
    c,split_=JCAT[k]
    if split_: JSPLIT.append(k)
    rows[i]=(k,c,'json 갈림' if split_ else 'json')
agg=collections.Counter(how for k,cl,how in rows)
# 분류는 오답 풀을 뽑기 위한 것이라 **정답으로 쓰이는 키워드에만** 필요하다.
# 제시로만 쓰이는 키워드는 같은 목록에 이름은 두되 분류를 비운다 (사람이 판정한 값과 시대축은 남긴다).
ANS={split.get(a,a) for a in list(D['ar'])+list(D.get('ae',{}))+list(D.get('mid',{}))}
for i,(k,cl,how) in enumerate(rows):
    if k not in ANS and how not in ('K 판정','시대축'): rows[i]=(k,'','제시만')
_miss=[k for k,cl,how in rows if k in ANS and not cl]
if _miss:
    print('분류가 없는 정답 키워드:',_miss[:20]); raise SystemExit(1)
agg=collections.Counter(how for k,cl,how in rows)
def _norm(p):
    """뿌리 `고유키워드 >` 는 생략한다. 고유키워드 자체는 그대로."""
    return p[len('고유키워드 > '):] if p.startswith('고유키워드 > ') else p
TREE={_norm(p) for p,_ in _walk(json.load(open('hardcodes/categories.json',encoding='utf-8'))['트리'])}|{_norm(p) for p,_ in _walk({k:v for k,v in json.load(open('hardcodes/categories.json',encoding='utf-8'))['시대값'].items() if k!='안내'})}   # 시대값: 분류는 아니지만 시기 카드 정답 표시로 남긴다
bad=[(k,cl) for k,cl,how in rows if cl and cl not in TREE]
badR=[x for rx,x in R if x not in TREE]
if bad or badR:
    print('트리에 없는 분류:',bad[:10],'규칙:',badR); raise SystemExit(1)
with open('analysis/keyword-registry-draft.tsv','w',encoding='utf-8') as f:
    f.write('키워드\t분류\t출처\t정답\n')
    # 구분: 정답 = 카드로 맞히는 키워드(` - ` 오른쪽, `>` 오른쪽). 오답풀 = `[]` 줄 오른쪽에만 나오는 이름(학습 제외, 분류만 단다). 빈칸 = 제시로만
    LRN={split.get(a,a) for a in list(D['ar'])+list(D.get('mid',{}))}
    for k,cl,how in rows:
        if how=='K 판정' and KWHO.get(k)=='AI': how='AI 판정 (K 확인 필요)'
        f.write(f'{k}\t{cl}\t{how}\t{"정답" if k in LRN else ("오답풀" if k in ANS else "")}\n')
with open('analysis/split-applied.tsv','w',encoding='utf-8') as f:
    f.write('원래 키워드\t대표 키워드\t행위\n')
    for k,n in sorted(split.items()): f.write(f'{k}\t{n}\t{k[len(n):].strip()}\n')
print(len(rows),dict(agg)); print('json type 과 줄기가 갈리는 키워드:',len(CONF))
print('미정:',', '.join(k for k,cl,how in rows if how=='미정'))
print('json 분류가 문항마다 갈린 이름 (가장 많이 쓰인 것):',len(JSPLIT),JSPLIT[:30])
byc=collections.Counter(cl for k,cl,how in rows if cl)
print(); [print(f'{v:>5} {k}') for k,v in byc.most_common(40)]
