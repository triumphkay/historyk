# D-9 질문 문구 (PROJECT.md 5장). output/cards.json · image_cards.json → output/questions.json
#  카드 정답마다 질문 하나. 틀은 조건(1형)·ask(2형)가 고르고 이름은 분류(hardcodes/question-names.json)가 채운다.
#  옛 카드에서 K 가 '확인 완료' 한 문구(C-3)는 키워드·정답·종류가 맞으면 그대로 쓴다 (source '옛 문구').
#  정답이 여러 나라에 걸친 카드(양쪽 당사자, D-11)는 질문에 기준 나라를 넣는다 — 정답마다 따로.
#  보고: analysis/_scratch/questions-report.txt
import json,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
cards=json.load(open('output/cards.json',encoding='utf-8'))['cards']
icards=json.load(open('output/image_cards.json',encoding='utf-8'))['cards']
QN=json.load(open('hardcodes/question-names.json',encoding='utf-8'))
TRANS=set(QN['목적어로 받는 행위'])
REG={}
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: REG[p[0]]=p[1]
ACTW={w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#')}
_dj='output/distractors.json'   # build_all 에서 build_distractors 다음에 돈다 — 보기 이름으로 질문 끝말을 고른다 (K 11-18)
DIST=json.load(open(_dj,encoding='utf-8'))['cards'] if os.path.exists(_dj) else {}
TT=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
KIND={}; TOPOF={}
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']
        if ep.get('epic')=='선사시대': KIND[X]='PRE'; continue
        KIND[X]='TOP'; TOPOF[X]=X
        for s in (g.get('sub') or []):
            nm=s['name'] if isinstance(s,dict) else s; KIND[nm]='TOP'; TOPOF[nm]=X
        for per in (g.get('period') or []):
            A=per.get('age','')
            if A: KIND[f'{X} {A}']='AGE'; TOPOF[f'{X} {A}']=X
            for k in per.get('list',[]): KIND[f"{X} {k['name']}"]='RULER'; TOPOF[f"{X} {k['name']}"]=X
def has_batchim(w):
    w=re.sub(r'[\s\)\]』」"\'·]+$','',w)
    if not w: return False
    ch=w[-1]
    if '가'<=ch<='힣': return (ord(ch)-0xAC00)%28!=0
    if ch.isdigit(): return ch in '013678'
    if ch.isalpha(): return ch.lower() in 'lmnr'
    return False
def J(w,a,b): return w+(a if has_batchim(w) else b)            # 은/는 · 을/를 · 와/과
def j_eun(w): return J(w,'은','는')
def j_eul(w): return J(w,'을','를')
def j_wa(w): return J(w,'과','와')
def j_ga(w): return J(w,'이','가')
HO=set(QN.get('호',[])); PAINT=set(QN.get('그림',[]))   # K 12-07
PERSONX=set(QN.get('등록 밖 인물',[]))|{'스티븐스 외교 고문'}
def is_person(n): return (REG.get(n) or '').startswith('인물') or n in PERSONX or (KIND.get(n)=='RULER' and not n.endswith('정부'))
ADV={'최초':'최초로','처음':'처음'}
PASSIVE={'전사','처벌','유폐'}   # 사람이 당한 일 — `~이 ~한` 꼴로 쓰지 않는다
PASSIVE_OK=TRANS-{'주도'}   # K 11-30: 시기 카드를 `X는 어느 시기에 ~되었는가?` 로 — `주도되었는가` 는 어색해 뺀다
def person_act(c):
    """K 11-18 (4-1): 사람 + 행위 → (사람, 앞말, 행위). `일연 편찬` → ('일연','','편찬') · `조광조 폐지 건의` → ('조광조','폐지를 ','건의') · `주세붕 최초 설립` → ('주세붕','최초로 ','설립')"""
    if c['act']:
        return (c['keyword'],'',c['act']) if is_person(c['keyword']) and c['act'] not in PASSIVE else None
    t=c['keyword'].split(' ')
    for i in (2,1):
        P=' '.join(t[:i]); rest=t[i:]
        if len(t)>i and is_person(P):
            act=rest[-1]; mid=rest[:-1]
            if act in PASSIVE or not (act in ACTW or act in TRANS): return None
            if not mid: return P,'',act
            if len(mid)==1 and mid[0] in ADV: return P,ADV[mid[0]]+' ',act
            if len(mid)==1 and mid[0] in ACTW: return P,j_eul(mid[0])+' ',act
            return None
    return None
REL=re.compile(r'^(.+)의 (손자|아들|딸|스승|제자|전신|후신|동생|아버지|어머니|왕비)$')   # K 11-18 (4-3): 관계로 정답을 가리키는 제시 — `개로왕의 손자는?`
REL2=re.compile(r'^(아버지|어머니|스승|아들) (.+)$')   # `아버지 사도세자` → `아버지가 사도세자인 왕은?`
LOC=('에서','으로','로','때','후')   # `김원봉이 우한에서 결성` · `조선 세조 때 축조` — 앞말이 붙은 서술구 (K 11-18)
def desc_verb(F):
    t=F.split(' ')
    if len(t)<3 or t[-1] not in TRANS: return None
    if t[-2]=='계기': return f"{j_eul(' '.join(t[:-2]))} 계기로 {t[-1]}한"
    if t[-2].endswith(LOC) or t[0].endswith(('이','가')) and is_person(t[0][:-1]): return f"{F}한"
    return None
def noun_of(cat):
    p=cat or ''
    while p:
        if p in QN['분류']: return QN['분류'][p]
        p=p.rsplit(' > ',1)[0] if ' > ' in p else ''
    return '것'
def time_word(n):
    k=KIND.get(n)
    if n in QN['시대값']: return QN['시대값'][n]
    if k=='RULER' and n.endswith('정부'): return QN['시대값']['정부']
    return QN['시대값'].get(k or '', '시기')
def verb_of(c):
    """`12목 설치` → ('12목','설치'). 행위 칸이 비어도 키워드가 두 어절이고 끝 어절이 목적어를 받는 행위면 같은 꼴로 쓴다 (`감은사 건립`)."""
    if c['act'] in TRANS: return (None if is_person(c['keyword']) else (c['keyword'],c['act']))
    t=c['keyword'].split(' ')
    if not c['act'] and len(t)>=2 and t[-1] in TRANS:   # K 11-18 (4-2): 여러 어절도 — `고구려 율령 반포` → 고구려 율령을 반포한
        head=t[:-1]
        if is_person(head[0]) or is_person(' '.join(head[:2])): return None   # 사람이 앞이면 목적어가 아니다 (person_act)
        if any(' ' in x for x in ' '.join(head).split('·')[:-1]): return None   # `관료전 지급·녹읍 폐지` — 구와 구를 이은 것은 한 행위로 읽을 수 없다
        if head[-1] in ADV: return (' '.join(head[:-1]),ADV[head[-1]]+' '+t[-1]) if len(head)>1 else None   # `비변사 처음 설치` → 비변사를 처음 설치한
        return ' '.join(head),t[-1]
    return None
def gen_2(c,a,country):
    F=c['front_a']; W=time_word(a['name']); k=KIND.get(a['name']); X=(country+'의 ') if country else ''
    if k=='PRE': return f"{j_eun(F)} 어느 시대의 것인가?"
    if k=='TOP' and W=='나라': return f"{j_eun(F)} 어느 나라의 일인가?"
    v=verb_of(c)
    if c['ask']=='주체' and v and W in ('왕','정부'): return f"{j_eul(v[0])} {v[1]}한 {X}{j_eun(W)}?"
    if c['ask']=='관련' and REL.match(F): return f"{j_eun(F)}?"
    if c['ask']=='관련' and REL2.match(F): m=REL2.match(F); return f"{j_ga(m.group(1))} {m.group(2)}인 {X}{j_eun(W)}?"
    if c['ask']=='관련' and W in ('왕','정부'): return f"{j_wa(F)} 관련된 {X}{j_eun(W)}?"
    if W=='시기' and v and v[1].split(' ')[-1] in PASSIVE_OK: return f"{j_eun(v[0])} 어느 시기에 {v[1]}되었는가?"   # K 11-30: `호포제는 어느 시기에 시행되었는가?`
    if W=='시기': return f"{j_eun(F)} 어느 시기의 일인가?"
    return f"{j_eun(F)} {X}어느 {W} 때의 일인가?"   # 주체인데 동사 꼴을 만들 수 없으면 이 틀 (옛 확인 문구 `사비 천도는 어느 왕 때의 일인가?` 와 같다)
DESC_END=set(QN['서술구 끝말'])
ENDW=(('사화',),'사화'),(('전투','대첩'),'전투'),(('난',),'난')
def noun_1(c):
    """질문 끝말 (K 11-18): 사건 > 운동 이고 정답이 `~운동` → 운동. 다른 사건은 정답과 보기가 모두 같은 끝말(난·사화·전투/대첩)이면 그 말, 아니면 사건"""
    cat=c['category'] or ''
    if cat.startswith('고유키워드'): return '것'
    if cat=='사건 > 운동' and all(a['name'].endswith('운동') for a in c['answers']): return '운동'   # 정답이 `~운동` 일 때만 (전태일 분신 사건·을밀대 고공농성은 사건)
    if cat.startswith('사건'):
        nm=[a['name'] for a in c['answers']]+[o['name'] for a in c['answers'] for o in DIST.get(c['card_id'],{}).get('answers',{}).get(a['name'],{}).get('options',[])]
        for ends,w in ENDW:
            if all(x.endswith(ends) for x in nm): return w
    return noun_of(cat)
def gen_1(c):
    F=c['front_a']; N=noun_1(c)
    cd=c['cond']
    pa=person_act(c) if cd in ('관련','주체','대상') and not any(is_person(a['name']) for a in c['answers']) else None
    if pa: return f"{j_ga(pa[0])} {pa[1]}{pa[2]}한 {j_eun(N)}?"   # K 11-18 (4-1): `일연이 편찬한 역사서는?`
    if cd=='관련' and (REL.match(F)): return f"{j_eun(F)}?"   # K 11-18 (4-3)
    if cd=='관련' and all(is_person(x['name']) for x in c['answers']):
        if F in HO: return f"{F}{'이' if has_batchim(F) else ''}라고 불린 인물은?"   # K 12-07: 호(號) — `추사라고 불린 인물은?`
        if F in PAINT or REG.get(F,'').startswith('문화 > 유산 > 그림'): return f"{j_eul(F)} 그린 인물은?"   # K 12-07: `영통동구도를 그린 인물은?`
    dv=desc_verb(F) if cd=='관련' else None
    if dv: return f"{dv} {j_eun(N)}?"   # `김원봉이 우한에서 결성한 군사 조직은?`
    if cd=='관련':
        # 2단 A 는 대개 이름·단서다(`송상현 → 동래성 전투`). 정답을 풀어 쓴 서술구일 때만 `다음에 해당하는` 으로 묻는다 — 끝말이 종류 이름인 것 (`조선과 청 사이 경계 비석` → 백두산정계비)
        if c['sources'] and all(s['how']=='2단 A' for s in c['sources']) and F.split(' ')[-1] in DESC_END and len(F.split(' '))>=2: return f"다음에 해당하는 {j_eun(N)}? — {F}"
        return f"{j_wa(F)} 관련된 {j_eun(N)}?"
    if cd=='주체':
        v=verb_of(c)
        return f"{j_eul(v[0])} {v[1]}한 {j_eun(N)}?" if v else f"{j_wa(F)} 관련된 {j_eun(N)}?"   # 동사 꼴이 안 되면 관련 틀 (주체는 관련의 세부)
    if cd=='대상': return f"{F}의 대상이 된 {j_eun(N)}?"
    if cd=='상대': return f"{F}의 상대 {j_eun(N)}?"
    if cd=='배경': return f"{F}의 배경이 된 {j_eun(N)}?"
    if cd=='영향': return f"{F}의 영향으로 일어난 {j_eun(N)}?"
    return f"{j_wa(F)} 관련된 {j_eun(N)}?"
# 옛 문구 (C-3, K 확인 완료만)
DATE=re.compile(r'\s*(-\d{1,4}|\d{3,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
OLDOK={'해당 시대':lambda c:c['form']=='2형','실시한 국왕':lambda c:c['form']=='2형',
 '해당 국가':lambda c:c['form']=='1형' and (c['category'] or '').startswith('단체 > 국가'),
 '관련 지역':lambda c:(c['category'] or '').startswith('지역'),'소속 단체':lambda c:(c['category'] or '').startswith('단체'),
 '설립 주체':lambda c:(c['category'] or '').startswith('단체'),'체결 조약':lambda c:(c['category'] or '').startswith('제도 > 조약'),
 '종교':lambda c:(c['category'] or '') in ('문화 > 종교','문화 > 사상'),'신분':lambda c:(c['category'] or '').startswith('단체 > 신분'),
 '문화유산':lambda c:(c['category'] or '').startswith('문화 > 유산'),'해당 제도':lambda c:(c['category'] or '').startswith('제도'),
 '주도':lambda c:(c['category'] or '').startswith('인물'),'촉발':lambda c:c['cond'] in ('배경','영향'),
 '대립 상대':lambda c:c['cond']=='상대','상대 국가':lambda c:c['cond']=='상대'}
OLD=collections.defaultdict(list)
for cid,v in json.load(open('analysis/c3-carry.json',encoding='utf-8'))['cards'].items():
    for o in v['old']:
        if o['review_status']=='확인 완료' and o.get('question'): OLD[cid].append(o)
nz=lambda s:re.sub(r'\s+','',s)
OLD_DROP=collections.Counter()
OLD_NO={   # 눈으로 보고 뺀 것 (11-16) — (제시, 정답): 사유
 ('흑창 개편','의창'):'`흑창을 개편한 기구는?` — 개편한 주체로 읽힌다',
 ('향토 예비군','대한민국 박정희 정부'):'`향토 예비군의 날이 생긴 것은` — 카드와 다른 사실',
 ('박문국','개화 정책'):'`박문국·한성순보는 어느 개혁의 내용인가?` — 다른 키워드가 섞였고 보기(제도)와 묻는 말(개혁)이 다르다',
 ('통리기무아문 설치','개화 정책'):'`통리기무아문 설치 배경은 어느 개혁의 내용인가?` — 묻는 말이 어긋난다',
 ('거란 적대','고려 태조'):'`거란 적대는 어느 왕 때의 것인가?` — 일인데 `것` 으로 묻는다',
}
def old_q(c,a):
    """옛 카드의 확인 완료 문구 가운데 **손질한 문구만** 쓴다 (11-16 재확인).
    옛 틀로 찍은 문구(`K: 이 활동을 한 …`·`K와 관련된 …은?`·`K는 어느 왕 때의 일인가?`)는 지금 생성기가 같은 꼴을 더 고르게 만들므로 새로 만든다.
    남기는 문구도 지금 카드와 맞아야 한다 — 제시 키워드(행위 포함)가 문구에 있고, 묻는 낱말이 정답의 종류와 맞아야 한다."""
    F=c['front_a']
    for o in OLD.get(c['card_id'],[]):
        q=o['question']; f=OLDOK.get(o['old_cond'].split('/')[0])
        def drop(why): OLD_DROP[why]+=1
        if '모두 고르면' in q or not f or not f(c): drop('종류 다름'); continue
        if DATE.sub('',o['old_answer']).strip()!=a['name'] or a['display']!=a['name']: drop('정답 바뀜'); continue   # 정답이 그대로인 카드만 (합친 값·상위 시대에서 내려온 정답은 새로 만든다)
        if (F,a['name']) in OLD_NO: drop('눈으로 뺌'); continue
        # 옛 틀
        if ': ' in q: drop('옛 틀 (K: …)'); continue
        m=re.match(r'^(.+?)(와|과) 관련된 (\S+( \S+)?)(은|는)\?$',q)
        if m and len(m.group(1))<=len(F)+8: drop('옛 틀 (관련된 …은?)'); continue
        if re.match(r'^(.+?)(은|는) 어느 (왕|정부|시기|시대|나라)( 때)?의 일인가\?$',q): drop('옛 틀 (어느 … 일인가)'); continue
        # 지금 카드와 맞는가
        if not (nz(F) in nz(q) or (c['act'] and nz(c['keyword']) in nz(q) and c['act'] in q)): drop('키워드·행위가 문구와 다름'); continue
        if '언제인가' in q or '어떤 사건 중에' in q: drop('묻는 말이 흐림'); continue
        k=KIND.get(a['name']); gov=a['name'].endswith('정부')
        if c['form']=='2형' and (('정부' in q.replace('대한민국 정부','정부') and not gov) or (('왕은?' in q or '어느 왕' in q or '황제는?' in q) and (k!='RULER' or gov)) or ('시기' in q and k=='RULER')): drop('묻는 낱말이 정답 종류와 다름'); continue
        return q
    return None
OUT={}; R=collections.Counter(); multi=[]
for c in cards:
    tops={TOPOF.get(a['name']) for a in c['answers']}
    both=c['form']=='2형' and len(c['answers'])>1 and len(tops)>1 and None not in tops
    if both: multi.append(c)
    e=OUT[c['card_id']]={}
    if c.get('multi'):   # 복수 정답 카드: 질문 하나, 정답을 모두 고른다 (PROJECT.md 5.1, K 11-17)
        q=(gen_2(c,c['answers'][0],None) if c['form']=='2형' else gen_1(c))+' (모두 고르시오)'
        for a in c['answers']: e[a['name']]=dict(question=q,source='생성 (복수 정답)',asked=True)
        R['생성 (복수 정답)']+=1; continue
    # 양쪽 당사자 카드는 기출에 많이 나온 쪽만 묻는다 (K 11-16, D-11). 다른 쪽은 asked=False — 문제로 내지 않고 답 확인에 덧붙인다
    major=max(c['answers'],key=lambda a:len(a['sources']))['name'] if both else None
    for a in c['answers']:
        q=None if both or len(c['answers'])>1 else old_q(c,a)
        if q: e[a['name']]=dict(question=q,source='옛 문구',asked=True); R['옛 문구']+=1; continue
        q=gen_2(c,a,TOPOF.get(a['name']) if both else None) if c['form']=='2형' else gen_1(c)
        e[a['name']]=dict(question=q,source='생성'+(' (기준 나라)' if both else ''),asked=(not both or a['name']==major)); R['생성']+=1
NAMECAT={c['image']:c['category'] for c in icards if c['ask']=='이름'}
for c in icards:
    N=noun_of(NAMECAT.get(c['image']) or '문화 > 유산'); e=OUT[c['card_id']]={}
    for nm in c['answers']:
        if c['ask']=='이름': q=f"이 {N}의 이름은?"
        elif c['ask']=='국가': q=f"이 {j_eun(N)} 어느 나라의 것인가?"
        elif c['ask']=='시대': q=f"이 {j_eun(N)} 어느 시기의 것인가?" if time_word(nm)=='시기' else f"이 {j_eun(N)} 어느 {time_word(nm)} 때의 것인가?"
        elif c['ask']=='인물': q='이 그림을 그린 사람은?' if N=='그림' else '이 작품을 제작한 인물은?'   # K 12-07: 이미지 인물 카드는 모두 작품(그림·글씨)이다
        else: q=f"이 {j_wa(N)} 관련된 것은?"
        e[nm]=dict(question=q,source='생성 (이미지)',asked=True); R['이미지']+=1
# 연도 문제 (K 11-16, 12-02): json 에서 연도가 필요해 줄 끝에 날짜를 적은 정답은 카드에서 연도만 묻는다 (year_only). 연만 있으면 `몇 년`, 월까지 있으면 `언제`(연·월)
def _dp(d):
    neg=d.startswith('-'); p=d.lstrip('-').split('-'); return (-int(p[0]) if neg else int(p[0])),(int(p[1]) if len(p)>1 else None)
# K 12-02: 흐름 묶음(순서 문제)의 단계에 딸린 카드는 연도를 묻지 않는다 — 앞뒤는 순서 문제로 배우고, 남은 카드(판정표 `주체`)는 누가 했는지만 묻는다
FLOWKW=set()
for _fl in json.load(open('hardcodes/keyword-groups.json',encoding='utf-8')).get('흐름 묶음',[]):
    for _st in _fl['단계']: FLOWKW|={_st['키워드'],*_st.get('같은 표기',[])}
for c in cards:
    for a in c['answers']:
        if not a['dates'] or c['keyword'] in FLOWKW or c['front_a'] in FLOWKW: continue
        y,m=_dp(a['dates'][0]); F=c['front_a']
        OUT[c['card_id']][a['name']]['year']=dict(question=f"{j_eun(F)} 언제의 일인가?" if m else f"{j_eun(F)} 몇 년의 일인가?",
            date=(f"{y}-{m:02d}" if m else str(y)),display=(f"기원전 {-y}년" if y<0 else f"{y}년")+(f" {m}월" if m else '')); R['연도 문제']+=1
        OUT[c['card_id']][a['name']]['year_only']=True   # K 12-02: 연도가 적힌 정답은 연도만 묻는다 — 왕·시기 질문(question)은 내지 않고 답 확인에 보인다
# K 검토 판정의 질문 문구 (G-2) — 덮어쓴다
RKEY={a['review_key']:(c['card_id'],a['name']) for c in cards for a in c['answers'] if a.get('review_key')}
RKEY.update({rk:(c['card_id'],nm) for c in icards for nm,rk in c.get('review_keys',{}).items()})
for rk,qq in QN.get('카드 질문',{}).items():   # K 11-18: 카드 하나의 질문을 K 가 정한 문구로 (question-names.json `카드 질문`)
    cid,nm=RKEY.get(rk,(None,None))
    if nm in OUT.get(cid,{}): OUT[cid][nm].update(question=qq,source='질문 표'); R['질문 표 (카드 질문)']+=1   # question-names.json 카드 질문 — AI 초안을 K 가 승인한 것도 있어 `K 지정` 이 아니다 (K 11-26)
for rk,qq in QN.get('연도 질문',{}).items():   # K 11-19: 카드 하나의 연도 문제 문구 (question-names.json `연도 질문`)
    cid,nm=RKEY.get(rk,(None,None))
    if OUT.get(cid,{}).get(nm,{}).get('year'): OUT[cid][nm]['year']['question']=qq; R['질문 표 (연도 질문)']+=1
for k,d in json.load(open('hardcodes/review-decisions.json',encoding='utf-8'))['판정'].items():
    cid,nm=RKEY.get(k) or k.partition('|')[::2]   # review_key(K 11-17) 또는 옛 키 card_id|정답
    if d.get('question') and nm in OUT.get(cid,{}): OUT[cid][nm].update(question=d['question'],source='K 지정'); R['K 지정']+=1
    if d.get('year_question') and OUT.get(cid,{}).get(nm,{}).get('year'): OUT[cid][nm]['year']['question']=d['year_question']
json.dump(dict(built=__import__('datetime').date.today().isoformat(),note='D-9 질문 문구. card_id → 정답 → {question, source}. source: 옛 문구(K 확인 완료 C-3) / 생성 / 생성 (기준 나라) / 생성 (이미지)',cards=OUT),
    open('output/questions.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open('analysis/_scratch/questions.tsv','w',encoding='utf-8') as w:
    w.write('card_id\t형\t조건\task\t제시\t정답\t질문\t출처\n')
    for c in cards:
        for a in c['answers']:
            x=OUT[c['card_id']][a['name']]; w.write('\t'.join([c['card_id'],c['form'],c['cond'],c['ask'],c['front_a'],a['display'],x['question'],x['source']])+'\n')
lines=[f"질문: {dict(R)}",f"옛 문구에서 쓰지 않은 것: {dict(OLD_DROP)}",f"양쪽 당사자 카드 {len(multi)}장 — 많이 나온 쪽만 묻는다 (D-11, K 11-16)"]+[f"  {c['front_a']} → "+', '.join(a['display']+'('+str(len(a['sources']))+'문항'+('' if OUT[c['card_id']][a['name']]['asked'] else ' · 묻지 않음')+')' for a in c['answers']) for c in multi]
open('analysis/_scratch/questions-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
