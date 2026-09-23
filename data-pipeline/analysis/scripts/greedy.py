import sqlite3, json, collections, os
DB=os.path.expanduser("~/mnt/historyk/data-pipeline/database/korean-history.db")
c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from sessions")]
J=lambda s: json.loads(s or '[]')
items=[]
for r in rows:
    pa=J(r['passage_analyze']); oa=J(r['option_analyze']); ans=r['answer']
    if not ans or ans>len(oa): continue
    p=frozenset(x.strip() for x in pa if x and x.strip())
    cc=oa[ans-1].strip() if oa[ans-1] else None
    w=frozenset(oa[i].strip() for i in range(len(oa)) if i!=ans-1 and oa[i] and oa[i].strip())
    items.append((r['session'], r['score'] or 0, p, cc, w))
NS=len(set(i[0] for i in items))
def solved(it,K,mode):
    s,sc,p,cc,w=it
    a=((not p) or bool(p&K)) and (cc is None or cc in K)
    if mode=='A': return a
    return a or (len(w)>0 and w<=K)
def avg(K,mode): return sum(sc for it in items if solved(it,K,mode) for _,sc,*_ in [it])/NS

clues=collections.Counter()
for s,sc,p,cc,w in items:
    for x in p: clues[x]+=sc
    if cc: clues[cc]+=sc
ALL=list(clues)
for mode in ['A','B']:
    K=set(); cur=0.0; curve=[]; marks={}
    remaining=set(ALL)
    while remaining:
        best=None;bestv=cur
        # 후보를 현재 미해결 문항에 등장하는 clue로 제한
        cand=set()
        for it in items:
            if not solved(it,K,mode):
                cand|=it[2]; 
                if it[3]: cand.add(it[3])
                cand|=it[4]
        cand&=remaining
        if not cand: break
        for x in cand:
            v=avg(K|{x},mode)
            if v>bestv: bestv=v;best=x
        if best is None: break
        K.add(best); remaining.discard(best); cur=bestv
        curve.append((len(K),round(cur,2),best))
        for t in (60,70,80,90,95):
            if t not in marks and cur>=t: marks[t]=len(K)
        if cur>=95 or len(K)>900: break
    print(f"=== 모델 {mode} ({'직접 풀이' if mode=='A' else '직접+소거법'}) ===")
    print("  도달 지점:", {f"{k}점":f"{v}개" for k,v in sorted(marks.items())})
    print("  최종:",f"{cur:.1f}점 / clue {len(K)}개")
    print("  곡선:", [(n,v) for n,v,_ in curve if n in (10,25,50,100,150,200,250,300,400,500,600,700,800)])
    print()
