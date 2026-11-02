import json,re,collections,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
S='analysis/_scratch/'
os.makedirs(S,exist_ok=True)
M=json.load(open(S+'m.json')); U2=M['U2']; split=M['split']; votes=M['votes']; inh=M['inh']
D=json.load(open(S+'u.json')); pre=set(D['pre'])
KFIX=dict(l.rstrip('\n').split('\t') for l in open('analysis/scripts/kfix.tsv',encoding='utf-8') if l.strip())
ERA=r'^(고구려|백제|신라|가야|발해|고려|조선|대한제국|일제강점기|대한민국|미군정기|후백제|후고구려|통일신라|고조선|부여|옥저|동예|삼한|대가야|금관가야|탐라|원삼국)'
R=[(r'^(구석기|신석기|청동기|철기)$','선사시대'),(ERA+r'.*정부$','시대 > 정권'),(r'^미군정기?$','시대 > 정권'),
 (ERA+r'.*(왕|마립간|여왕)$','인물 > 왕'),(ERA+r'.*(섭정기|통치기|전기|후기|개항기|세도정치기|원간섭기|무신집권기)$','시대'),(ERA+r'$','단체 > 국가'),
 (r'(전투|대첩|양요|왜란|호란|전쟁|침입|침략)$','사건 > 전투'),(r'(봉기|민란|의거|항쟁|난)$','사건 > 봉기'),
 (r'(정변|반정|사화|환국|예송)$','사건 > 정변'),(r'운동$','사건 > 운동'),(r'(회의|회담|공동회)$','사건 > 회담'),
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

ACTW=['설치','설립','창설','축조','편찬','제정','시행','건립','개척','창립','결성','공포','발표','파견','체결','지급','주조','창간','반포','조직','저술','실시','폐지','혁파','해산','반환','개편','진압','수복','점령','함락','시해','천도','진출','축출','탈환','선포','게재','책봉','준설','도입','주도','발발','획득','확보','건의','기용','운영','추진','간행','유통','복속','병합','멸망','침입','개설','발급','개정','창건','제작','보급','중건','철폐','구성','교환','조판','정비','수립','조성','증설']

rows=[];agg=collections.Counter()
for k in U2:
    if k in KFIX: cl,how=KFIX[k],'K 판정'
    elif k in AX: cl,how=AX[k],'시대축'
    elif k in pre: cl,how='선사시대','선사시대 문항'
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
    agg[how]+=1; rows.append((k,cl,how))
def _walk(t,parent=None):
    """categories.json 의 중첩 트리를 (경로, 부모 경로) 로 펼친다. `질문` 은 이름이지 하위 분류가 아니다."""
    for k,v in t.items():
        if k=='질문': continue
        p=f'{parent} > {k}' if parent else k
        yield p,parent
        yield from _walk(v,p)
# `명사 + 행위` 구는 명사의 분류를 따른다 (PROJECT.md 2.2). 명사가 아직 단독으로 쓰이지 않아
# 쪼개지지 않은 구도 같다. 명사의 분류는 K 판정이나 이 표에서 정해진 값을 쓴다. 구 자체가 K 판정이면 건드리지 않는다.
_cls={k:cl for k,cl,how in rows}
_pat=re.compile(r'^(.*?)\s('+'|'.join(sorted(ACTW,key=len,reverse=True))+r')$')
for i,(k,cl,how) in enumerate(rows):
    if how=='K 판정': continue
    m=_pat.match(k)
    if not m: continue
    ncl=KFIX.get(m.group(1)) or _cls.get(m.group(1))
    if ncl and ncl!=cl: rows[i]=(k,ncl,'명사 따름')
agg=collections.Counter(how for k,cl,how in rows)
# 분류는 오답 풀을 뽑기 위한 것이라 **정답으로 쓰이는 키워드에만** 필요하다.
# 제시로만 쓰이는 키워드는 같은 목록에 이름은 두되 분류를 비운다 (사람이 판정한 값과 시대축은 남긴다).
ANS={split.get(a,a) for a in list(D['ar'])+list(D.get('ae',{}))}
for i,(k,cl,how) in enumerate(rows):
    if k not in ANS and how not in ('K 판정','시대축'): rows[i]=(k,'','제시만')
_miss=[k for k,cl,how in rows if k in ANS and not cl]
if _miss:
    print('분류가 없는 정답 키워드:',_miss[:20]); raise SystemExit(1)
agg=collections.Counter(how for k,cl,how in rows)
TREE={p for p,_ in _walk(json.load(open('hardcodes/categories.json',encoding='utf-8'))['트리'])}
bad=[(k,cl) for k,cl,how in rows if cl and cl not in TREE]
badR=[x for rx,x in R if x not in TREE]
if bad or badR:
    print('트리에 없는 분류:',bad[:10],'규칙:',badR); raise SystemExit(1)
with open('analysis/keyword-registry-draft.tsv','w',encoding='utf-8') as f:
    f.write('키워드\t분류\t출처\t정답\n')
    for k,cl,how in rows: f.write(f'{k}\t{cl}\t{how}\t{"정답" if k in ANS else ""}\n')
with open('analysis/split-applied.tsv','w',encoding='utf-8') as f:
    f.write('원래 키워드\t대표 키워드\t행위\n')
    for k,n in sorted(split.items()): f.write(f'{k}\t{n}\t{k[len(n):].strip()}\n')
print(len(rows),dict(agg))
print('미정:',', '.join(k for k,cl,how in rows if how=='미정'))
byc=collections.Counter(cl for k,cl,how in rows if cl)
print(); [print(f'{v:>5} {k}') for k,v in byc.most_common(40)]
