# -*- coding: utf-8 -*-
"""같은 키워드·같은 답인데 요구조건만 다르면, 더 상세한 쪽으로 몰아준다.
   시대/국가 < 주도·관련 인물 < 실시한 국왕
   촉발·관련 사건 < 체결 조약/법령, 해당 제도/기구
   소속 단체/부대 < 종교/사상
   키워드가 달라도 답이 같으면 요구조건은 하나여야 하므로 답 단위로도 한 번 더 몬다."""
import csv, os, json, collections
B=os.path.expanduser("~/hk")
S=list(range(57,78))
# 시기를 묻는 문제는 '언제쯤인가'를 물을 뿐 '누가 했나'가 아니다.
# 답이 왕이라도 요구조건을 올리지 않는다 (중종반정·경애왕 사망이 여기서 갈린다).
TIME={'기간형','기간부정형','이후형','이후부정형','이전형','이전부정형','연표형','순서형'}
TQ=set()
for s_ in S:
    d=json.load(open(os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s_}.json")))
    qs=d if isinstance(d,list) else d.get('questions',d)
    for q in (qs if isinstance(qs,list) else qs.values()):
        # form 이 지목형이어도 asks 가 '시기' 면 '언제인가' 를 묻는 문항이다
        if q.get('form') in TIME or q.get('asks')=='시기': TQ.add((s_, int(q['number'])))
from qform import reign_time
RT=reign_time(S)      # '재위 시기' 형태 — 선택지 쪽만 시기 질문이다
def istime(r):
    k=(int(r['매핑 ID'][:2]), int(r['매핑 ID'][2:4]))
    return k in TQ or (k in RT and r['매핑 ID'][4]!='0')
CHAIN=[{'해당 시대/국가':1,'주도/관련 인물':2,'실시한 국왕':3},
       {'촉발/관련 사건':1,'체결 조약/법령':2,'해당 제도/기구':2},
       {'소속 단체/부대':1,'종교/사상':2}]
for suf,name in (('','정답'),('_오답','오답')):
    files={s:list(csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding="utf-8-sig"))) for s in S}
    allr=[r for s in S for r in files[s]]
    for r in allr: r['_orig']=r['표준 요구조건']
    rollable=allr        # 시기형도 일단 함께 몰고, 답이 갈리는 자리만 뒤에서 되돌린다
    g=collections.defaultdict(set)
    for r in allr: g[(r['고유 키워드'],r['정답'])].add(r['표준 요구조건'])
    tgt={}
    left=collections.Counter()
    for k,v in g.items():
        if len(v)<2: continue
        for ch in CHAIN:
            inch=[x for x in v if x in ch]
            if len(inch)>1:
                tgt[k]=max(inch,key=lambda x:ch[x])
        if k not in tgt:
            left[tuple(sorted(v))]+=1
    # 2단계: 답 단위 — 키워드가 달라도 같은 답이면 요구조건이 갈리지 않게 한다
    ga=collections.defaultdict(set)
    for r in rollable: ga[r['정답']].add(r['표준 요구조건'])
    atgt={}; aleft=collections.Counter()
    for k,v in ga.items():
        if len(v)<2: continue
        for ch in CHAIN:
            inch=[x for x in v if x in ch]
            if len(inch)>1: atgt[k]=max(inch,key=lambda x:ch[x])
        if k not in atgt: aleft[tuple(sorted(v))]+=1
    n=0
    for r in rollable:
        a=r['정답']
        if a in atgt and r['표준 요구조건']!=atgt[a]:
            for ch in CHAIN:
                if r['표준 요구조건'] in ch and atgt[a] in ch:
                    r['표준 요구조건']=atgt[a]; n+=1
    for r in allr:
        k=(r['고유 키워드'],r['정답'])
        if k in tgt and r['표준 요구조건'] in set().union(*CHAIN) and r['표준 요구조건']!=tgt[k]:
            for ch in CHAIN:
                if r['표준 요구조건'] in ch and tgt[k] in ch:
                    r['표준 요구조건']=tgt[k]; n+=1
    # 3단계: 체인에 없는 조합은 그 답이 다른 회차에서 받은 요구조건(다수)을 따른다.
    #        문항 표현('주제', '사건')이 답의 성격과 어긋나 생긴 오분류를 되돌리는 자리다.
    fixed=[]
    ga2=collections.defaultdict(collections.Counter)
    for r in rollable: ga2[r['정답']][r['표준 요구조건']]+=1
    for a,c in ga2.items():
        if len(c)<2: continue
        (top,tn),(_,sn)=c.most_common(2)
        if tn==sn: continue                     # 동수면 판단을 미룬다
        for r in rollable:
            if r['정답']==a and r['표준 요구조건']!=top:
                fixed.append((r['매핑 ID'],r['고유 키워드'],r['표준 요구조건'],top,a))
                r['표준 요구조건']=top
    # 되돌리기: 시기형 때문에 한 키워드·요구조건에 답이 둘이 되면 시기형 쪽을 원래대로 돌린다.
    #          '언제쯤인가'와 '누가 했나'가 갈리는 자리(중종반정·경애왕 사망)가 여기다.
    back=0
    for _ in range(3):
        kq=collections.defaultdict(set)
        for r in allr: kq[(r['고유 키워드'],r['표준 요구조건'])].add(r['정답'])
        bad={k for k,v in kq.items() if len(v)>1}
        if not bad: break
        for r in allr:
            if istime(r) and (r['고유 키워드'],r['표준 요구조건']) in bad and r['표준 요구조건']!=r['_orig']:
                r['표준 요구조건']=r['_orig']; back+=1
    for r in allr: r.pop('_orig',None)
    for s in S:
        p=f"{B}/{s}{suf}.csv"
        with open(p,"w",encoding="utf-8-sig",newline="") as fp:
            w=csv.DictWriter(fp,fieldnames=list(files[s][0].keys())); w.writeheader()
            [w.writerow(r) for r in files[s]]
    if back: print(f"  ↳ 답이 갈려 시기형으로 되돌린 행 {back}개")
    print(f"{name}: {len(tgt)}건을 상세한 요구조건으로 통일 ({n}행 수정)")
    if fixed:
        print(f"  ↳ 답이 받은 다수 요구조건으로 되돌린 행 {len(fixed)}개")
        for m,k,o,t,a in fixed: print(f"     {m} {k[:24]:26s} {o} → {t}  (답: {a})")
    if name=='정답' and aleft:
        print(f"  ↳ 답 단위 통일 {len(atgt)}종")
        print("  ↳ 답 단위로 규칙에 없는 조합:")
        for k,c in aleft.most_common(): print(f"     {' ↔ '.join(k)}   {c}종")
    if name=='정답' and left:
        print("  ↳ 규칙에 없는 조합으로 남은 것:")
        for k,c in left.most_common(): print(f"     {' ↔ '.join(k)}   {c}건")
