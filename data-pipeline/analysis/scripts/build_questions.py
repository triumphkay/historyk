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
def gen_2(c,a,country):
    F=c['front_a']; W=time_word(a['name']); k=KIND.get(a['name']); X=(country+'의 ') if country else ''
    if k=='PRE': return f"{j_eun(F)} 어느 시대의 것인가?"
    if k=='TOP' and W=='나라': return f"{j_eun(F)} 어느 나라의 일인가?"
    if c['ask']=='주체' and c['act'] in TRANS: return f"{j_eul(c['keyword'])} {c['act']}한 {X}{j_eun(W)}?"
    if c['ask']=='주체': return f"{F}: 이 일을 한 {X}{j_eun(W)}?"
    if c['ask']=='관련': return f"{j_wa(F)} 관련된 {X}{j_eun(W)}?"
    return f"{j_eun(F)} {X}어느 {W} 때의 일인가?"
def gen_1(c):
    F=c['front_a']; N=noun_of(c['category'])
    if c['category'] and c['category'].startswith('고유키워드'): N='것'
    cd=c['cond']
    if cd=='관련':
        if c['sources'] and all(s['how']=='2단 A' for s in c['sources']): return f"다음에 해당하는 {j_eun(N)}? — {F}"
        return f"{j_wa(F)} 관련된 {j_eun(N)}?"
    if cd=='주체': return f"{j_eul(c['keyword'])} {c['act']}한 {j_eun(N)}?" if c['act'] in TRANS else f"{F}: 이 일을 한 {j_eun(N)}?"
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
def old_q(c,a):
    for o in OLD.get(c['card_id'],[]):
        q=o['question']; f=OLDOK.get(o['old_cond'].split('/')[0])
        if '모두 고르면' in q or not f or not f(c): continue
        if DATE.sub('',o['old_answer']).strip() not in a['accept']: continue
        if nz(c['keyword']) not in nz(q) and nz(o['old_keyword']) not in nz(q): continue
        return q
    return None
OUT={}; R=collections.Counter(); multi=[]
for c in cards:
    tops={TOPOF.get(a['name']) for a in c['answers']}
    both=c['form']=='2형' and len(c['answers'])>1 and len(tops)>1 and None not in tops
    if both: multi.append(c)
    e=OUT[c['card_id']]={}
    for a in c['answers']:
        q=None if both or len(c['answers'])>1 else old_q(c,a)
        if q: e[a['name']]=dict(question=q,source='옛 문구'); R['옛 문구']+=1; continue
        q=gen_2(c,a,TOPOF.get(a['name']) if both else None) if c['form']=='2형' else gen_1(c)
        e[a['name']]=dict(question=q,source='생성'+(' (기준 나라)' if both else '')); R['생성']+=1
NAMECAT={c['image']:c['category'] for c in icards if c['ask']=='이름'}
for c in icards:
    N=noun_of(NAMECAT.get(c['image']) or '문화 > 유산'); e=OUT[c['card_id']]={}
    for nm in c['answers']:
        if c['ask']=='이름': q=f"이 {N}의 이름은?"
        elif c['ask']=='국가': q=f"이 {j_eun(N)} 어느 나라의 것인가?"
        elif c['ask']=='시대': q=f"이 {j_eun(N)} 어느 {time_word(nm)} 때의 것인가?"
        elif c['ask']=='인물': q='이 그림을 그린 사람은?' if N=='그림' else f"이 {j_wa(N)} 관련된 인물은?"
        else: q=f"이 {j_wa(N)} 관련된 것은?"
        e[nm]=dict(question=q,source='생성 (이미지)'); R['이미지']+=1
json.dump(dict(built=__import__('datetime').date.today().isoformat(),note='D-9 질문 문구. card_id → 정답 → {question, source}. source: 옛 문구(K 확인 완료 C-3) / 생성 / 생성 (기준 나라) / 생성 (이미지)',cards=OUT),
    open('output/questions.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open('analysis/_scratch/questions.tsv','w',encoding='utf-8') as w:
    w.write('card_id\t형\t조건\task\t제시\t정답\t질문\t출처\n')
    for c in cards:
        for a in c['answers']:
            x=OUT[c['card_id']][a['name']]; w.write('\t'.join([c['card_id'],c['form'],c['cond'],c['ask'],c['front_a'],a['display'],x['question'],x['source']])+'\n')
lines=[f"질문: {dict(R)}",f"기준 나라를 넣은 양쪽 당사자 카드 {len(multi)}장 (D-11)"]+[f"  {c['front_a']} → "+', '.join(a['display']+'('+str(len(a['sources']))+'문항)' for a in c['answers']) for c in multi]
open('analysis/_scratch/questions-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
