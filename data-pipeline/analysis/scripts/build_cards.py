# C-2 카드 생성 (CARDS.md 0장). json(sources/handchecked) → output/cards.json
#   1 자리 뽑기(assign_cond)  2 빼는 자리  3 대표·행위  4 R1  5 묶기  6 R2  7 2단(자리 단계로 이미 갈림)  8 분류·제외 목록  9 검사
# 참조용 표: analysis/_scratch/cards.tsv · 보고: analysis/_scratch/cards-report.txt
import json,glob,re,os,sys,hashlib,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
REG={}
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: REG[p[0]]=p[1]
SPLIT=AC.split
DATE=re.compile(r'\s*(-\d{1,4}|\d{3,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
START=['설치','설립','건립','시행','실시','반포','제정','조직','창설','결성','창립','공포','도입','개설','건설','축조','발행','간행','창간','편찬','저술','제작','작성','발표','조판','주조','창건']
# 시대 위아래 (R2) — timetable.json
TT=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
UP={}
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']; UP.setdefault(X,[])
        for s in (g.get('sub') or []): UP[s['name'] if isinstance(s,dict) else s]=[X]
        for per in (g.get('period') or []):
            A=per.get('age','')
            if A: UP[f'{X} {A}']=[X]
            for k in per.get('list',[]): UP[f"{X} {k['name']}"]=([f'{X} {A}'] if A else [])+[X]
def ancestors(n): return set(UP.get(n,[]))
# 시대 축 값의 종류 (K 11-13): 왕·정부(RULER) · 시대(AGE) · 국가(COUNTRY)
RULER=set(); AGE=set(); COUNTRY=set()
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']; COUNTRY.add(X)
        for s_ in (g.get('sub') or []): COUNTRY.add(s_['name'] if isinstance(s_,dict) else s_)
        for per in (g.get('period') or []):
            A=per.get('age','')
            if A: AGE.add(f'{X} {A}')
            for k in per.get('list',[]): RULER.add(f"{X} {k['name']}")
ERA_X={'대한제국','일제강점기','미군정기'}|{g['item'] for ep in TT if ep.get('epic')=='선사시대' for g in ep.get('group',[])}   # 국가가 아니라 시대인 맨 윗값 — 대한제국도 시기다 (K 10-19: 한능검에서 대한제국 정답은 1897~1910 시기를 묻는다)
TIMEVAL=RULER|AGE|ERA_X
def eff_cond(cond,nm):
    """왕·정부·시대가 정답이면 시기(2형)로 통일한다 — 그 왕이 직접 한 일이어도 (K 11-13). 질문 문구용으로 원래 조건은 ask 에 남긴다.
    국가가 정답인 관련·주체는 1형 그대로(소속을 묻는다). 대상(그 일을 당한 쪽)은 시대가 아니라 사람을 묻는 것이라 그대로."""
    return '시기' if cond in ('관련','주체') and nm in TIMEVAL else cond
# @분류 꼬리 → 분류 트리의 전체 경로 (`@왕` → `인물 > 왕`)
CPATH={}
def _walk(node,path):
    if isinstance(node,str): CPATH.setdefault(node,[]).append(' > '.join(path+[node])); return
    if isinstance(node,dict):
        for k,v in node.items():
            CPATH.setdefault(k,[]).append(' > '.join(path+[k]))
            for ch in v: _walk(ch,path+[k])
for top,v in json.load(open('hardcodes/categories.json',encoding='utf-8'))['트리'].items():   # 뿌리(고유키워드)는 경로에서 뺀다
    _walk(v,[])

report=collections.defaultdict(list)
def answers_of(s,isA,nexts):
    if isA: return [(nexts,None)]
    ans=s.rpartition(' - ')[2]
    out=[]
    for p in ans.split(','):
        p=p.strip()
        if not p: continue
        m=DATE.search(p); nm=DATE.sub('',p).strip(); nm=SPLIT.get(nm,(nm,))[0]
        d=None
        if m: d=m.group(1)+(('-'+m.group(2).zfill(2)) if m.group(2) else '')+(('-'+m.group(3).zfill(2)) if m.group(3) else '')
        out.append((nm,d))
    return out
def excerpt(s):
    left=s.rpartition(' - ')[0]
    m=re.search(r'^(.*?)\[([^\]]*)\]\s*$',left)
    return (m.group(1) if m else re.split(r'[:@]',left)[0]).strip()

# 1 자리
slots=[]
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        if q.get('type')=='수집 제외': continue
        for c,rel,how,cat in AC.assign(q):
            k,i,pi,j,kw,a,tail,isA=c
            s=str(q[k][i])
            body=re.search(r'\[([^\]]*)\]\s*$',s.rpartition(' - ')[0]); body=body.group(1) if body else s.rpartition(' - ')[0]
            seg=body.split(', ')[pi].split(' > ')[j]
            at=re.search(r'@([^:@\]]+)',seg)
            place='지문' if k=='passage-analyze' else f'선택지{i+1}'
            side='정답' if (k=='passage-analyze' or (q.get('form')!='보기형식' and i==q.get('answer',0)-1) or (q.get('form')=='보기형식' and (i+1) in (q.get('actual-answer') or []))) else '오답'
            slots.append(dict(rd=rd,no=q['number'],form=q.get('form'),k=k,i=i,pi=pi,j=j,kw=kw,cond=rel,how=how,isA=isA,
                answers=answers_of(s,isA,a),at=at.group(1).strip() if at else None,ex=excerpt(s),place=place,side=side,score=q.get('score')))
# 2 빼는 자리 — 순서형식의 시기 자리 중 다른 문항에 같은 (제시, 시기) 가 없는 것
other_sigi={(x['kw'],x['cond']) for x in slots if x['form']!='순서형식'}
order_only=[x for x in slots if x['form']=='순서형식' and x['cond']=='시기' and not x['isA'] and (x['kw'],'시기') not in other_sigi]
oo=set(map(id,order_only)); slots=[x for x in slots if id(x) not in oo]
# 3 대표·행위
for x in slots: x['rep'],x['act']=SPLIT.get(x['kw'],(x['kw'],''))
# 4 R1
acts=collections.defaultdict(set)
for x in slots:
    if x['act']:
        for nm,_ in x['answers']: acts[(x['rep'],nm)].add(x['act'])
r1=collections.Counter()
for x in slots:
    if x['act']: continue   # 2단 A 자리도 R1 을 탄다 (K 11-12: 군국기무처 → 1차 갑오개혁 이 군국기무처 설치 카드와 한 장)
    cand=set()
    for nm,_ in x['answers']: cand|=acts.get((x['rep'],nm),set())
    if not cand: continue
    if len(cand)==1: x['act']=next(iter(cand)); r1['하나']+=1
    else:
        st=[a for a in START if a in cand]
        if st: x['act']=st[0]; r1['시작 행위']+=1
        else: report['R1 행위 여럿 — 정하지 못함'].append(f"{x['rd']}-{x['no']} {x['kw']} → {[n for n,_ in x['answers']]} 후보 {sorted(cand)}")
# 4b 흐름 묶음의 단계는 시기 카드를 만들지 않는다 — 유형 3(순서)으로 배운다 (PROJECT.md 4.4, K 11-09)
#    단계 키워드와 `같은 표기` 가 R1 뒤에 이루는 카드(대표·행위)와 같은 카드의 시기 자리를 모두 뺀다 (보은 집회 개최·전주 화약 체결 등)
FLOW=set()
for fl in json.load(open('hardcodes/keyword-groups.json',encoding='utf-8')).get('흐름 묶음',[]):
    for st in fl['단계']: FLOW|={st['키워드'],*st.get('같은 표기',[])}
FKEY={(x['rep'],x['act']) for x in slots if x['kw'] in FLOW}
# K 11-30: 단, json 에 연도가 적힌 자리는 남긴다 — 흐름은 순서 문제로, 연도는 연도 질문으로 배운다
flow_only=[x for x in slots if x['cond']=='시기' and not x['isA'] and (x['rep'],x['act']) in FKEY and not any(d for _,d in x['answers'])]
fo=set(map(id,flow_only)); slots=[x for x in slots if id(x) not in fo]
# 5 묶기 — 신원은 대표|행위|조건|정답 분류 (시기 카드는 분류 없음). 분류가 다르면 다른 질문이다 (PROJECT.md 2.4 "분류로 가른다")
def catof(x,nm):
    if x['cond']=='시기': return ''
    if x['at']:
        ps=CPATH.get(x['at'],[])
        if len(ps)==1:
            r=REG.get(nm,'')
            return r if r.startswith(ps[0]+' > ') else ps[0]   # 한 줄기 위면 가장 깊은 것 (categories.json 안내)
        report['@분류를 트리에서 하나로 못 찾음'].append(f"{x['rd']}-{x['no']} @{x['at']} {ps}"); return '@'+x['at']
    return REG.get(nm,'')
cards={}
for x in slots:
    src=dict(exam=x['rd'],no=x['no'],place=x['place'],line=x['i']+1,step=x['j']+1,side=x['side'],score=x['score'],how=x['how'],excerpt=x['ex'] if x['ex']!=x['kw'] else '')
    for nm,d in x['answers']:
        cd=eff_cond(x['cond'],nm) if not x['isA'] else x['cond']
        key=(x['rep'],x['act'],cd,catof(dict(x,cond=cd),nm))
        c=cards.setdefault(key,dict(keyword=x['rep'],act=x['act'],cond=cd,category=key[3],answers=collections.OrderedDict(),ask=collections.Counter()))
        c['ask'][x['cond']]+=1
        e=c['answers'].setdefault(nm,dict(name=nm,dates=set(),src=[]))
        if d: e['dates'].add(d)
        e['src'].append(src)
# 6 R2 — 같은 대표 키워드의 정답이 상하위면 가장 세부 하나로 (조건·분류가 달라도)
byrep=collections.defaultdict(list)
for c in cards.values(): byrep[c['keyword']].append(c)
r2=0
for rep,cs in byrep.items():
    for c in cs:
        for nm in list(c['answers']):
            down=[(c2,n2) for c2 in cs for n2 in c2['answers'] if n2!=nm and nm in ancestors(n2)]
            if not down: continue
            same=[d for d in down if d[0] is c] or [d for d in down if d[0]['act']==c['act']] or down
            c2,n2=same[0]
            e=c['answers'].pop(nm); t=c2['answers'][n2]
            t['dates']|=e['dates']; t['src']+=e['src']; r2+=1
            t.setdefault('merged',set()).add(nm); t['merged']|=e.get('merged',set())
            if len({d[1] for d in down})>1: report['R2 하위가 여럿 — 첫 카드로 합침'].append(f"{rep}: {nm} → {n2} (후보 {sorted({d[1] for d in down})})")
for key in [k for k,c in cards.items() if not c['answers']]: del cards[key]
def show(a):
    """왕과 그 왕이 속한 시대가 함께 쓰였으면 `조선 후기 숙종` 처럼 합쳐 보인다 (K 11-13). 채점은 accept 의 값 모두 정답"""
    nm=a['name']; ages=[m for m in a.get('merged',()) if m in AGE]
    if nm in RULER and ages:
        X=next(u for u in UP.get(nm,[]) if u in COUNTRY); return f"{ages[0]} {nm[len(X)+1:]}"
    return nm
MULTI_2=('6조 직계제',)   # 2형인데 복수 정답으로 내는 카드 — 두 왕이 각각 시행 (K 11-17, PROJECT.md 5.1)
# 8 분류·제외 (C-5: 날짜는 정답과 따로 · 같은 정답의 날짜가 1952 와 1952-07 이면 자세한 쪽 하나만)
out=[]
front=collections.defaultdict(set)
for c in cards.values(): front[(c['keyword'],c['act'])]|=set(c['answers'])
for c in cards.values():
    cid=hashlib.sha1(f"{c['keyword']}|{c['act']}|{c['cond']}|{c['category']}".encode()).hexdigest()[:12]
    form='2형' if c['cond']=='시기' else '1형'
    cat=c['category'] or None
    noq='정답 분류 고유키워드 — 1형으로 내지 않음 (4.3.1)' if form=='1형' and cat and cat.startswith('고유키워드') else ''
    srcs=[]; seen=set()
    for a in c['answers'].values():
        for s_ in a['src']:
            k_=(s_['exam'],s_['no'],s_['place'],s_['line'],s_['step'])
            if k_ not in seen: seen.add(k_); srcs.append(s_)
    fb=[]
    for s_ in srcs:
        if s_['excerpt'] and s_['excerpt'] not in fb: fb.append(s_['excerpt'])
    exams=sorted({s_['exam'] for s_ in srcs})
    out.append(dict(card_id=cid,keyword=c['keyword'],act=c['act'],cond=c['cond'],form=form,category=cat,ask=c['ask'].most_common(1)[0][0],
        answers=[dict(name=a['name'],review_key=f"{(c['keyword']+' '+c['act']).strip()}|{c['cond']}|{a['name']}",display=show(a),accept=sorted({a['name']}|a.get('merged',set())),dates=sorted(x for x in a['dates'] if not any(y!=x and y.startswith(x+'-') for y in a['dates'])),sources=sorted({f"{x['exam']}-{x['no']}" for x in a['src']})) for a in c['answers'].values()],
        front_a=(c['keyword']+' '+c['act']).strip(),front_b=fb,sources=[{k:v for k,v in s_.items() if k!='excerpt'} for s_ in srcs],
        exam_count=len(exams),slot_count=len(srcs),no_quiz=noq,
        multi=len(c['answers'])>1 and (form=='1형' or c['keyword'] in MULTI_2),   # 복수 정답 카드: 정답을 모두 고른다 (PROJECT.md 5.1, K 11-17)
        exclude_options=sorted(front[(c['keyword'],c['act'])]-set(c['answers'])) ))
# D-6 학습 제외·중요도 (PROJECT.md 3.2, CARDS.md importance)
#  학습 제외: 오답 선택지로만, 한 문항에서만 나온 카드 (그 밖은 모두 학습 대상 — 빈도는 가중치)
#  중요도: 자리마다 (정답 쪽 1.0 / 오답 쪽 0.5) × 최근성(마지막 회차 1.0, 20회 전 0.5) × 배점 을 더하고 × (1 + 0.1 × 나온 회차 수)
LATEST=max(x['rd'] for x in slots)
def study(srcs):
    qs={(s_['exam'],s_['no']) for s_ in srcs}
    ex='오답으로 한 번만 등장' if len(qs)==1 and all(s_['side']=='오답' for s_ in srcs) else ''
    seen={}
    for s_ in srcs:   # 한 문항 한 칸에서 여러 줄·단계로 나와도 한 번만 센다
        k_=(s_['exam'],s_['no'],s_['place']); w=(1.0 if s_['side']=='정답' else 0.5)*0.5**((LATEST-s_['exam'])/20)*(s_['score'] or 1)
        seen[k_]=max(seen.get(k_,0),w)
    return ex,round(sum(seen.values())*(1+0.1*len({s_['exam'] for s_ in srcs})),3)
KEX=json.load(open('hardcodes/distractor-supplement.json',encoding='utf-8')).get('학습 제외',{})   # K 11-18: K 가 뺀 카드 (review_key → 이유)
for o in out:
    o['excluded'],o['importance']=study(o['sources'])
    kx=[KEX[a['review_key']] for a in o['answers'] if a.get('review_key') in KEX]
    if kx: o['excluded']='K 제외 — '+kx[0]
# 9 검사
ids=collections.Counter(o['card_id'] for o in out)
problems=[]
for o in out:
    if not o['answers']: problems.append(('정답 없음',o['card_id']))
    if o['cond'] not in AC.COND: problems.append(('조건 목록 밖',o['card_id'],o['cond']))
    if o['form']=='1형' and not o['category']: problems.append(('1형인데 분류 없음',o['front_a'],[a['name'] for a in o['answers']]))
for k,v in ids.items():
    if v>1: problems.append(('card_id 중복',k))
nslot=sum(o['slot_count'] for o in out)
os.makedirs('output',exist_ok=True)
json.dump(dict(built=__import__('datetime').date.today().isoformat(),count=len(out),cards=sorted(out,key=lambda o:(o['keyword'],o['act'],o['cond'])),
    order_only=[dict(exam=x['rd'],no=x['no'],keyword=x['kw'],answers=[dict(name=n,date=d) for n,d in x['answers']]) for x in order_only],
    flow_only=[dict(exam=x['rd'],no=x['no'],keyword=x['kw'],answers=[dict(name=n,date=d) for n,d in x['answers']]) for x in flow_only]),
    open('output/cards.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open('analysis/_scratch/cards.tsv','w',encoding='utf-8') as w:
    w.write('card_id\t제시\t조건\t형\t정답\t분류\t회차수\t자리수\t실제문구\n')
    for o in sorted(out,key=lambda o:(o['keyword'],o['act'],o['cond'])):
        w.write('\t'.join([o['card_id'],o['front_a'],o['cond'],o['form'],', '.join(a['display']+('('+'/'.join(a['dates'])+')' if a['dates'] else '') for a in o['answers']),o['category'] or '',str(o['exam_count']),str(o['slot_count']),' | '.join(o['front_b'][:3])])+'\n')
C=collections.Counter(o['cond'] for o in out); F=collections.Counter(o['form'] for o in out)
lines=[f"자리 {len(slots)+len(order_only)+len(flow_only)} (순서 문항 전용 {len(order_only)} · 흐름 묶음 시기 {len(flow_only)} 빼고 {len(slots)}) → 카드 {len(out)} (카드에 든 자리 {nslot})",
 f"형: {dict(F)} · 조건: {dict(C)}", f"R1 행위 붙임 {dict(r1)} · R2 합침 {r2}",
 f"학습 제외(오답 한 번) {sum(1 for o in out if o['excluded'])} · 중요도 {min(o['importance'] for o in out)}~{max(o['importance'] for o in out)}",
 f"정답 여럿인 카드 {sum(1 for o in out if len(o['answers'])>1)} · 출제 제외(고유키워드) {sum(1 for o in out if o['no_quiz'])}",
 f"검사 문제 {len(problems)}"]+[f"  {p}" for p in problems[:30]]
for k,v in report.items(): lines+= [f"[{k}] {len(v)}"]+[f"  {x}" for x in v[:40]]
open('analysis/_scratch/cards-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n')
print('\n'.join(lines[:5+min(len(problems),30)])); [print(f"[{k}] {len(v)}") for k,v in report.items()]
