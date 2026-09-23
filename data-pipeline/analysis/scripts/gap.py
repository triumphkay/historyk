# -*- coding: utf-8 -*-
"""처음 보는 회차에서 못 푼 문항은 왜 못 풀었나.
   못 푼 쪽의 힌트가 가리키는 '정답'이 지난 회차에 이미 나온 것이라면,
   이름만 달라서 놓친 것이다 -> 키워드를 일반화하면 건질 수 있다."""
import csv, json, os, collections, statistics
B=os.path.expanduser("~/hk"); S=list(range(57,78))
V=lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
score={}
for s in S:
    for q in json.load(open(V(s),encoding="utf-8")): score[(s,q["number"])]=q.get("score",2)
need=collections.defaultdict(lambda:(set(),set())); sess=collections.defaultdict(set)
ansof=collections.defaultdict(set); ans_sess=collections.defaultdict(set)
for s in S:
    for r in csv.DictReader(open(f"{B}/{s}.csv",encoding="utf-8-sig")):
        m=r["매핑 ID"]; q=(int(m[:2]),int(m[2:4])); k=r["고유 키워드"]
        p,o=need[q]; (p if m[4]=="0" else o).add(k)
        sess[k].add(s); ansof[(q, m[4]=="0")].add((k, r["요구조건"] if "요구조건" in r else r["표준 요구조건"], r["정답"]))
        ans_sess[(r["표준 요구조건"], r["정답"])].add(s)
Q={q:(frozenset(p),frozenset(o)) for q,(p,o) in need.items() if p or o}
tot=collections.Counter()
for t in S:
    kn={k for k,ss in sess.items() if ss-{t}}
    for q,(p,o) in Q.items():
        if q[0]!=t: continue
        w=score.get(q,2)
        okp = (not p) or bool(p & kn); oko = (not o) or bool(o & kn)
        if okp and oko: tot["풀림"]+=w; continue
        # 못 푼 쪽의 (요구조건, 정답) 이 지난 회차에 있었나
        rescue=True
        for side,good in ((True,okp),(False,oko)):
            if good: continue
            pairs={(rq,ra) for (_,rq,ra) in ansof[(q,side)]}
            if not any((ans_sess[x]-{t}) for x in pairs): rescue=False
        tot["이름만 달랐던 것" if rescue else "정말 처음 보는 것"]+=w
n=len(S)
print("처음 보는 회차 100점을 나누면 (21회 평균)")
for k,v in tot.most_common(): print(f"   {k:16s} {v/n:5.1f}점")
