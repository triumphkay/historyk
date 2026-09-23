# -*- coding: utf-8 -*-
"""① 지난 회차 키워드를 전부 안다면 새 회차에서 몇 점인가 (상한)
   ② 자주 나온 키워드부터 외우면 몇 점인가 (실전 순서)"""
import csv, json, os, collections, statistics
B=os.path.expanduser("~/hk"); S=list(range(57,78))
V=lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
score={}
for s in S:
    for q in json.load(open(V(s),encoding="utf-8")): score[(s,q["number"])]=q.get("score",2)
need=collections.defaultdict(lambda:(set(),set())); sess=collections.defaultdict(set)
for s in S:
    for r in csv.DictReader(open(f"{B}/{s}.csv",encoding="utf-8-sig")):
        m=r["매핑 ID"]; q=(int(m[:2]),int(m[2:4]))
        p,o=need[q]; (p if m[4]=="0" else o).add(r["고유 키워드"])
        sess[r["고유 키워드"]].add(s)
Q={q:(frozenset(p),frozenset(o)) for q,(p,o) in need.items() if p or o}
hit=lambda te,kn: sum(score.get(q,2) for q,(p,o) in te.items() if (not p or p&kn) and (not o or o&kn))
cap=[]; rows=[]
NS=[100,200,300,400,500,700,1000,1462]
res=collections.defaultdict(list)
for t in S:
    te={q:v for q,v in Q.items() if q[0]==t}
    past={k for k,v in sess.items() if v-{t}}
    cap.append(hit(te,past))
    rank=sorted(past,key=lambda k:(-len(sess[k]-{t}),k))
    for n in NS: res[n].append(hit(te,set(rank[:n])))
print(f"지난 20회차 키워드를 전부(평균 {statistics.mean(len(set(k for k,v in sess.items() if v-{t})) for t in S):.0f}개) 안다면")
print(f"  새 회차 평균 {statistics.mean(cap):.1f}점  (최저 {min(cap)}, 최고 {max(cap)})\n")
print("자주 나온 키워드부터 외울 때")
for n in NS:
    v=res[n]; print(f"  {n:5d}개 -> 평균 {statistics.mean(v):5.1f}점  (최저 {min(v)}, 최고 {max(v)})")
