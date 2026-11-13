# D-7 오답 보기 채우기 (PROJECT.md 3.2). output/cards.json · output/image_cards.json → output/distractors.json
#  출처 순서: 기출(그 문항의 다른 분석 줄 정답) → 손 지정(C-3) → 분류(같은 최하위 분류, 모자라면 한 층 위 = 상위 분류)
#            → 인접(시기 카드: 가장 큰 층에서 한 칸씩 옆) → 연도 자동(날짜 있는 정답) → 모자라면 보충(K)
#  기본 6개 · 최소 4개 (선사시대는 나머지 셋).
#  K 검토(D-8): 기출·분류(최하위) 밖 출처(손 지정 중 정답 바뀜·상위 분류·인접·연도 자동)가 든 정답, 최소를 못 채운 정답
#  보고: analysis/_scratch/distractors-report.txt · 검토 목록: analysis/distractor-review.tsv
import json,glob,re,os,sys,collections,random
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
N,NMIN=6,4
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
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in json.load(open(f,encoding='utf-8')):
        key=(rd,q['number'])
        for s in list(q.get('passage-analyze') or [])+list(q.get('analyze') or []):
            s=str(s)
            if ' - ' not in s: continue
            left,_,right=s.rpartition(' - ')
            for p in right.split(','):
                if p.strip(): QANS[key].append(clean(p))
            for b in re.findall(r'>\s*([^,\]>]+)',left): QANS[key].append(clean(re.split(r'[:@]',b)[0]))
        for o in q.get('options') or []:
            m=re.match(r'\(이미지 - (.+)\)$',str(o).strip())
            if m: QIMG[key].append(m.group(1).strip())
# ---- 이름별 연도(가까운 것부터 고르기 위해)·빈도
YEAR={}
for n in KIND: YEAR[n]=mid(n)
for c in cards:
    if c['form']=='2형' and c['keyword'] not in YEAR:
        a=c['answers'][0]
        y=yr(a['dates'][0]) if a['dates'] else mid(a['name'])
        if y is not None: YEAR[c['keyword']]=y
FREQ=collections.Counter()
for c in cards:
    for a in c['answers']: FREQ[a['name']]+=len(a['sources'])
USED_RULER={a['name'] for c in cards for a in c['answers'] if KIND.get(a['name'])=='RULER'}
SAMEREP=collections.defaultdict(set)
for c in cards:
    for a in c['answers']: SAMEREP[c['keyword']]|=set(a['accept'])
# ---- C-3 손 지정 오답
HAND=collections.defaultdict(list)
for cid,v in json.load(open('analysis/c3-carry.json',encoding='utf-8'))['cards'].items():
    for o in v['old']:
        for h in o['hand_distractors']: HAND[cid].append((clean(h['answer']),h['option'].strip(),h['source']))
top=lambda c:(c or '').split(' > ')[0]
def near_sort(names,y,seed):
    rng=random.Random(seed); names=list(dict.fromkeys(names))
    if y is None: return sorted(names,key=lambda n:(-FREQ[n],n))
    return sorted(names,key=lambda n:((abs(YEAR[n]-y) if YEAR.get(n) is not None else 150)*rng.uniform(0.85,1.15),n))   # 연도 모르는 이름(외국 등)은 150년 거리로 친다
def outward(seq,x):
    if x not in seq: return []
    i=seq.index(x); out=[]
    for d in range(1,len(seq)):
        for j in (i-d,i+d):
            if 0<=j<len(seq): out.append(seq[j])
    return out
def topof(n): return next(iter(u for u in UP.get(n,()) if KIND.get(u)=='TOP'),'')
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
def build(cid,ans,display,form,category,qkeys,bad,seed,yhint=None):
    """ans 하나의 오답 보기. 반환 (options, review 사유)"""
    K=KIND.get(ans); picked=[]; why=[]; names=set()
    comb=combined_age(display,ans) if form=='2형' and K=='RULER' else None
    def ok(x):
        if not x or x==ans or x in bad or x in names or x in ALIAS.get(ans,()): return False
        if KIND.get(x) and KIND.get(ans) and (related_time(x,ans) or same_person(x,ans)): return False
        return True
    def add(x,src,disp=None):
        if len(picked)>=N or not ok(x): return
        picked.append(dict(name=x,display=disp or x,source=src)); names.add(x)
    if K=='PRE':
        for x in PRE: add(x,'선사')
        return picked,[]
    exam=[x for k in qkeys for x in QANS.get(k,[])]
    if form=='2형':
        if comb:   # 합친 값: 시대가 다른 왕 (같은 시대의 왕은 내지 않는다)
            for x in exam:
                if KIND.get(x)=='RULER' and AGEOF.get(x) and AGEOF[x]!=comb: add(x,'기출',f"{AGEOF[x]} {x[len(next(iter(u for u in UP[x] if KIND.get(u)=='TOP')))+1:]}")
            for age in age_outward(comb):
                ks=[k for k in KINGS_IN[age] if k in USED_RULER]
                y=YEAR.get(ans)
                for k in near_sort(ks,y,seed)[:1]:
                    X=next(iter(u for u in UP[k] if KIND.get(u)=='TOP')); add(k,'인접',f"{age} {k[len(X)+1:]}")
        else:
            for x in exam:
                if KIND.get(x)==K: add(x,'기출')
            for x in HAND.get(cid,[]):
                if x[0]==ans and KIND.get(x[1])==K: add(x[1],'손 지정')
            seq={'RULER':KINGSEQ.get(next(iter(u for u in UP.get(ans,()) if KIND.get(u)=='TOP'),''),[]),'AGE':AGESEQ,'TOP':TOPSEQ}.get(K,[])
            for x in (age_outward(ans) if K=='AGE' else outward(seq,ans)): add(x,'인접')
            if K=='RULER' and len(picked)<N:   # 나라에 왕이 적으면(대한제국·후고구려) 앞뒤 나라의 왕으로 이어 간다 — 왕이면 왕, 정부면 정부
                gov=ans.endswith('정부')
                for X in outward(TOPSEQ,topof(ans)):
                    ks=KINGSEQ.get(X,[]); ks=[k for k in ks if k.endswith('정부')==gov]
                    if not ks: continue
                    near=ks[::-1] if SPAN.get(X,(0,0))[0]<SPAN.get(topof(ans),(0,0))[0] else ks
                    for k in near: add(k,'인접')
                    if len(picked)>=N: break
    else:
        C=category or REG.get(ans,'')
        for x in exam:
            if top(REG.get(x) or ('단체 > 국가' if KIND.get(x)=='TOP' else ''))==top(C) and top(C): add(x,'기출')
        for x in HAND.get(cid,[]):
            if x[0]==ans: add(x[1],'손 지정')
        y=YEAR.get(ans) if YEAR.get(ans) is not None else yhint; lvl=C
        pool=[n for n in POOLNAME if REG.get(n)==C]
        for x in near_sort(pool,y,seed): add(x,'분류')
        while len(picked)<N and ' > ' in lvl:
            lvl=lvl.rsplit(' > ',1)[0]
            pool=[n for n in POOLNAME if (REG.get(n) or '')==lvl or (REG.get(n) or '').startswith(lvl+' > ')]
            for x in near_sort(pool,y,seed): add(x,'상위 분류')
    for o in picked:
        if o['source'] in ('인접','상위 분류'): why.append('기출 밖 오답'); break
    if len(picked)<NMIN: why.append(f'보충 필요 ({len(picked)}개)')
    return picked,why
def year_opts(cid,a,seed):
    if not a.get('dates'): return [],[]
    ans=a['name']; d0=a['dates'][0]; Y=int(yr(d0)); have={int(yr(d)) for d in a['dates']}
    out=[]; why=[]
    oth=sorted({int(yr(d)) for c in cards for b in c['answers'] if b['name']==ans for d in b['dates']}-have,key=lambda y:abs(y-Y))
    for y in oth[:N]: out.append(dict(date=str(y),source='기출 연도'))
    sp=SPAN.get(ans)
    if len(out)<N and sp and None not in sp:
        rng=random.Random(seed); cand=[y for y in range(int(sp[0]),int(sp[1])+1) if y not in have and str(y) not in {o['date'] for o in out}]
        rng.shuffle(cand)
        for y in sorted(cand[:N-len(out)]): out.append(dict(date=str(y),source='연도 자동'))
    if any(o['source']=='연도 자동' for o in out): why.append('연도 자동')
    if len(out)<NMIN: why.append(f'연도 보충 필요 ({len(out)}개)')
    return out,why
# ---- 글 카드
OUT={}; review=[]; stat=collections.Counter(); short=collections.Counter()
for c in cards:
    qkeys=[(s['exam'],s['no']) for s in c['sources']]
    bad=set(c['exclude_options'])|SAMEREP[c['keyword']]|{c['keyword'],c['front_a']}
    for a in c['answers']: bad|=set(a['accept'])
    e=OUT[c['card_id']]=dict(kind='글',form=c['form'],answers={})
    for a in c['answers']:
        opts,why=build(c['card_id'],a['name'],a['display'],c['form'],c['category'],qkeys,bad,c['card_id']+a['name'],YEAR.get(c['keyword']))
        yo,yw=year_opts(c['card_id'],a,c['card_id']+a['name'])
        hd=[h for h in HAND.get(c['card_id'],[]) if h[0] not in {b['name'] for b in c['answers']}]
        if hd: why.append('손 지정 — 정답 바뀜: '+', '.join(f"{h[0]}→{h[1]}" for h in hd))
        e['answers'][a['name']]=dict(display=a['display'],options=opts,year_options=yo,review=why+yw)
        stat.update(o['source'] for o in opts)
        if why+yw: review.append((c,a,opts,yo,why+yw))
        if len(opts)<NMIN and KIND.get(a['name'])!='PRE': short[c['form']]+=1
# ---- 이미지 카드
for c in icards:
    qkeys=[(s['exam'],s['no']) for s in c['sources']]
    e=OUT[c['card_id']]=dict(kind='이미지',form='3형',answers={})
    for nm in c['answers']:
        if c['ask']=='이름':
            bad={nm}|ALIAS.get(nm,set()); picked=[]; names=set()
            def add(x,src):
                if len(picked)<N and x and x not in bad and x not in names: picked.append(dict(name=x,display=x,source=src)); names.add(x)
            for k in qkeys:
                for x in QIMG.get(k,[]): add(x,'기출')
            C=c['category'] or '문화 > 유산'; lvl=C
            pool=sorted({x for v in QIMG.values() for x in v if REG.get(x)==C}|{n for n in POOLNAME if REG.get(n)==C})
            for x in near_sort(pool,YEAR.get(nm),c['card_id']): add(x,'분류')
            while len(picked)<N and ' > ' in lvl:
                lvl=lvl.rsplit(' > ',1)[0]
                pool=sorted({x for v in QIMG.values() for x in v if (REG.get(x) or '').startswith(lvl)}|{n for n in POOLNAME if (REG.get(n) or '').startswith(lvl)})
                for x in near_sort(pool,YEAR.get(nm),c['card_id']): add(x,'상위 분류')
            why=(['기출 밖 오답'] if any(o['source']=='상위 분류' for o in picked) else [])+([f'보충 필요 ({len(picked)}개)'] if len(picked)<NMIN else [])
            opts=picked
        else:
            tc=OUT.get(c.get('text_card') or '',{}).get('answers',{}).get(nm)
            if tc: opts,why=tc['options'],list(tc['review'])
            else:
                form='2형' if KIND.get(nm) in ('RULER','AGE','PRE') else '1형'
                opts,why=build(c['card_id'],nm,nm,form,c['category'],qkeys,{nm},c['card_id'])
        e['answers'][nm]=dict(display=nm,options=opts,year_options=[],review=why)
        stat.update(o['source'] for o in opts)
        if why: review.append((dict(card_id=c['card_id'],front_a=f"[이미지] {c['image']} ({c['ask']})",form='3형',excluded=c['excluded']),dict(name=nm,display=nm),opts,[],why))
json.dump(dict(built=__import__('datetime').date.today().isoformat(),note='D-7 오답 보기. 출처: 기출·손 지정·분류·상위 분류·인접·선사·기출 연도·연도 자동. review 가 있으면 K 검토(D-8)',cards=OUT),
    open('output/distractors.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
with open('analysis/distractor-review.tsv','w',encoding='utf-8') as w:
    w.write('card_id\t형\t학습제외\t제시\t정답\t사유\t오답 보기(출처)\t연도 보기(출처)\tK 판정\n')
    for c,a,opts,yo,why in sorted(review,key=lambda r:(r[0]['form'],r[0]['front_a'])):
        w.write('\t'.join([c['card_id'],c['form'],'제외' if c.get('excluded') else '',c['front_a'],a['display'],' · '.join(why),
            ', '.join(f"{o['display']}({o['source']})" for o in opts),', '.join(f"{o['date']}({o['source']})" for o in yo),''])+'\n')
R=collections.Counter(w for *_,why in review for w in why for w in [re.sub(r'\s*\(.*|:.*','',w)])
lines=[f"오답 보기: 글 카드 {len(cards)} · 이미지 카드 {len(icards)} · 정답 {sum(len(v['answers']) for v in OUT.values())}",
 f"보기 출처: {dict(stat)}", f"최소 4개 못 채움: {dict(short)} (이미지 포함 전체는 검토 목록)",
 f"K 검토 대상 정답 {len(review)} — 사유별 {dict(R)}",
 f"학습 대상만: {sum(1 for c,*_ in review if not c.get('excluded'))}"]
open('analysis/_scratch/distractors-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
