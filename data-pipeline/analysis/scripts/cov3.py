import sqlite3,os,collections
H=os.path.expanduser
db=sqlite3.connect(H("~/hk/analysis.db")); db.row_factory=sqlite3.Row
def coord(r):
    if r['t_state'] or r['t_ruler']:
        return " ".join(x for x in (r['t_state'],r['t_ruler']) if x)
    return r['target']
Q={r['qid']:dict(r) for r in db.execute("select * from questions")}
pas=collections.defaultdict(set); cor=collections.defaultdict(set); tgt_clues=collections.defaultdict(set)
for r in db.execute("select qid,origin,is_answer,clue,target,t_state,t_period,t_ruler from facts"):
    c=coord(r); tgt_clues[c].add(r['clue'])
    if r['origin']=='passage': pas[r['qid']].add(c)
    elif r['is_answer']: cor[r['qid']].add(c)
items=[]
for qid,q in Q.items():
    need=pas.get(qid,set())|cor.get(qid,set())
    if need: items.append((q['session'],q['score'],need,q['qtype']))
NS=len({i[0] for i in items})
print(f"문항 {len(items)} / 고유 좌표 {len(tgt_clues)}")
val=collections.Counter()
for s,sc,need,_ in items:
    for t in need: val[t]+=sc
print("\n배점 기여 상위 12 좌표 (21회 합계):")
for t,v in val.most_common(12): print(f"   {t:22s} {v:4d}점  딸린 키워드 {len(tgt_clues[t])}개")
K=set(); pts=0; marks={}; curve=[]; uns=list(items)
while uns:
    best=None;br=-1
    for s,sc,need,ty in uns:
        m=need-K
        if not m: best=(s,sc,need,ty);br=1e9;break
        r=sc/len(m)
        if r>br: br=r;best=(s,sc,need,ty)
    K|=(best[2]-K)
    st=[]
    for it in uns:
        if it[2]-K: st.append(it)
        else: pts+=it[1]
    uns=st
    a=pts/NS; curve.append((len(K),a))
    for t in (50,60,70,80,90,95,99): 
        if t not in marks and a>=t: marks[t]=len(K)
print("\n=== 좌표 단위 ===")
print("도달:",{f"{k}점":f"좌표 {v}개" for k,v in sorted(marks.items())})
seen=set()
for n,a in curve:
    b=n//50*50
    if b and b not in seen: seen.add(b); print(f"   좌표 {b:4d}개 → {a:5.1f}점")
print("최종:",round(pts/NS,1),"점 / 좌표",len(K))
