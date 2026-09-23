# -*- coding: utf-8 -*-
"""회차를 늘리면 상한이 어디까지 오르는가.
   k개 회차의 키워드를 전부 안다고 보고, 거기에 없는 회차 하나를 풀어 본다."""
import csv, json, os, collections, statistics, random
B=os.path.expanduser("~/hk"); S=list(range(57,78))
V=lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
score={}
for s in S:
    for q in json.load(open(V(s),encoding="utf-8")): score[(s,q["number"])]=q.get("score",2)
need=collections.defaultdict(lambda:(set(),set())); sess=collections.defaultdict(set)
for s in S:
    for r in csv.DictReader(open(f"{B}/{s}.csv",encoding="utf-8-sig")):
        m=r["매핑 ID"]; q=(int(m[:2]),int(m[2:4]))
        p,o=need[q]; (p if m[4]=="0" else o).add(r["고유 키워드"]); sess[r["고유 키워드"]].add(s)
Q={q:(frozenset(p),frozenset(o)) for q,(p,o) in need.items() if p or o}
hit=lambda te,kn: sum(score.get(q,2) for q,(p,o) in te.items() if (not p or p&kn) and (not o or o&kn))
random.seed(0)
print("회차 수를 늘렸을 때 처음 보는 회차 점수 (회차 조합 40번 평균)")
for k in (2,4,6,8,10,12,14,16,18,20):
    v=[]; nk=[]
    for _ in range(40):
        t=random.choice(S)
        tr=random.sample([x for x in S if x!=t],k)
        kn={kw for kw,ss in sess.items() if ss&set(tr)}
        v.append(hit({q:x for q,x in Q.items() if q[0]==t},kn)); nk.append(len(kn))
    print(f"  {k:2d}회차 (키워드 {statistics.mean(nk):5.0f}개) -> 평균 {statistics.mean(v):5.1f}점  (최저 {min(v)}, 최고 {max(v)})")
