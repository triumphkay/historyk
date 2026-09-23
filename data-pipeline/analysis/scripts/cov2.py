import sqlite3,os,collections,json
H=os.path.expanduser
db=sqlite3.connect(H("~/hk/analysis.db")); db.row_factory=sqlite3.Row
Q={r['qid']:dict(r) for r in db.execute("select * from questions")}
pas=collections.defaultdict(set); cor=collections.defaultdict(set)
for r in db.execute("select qid,origin,is_answer,clue from facts"):
    (pas if r['origin']=='passage' else (cor if r['is_answer'] else collections.defaultdict(set)))[r['qid']].add(r['clue'])
items=[]
for qid,q in Q.items():
    p=pas.get(qid,set()); c=cor.get(qid,set())
    if not p and not c: continue
    items.append(dict(qid=qid,s=q['session'],sc=q['score'],p=p,c=c,type=q['qtype']))
NS=len({i['s'] for i in items})
print(f"분석 문항 {len(items)} / 회차 {NS} / 지문키워드없음 {sum(1 for i in items if not i['p'])} / 정답키워드없음 {sum(1 for i in items if not i['c'])}")
freq=collections.Counter()
for it in items:
    for x in it['p']|it['c']: freq[x]+=1
def missing(it,K):
    need=set()
    if it['c'] and not (it['c']&K): need.add(max(it['c'],key=lambda x:freq[x]))
    if it['p'] and not (it['p']&K): need.add(max(it['p'],key=lambda x:freq[x]))
    return need
K=set(); pts=0; marks={}; curve=[]; uns=list(items)
while uns:
    best=None;br=-1
    for it in uns:
        m=missing(it,K)
        if not m: best=it;br=1e9;break
        r=it['sc']/len(m)
        if r>br: br=r;best=it
    K|=missing(best,K)
    st=[]
    for it in uns:
        if missing(it,K): st.append(it)
        else: pts+=it['sc']
    uns=st
    a=pts/NS; curve.append((len(K),a))
    for t in (50,60,70,80,85,90,95):
        if t not in marks and a>=t: marks[t]=len(K)
print("도달:",{f"{k}점":f"{v}개" for k,v in sorted(marks.items())})
print("최종:",round(pts/NS,1),"점 / 키워드",len(K),"개")
print("곡선:")
seen=set()
for n,a in curve:
    b=n//100*100
    if b and b not in seen: seen.add(b); print(f"   {b:5d}개 → {a:5.1f}점")
