# -*- coding: utf-8 -*-
"""무엇까지 외우느냐에 따라 처음 보는 회차에서 몇 점이 나오는가."""
import csv, json, os, collections, statistics
B=os.path.expanduser("~/hk"); S=list(range(57,78))
V=lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
score={}
for s in S:
    for q in json.load(open(V(s),encoding="utf-8")): score[(s,q["number"])]=q.get("score",2)
P=collections.defaultdict(set); O=collections.defaultdict(set)
W=collections.defaultdict(lambda: collections.defaultdict(set))
sK=collections.defaultdict(set); sW=collections.defaultdict(set)
for s in S:
    for suf in ("","_오답"):
        for r in csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding="utf-8-sig")):
            m=r["매핑 ID"]; q=(int(m[:2]),int(m[2:4])); k=r["고유 키워드"]
            if suf=="":
                (P if m[4]=="0" else O)[q].add(k); sK[k].add(s)
            else:
                if m[4]!="0": W[q][m[4]].add(k)
                sW[k].add(s)
QS=[q for q in score]
def solved(q,kn,elim):
    p,o,w=P[q],O[q],W[q]
    if p and not (p & kn): return False
    if not o or (o & kn): return True
    return elim and bool(w) and all(v & kn for v in w.values())
def run(src,elim):
    out=[]
    for t in S:
        kn={k for k,ss in src.items() if ss-{t}}
        out.append(sum(score[q] for q in QS if q[0]==t and solved(q,kn,elim)))
    return out
both=collections.defaultdict(set)
for d in (sK,sW):
    for k,v in d.items(): both[k]|=v
for name,src,elim,n in (("정답덱만 (1,462개)",sK,False,len(sK)),
                        ("정답덱 + 소거법",sK,True,len(sK)),
                        ("정답덱+오답풀 (2,3xx개)",both,True,len(both))):
    v=run(src,elim)
    print(f"  {name:24s} 평균 {statistics.mean(v):5.1f}점  (최저 {min(v)}, 최고 {max(v)})   키워드 {n}개")
