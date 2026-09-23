import sqlite3, json, collections, os, re
DB=os.path.expanduser("~/mnt/historyk/data-pipeline/database/korean-history.db")
c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from sessions")]
J=lambda s: json.loads(s or '[]')
def norm(t):
    t=re.sub(r'\s*\d{1,4}년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$','',t).strip()
    for m in ['전기','후기','중기','초기','상대','중대','하대','무신집권기','세도정치기','섭정기','민족말살기','문화통치기','무단통치기']:
        t=t.replace(' '+m,'')
    return t.strip()
# 좌표 -> 그 좌표에 딸린 clue 집합
tgt_clues=collections.defaultdict(set)
items=[]
for r in rows:
    pa,pr=J(r['passage_analyze']),J(r['passage_result'])
    oa,orr=J(r['option_analyze']),J(r['option_result'])
    ans=r['answer']
    for A,R in ((pa,pr),(oa,orr)):
        if len(A)!=len(R): continue
        for a,t in zip(A,R):
            a=(a or '').strip(); t=(t or '').strip()
            if a and t: tgt_clues[norm(t)].add(a)
    if not ans or len(oa)!=len(orr) or ans>len(oa): continue
    need=set()
    if pa and len(pa)==len(pr):
        need|={norm(t.strip()) for a,t in zip(pa,pr) if a and a.strip() and t and t.strip()}
    if oa[ans-1] and orr[ans-1]: need.add(norm(orr[ans-1].strip()))
    if need: items.append((r['session'], r['score'] or 0, need, r['type']))
NS=len(set(i[0] for i in items))
print("문항:",len(items),"/ 회차:",NS,"/ 고유 좌표:",len(tgt_clues))
# 좌표별 배점 기여
val=collections.Counter()
for s,sc,need,_ in items:
    for t in need: val[t]+=sc
print("\n배점 기여 상위 좌표 15:")
for t,v in val.most_common(15): print(f"   {t:28s} {v:4d}점(21회합) / 딸린 clue {len(tgt_clues.get(t,[]))}개")
# 그리디: 좌표 추가하며 커버
K=set(); pts=0; unsolved=list(items); marks={}; curve=[]
while unsolved:
    best=None;bestr=-1
    for s,sc,need,ty in unsolved:
        m=need-K
        if not m: best=(s,sc,need,ty);bestr=1e9;break
        r=sc/len(m)
        if r>bestr: bestr=r;best=(s,sc,need,ty)
    K|=(best[2]-K)
    still=[]
    for it in unsolved:
        if it[2]-K: still.append(it)
        else: pts+=it[1]
    unsolved=still
    a=pts/NS; curve.append((len(K),a))
    for t in (50,60,70,80,90,95):
        if t not in marks and a>=t: marks[t]=len(K)
print("\n=== 좌표 단위 학습 커버리지 ===")
print("도달:",{f"{k}점":f"좌표 {v}개" for k,v in sorted(marks.items())})
seen=set()
for n,a in curve:
    b=n//25*25
    if b not in seen and b>0: seen.add(b); print(f"   좌표 {b:3d}개 → {a:5.1f}점")
print("최종:",round(pts/NS,1),"점 /",len(K),"좌표")
if 90 in marks:
    # 90점 좌표셋에 딸린 clue 총량
    K90=set(); p=0; uns=list(items)
    while uns:
        best=None;br=-1
        for s,sc,need,ty in uns:
            m=need-K90
            if not m: best=(s,sc,need,ty);br=1e9;break
            r=sc/len(m)
            if r>br: br=r;best=(s,sc,need,ty)
        K90|=(best[2]-K90)
        st=[]
        for it in uns:
            if it[2]-K90: st.append(it)
            else: p+=it[1]
        uns=st
        if p/NS>=90: break
    cl=set()
    for t in K90: cl|=tgt_clues.get(t,set())
    print(f"\n90점 좌표셋: {len(K90)}개 좌표, 딸린 clue 총 {len(cl)}개")
