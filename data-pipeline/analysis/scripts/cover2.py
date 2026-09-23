# -*- coding: utf-8 -*-
"""처음 보는 회차에서 몇 점이 나오는가.
   한 회차를 빼고 나머지 20회차로 키워드를 고른 뒤, 뺀 회차를 풀어 본다. 21번 돌려 평균을 낸다."""
import csv, json, os, collections, statistics
B=os.path.expanduser("~/hk"); S=list(range(57,78))
V=lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
score={}
for s in S:
    for q in json.load(open(V(s),encoding="utf-8")): score[(s,q["number"])]=q.get("score",2)
need=collections.defaultdict(lambda:(set(),set()))
for s in S:
    for r in csv.DictReader(open(f"{B}/{s}.csv",encoding="utf-8-sig")):
        m=r["매핑 ID"]; q=(int(m[:2]),int(m[2:4]))
        p,o=need[q]; (p if m[4]=="0" else o).add(r["고유 키워드"])
Q={q:(frozenset(p),frozenset(o)) for q,(p,o) in need.items() if p or o}
def order(qs):
    """탐욕 선택 순서. 문항마다 '지문쪽·정답쪽'을 각각 채워야 풀린다."""
    ip=collections.defaultdict(list); io=collections.defaultdict(list)
    st={}                                     # 문항 -> [지문쪽 남았나, 정답쪽 남았나]
    for q,(p,o) in qs.items():
        st[q]=[bool(p),bool(o)]
        for k in p: ip[k].append(q)
        for k in o: io[k].append(q)
    freq=collections.Counter()
    for q,(p,o) in qs.items():
        for k in p|o: freq[k]+=score.get(q,2)
    def gain(k):
        g=0
        for q in ip.get(k,()):
            s=st.get(q)
            if s and s[0] and not s[1]: g+=score.get(q,2)
        for q in io.get(k,()):
            s=st.get(q)
            if s and s[1] and not s[0]: g+=score.get(q,2)
        return g
    def take(k):
        done=[]
        for q in ip.get(k,()):
            s=st.get(q)
            if s and s[0]:
                s[0]=False
                if not s[1]: done.append(q)
        for q in io.get(k,()):
            s=st.get(q)
            if s and s[1]:
                s[1]=False
                if not s[0]: done.append(q)
        for q in done: st.pop(q,None)
    seq=[]; left=dict(qs)
    for q in [q for q,s in st.items() if not s[0] and not s[1]]: st.pop(q)
    while st:
        best=None; br=0
        cands={k for q in st for k in (qs[q][0]|qs[q][1])}
        for k in cands:
            g=gain(k)
            if g>br: best,br={k},g
        if not best:                           # 한 개로는 못 여는 상태 — 짝으로 연다
            for q,s in st.items():
                p,o=qs[q]; add=set()
                if s[0]: add.add(max(p,key=lambda x:freq[x]))
                if s[1]: add.add(max(o,key=lambda x:freq[x]))
                r=(score.get(q,2)+sum(gain(x) for x in add))/max(len(add),1)
                if r>br: best,br=add,r
        if not best: break
        for k in sorted(best): seq.append(k); take(k)
    return seq
def hit(te,kn):
    return sum(score.get(q,2) for q,(p,o) in te.items() if (not p or p&kn) and (not o or o&kn))
NS=[100,200,300,400,500,600,700,800,1000]
res=collections.defaultdict(list)
for t in S:
    seq=order({q:v for q,v in Q.items() if q[0]!=t})
    te={q:v for q,v in Q.items() if q[0]==t}
    for n in NS: res[n].append(hit(te,set(seq[:n])))
print("처음 보는 회차에서의 점수 (21회차 평균)")
for n in NS:
    v=res[n]; print(f"  키워드 {n:4d}개 -> 평균 {statistics.mean(v):5.1f}점  (최저 {min(v)}, 최고 {max(v)})")
