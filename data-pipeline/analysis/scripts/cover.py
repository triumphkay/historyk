# -*- coding: utf-8 -*-
"""키워드를 몇 개 외우면 몇 점인지 잰다.
   한 문항을 풀 수 있다고 보는 조건
     ① 지문(연표·보기 포함) 힌트 중 하나 이상을 안다  -> 주어가 무엇인지 안다
     ② 정답 선택지의 힌트 중 하나 이상을 안다        -> 그게 답인 줄 안다
   한 문항을 새로 풀려면 보통 키워드 두 개가 동시에 필요하므로,
   키워드 하나씩만 보는 탐욕법은 제자리걸음을 한다.
   그래서 '키워드 하나'와 '지문+정답 짝' 둘 다 후보에 놓고 키워드당 점수가 큰 쪽을 고른다."""
import csv, json, os, collections
B = os.path.expanduser("~/hk")
V = lambda s: os.path.expanduser(f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json")
S = list(range(57, 78))
score = {}
for s in S:
    for q in json.load(open(V(s), encoding="utf-8")):
        score[(s, q["number"])] = q.get("score", 2)
need = collections.defaultdict(lambda: (set(), set()))
for s in S:
    for r in csv.DictReader(open(f"{B}/{s}.csv", encoding="utf-8-sig")):
        m = r["매핑 ID"]; q = (int(m[:2]), int(m[2:4]))
        p, o = need[q]
        (p if m[4] == "0" else o).add(r["고유 키워드"])
# 한쪽에 카드가 없는 문항은 그쪽이 문제 안에 답을 적어 준 것이다.
#   연표형·순서형의 정답 선택지는 '(가)' 같은 라벨이고,
#   자기참조로 빠진 자리는 지문이나 선택지가 답을 그대로 써 놓은 곳이다.
# 그런 쪽은 외울 것이 없으므로 이미 충족된 것으로 본다.
QS = {q: (frozenset(p), frozenset(o)) for q, (p, o) in need.items() if p or o}
TOT = sum(score.values())
REACH = sum(score.get(q, 2) for q in QS)
print(f"문항 {len(score)}개 / 총점 {TOT}점 (회차당 100점)")
print(f"  이 방식으로 풀 수 있는 문항 {len(QS)}개 = {REACH}점 ({REACH*100//TOT}%)")
known = set(); left = dict(QS); pts = 0; curve = []
while left:
    # 후보: 키워드 하나 / 문항 하나를 여는 최소 짝
    best = None; bestratio = 0; bestgain = 0
    cnt = collections.Counter()
    for q, (p, o) in left.items():
        w = score.get(q, 2)
        for k in p | o: cnt[k] += w
    for k, _ in cnt.most_common(400):
        add = {k}
        g = sum(score.get(q, 2) for q, (p, o) in left.items()
                if (not p or p & known or k in p) and (not o or o & known or k in o))
        if g and g > bestratio: best, bestratio, bestgain = add, g, g
    for q, (p, o) in left.items():
        add = set()
        if p and not p & known: add.add(max(p, key=lambda x: cnt[x]))
        if o and not o & known: add.add(max(o, key=lambda x: cnt[x]))
        add -= known
        if not add: continue
        nk = known | add
        g = sum(score.get(x, 2) for x, (a, b) in left.items()
                if (not a or a & nk) and (not b or b & nk))
        r = g / len(add)
        if r > bestratio: best, bestratio, bestgain = add, r, g
    if not best: break
    known |= best
    for q in [q for q, (p, o) in left.items() if (not p or p & known) and (not o or o & known)]:
        pts += score.get(q, 2); del left[q]
    curve.append((len(known), pts))
json.dump(curve, open(f"{B}/curve.json", "w"))
print(f"  전부 풀려면 키워드 {len(known)}개")
for t in (50, 60, 70, 80, 90):
    hit = next((a for a, b in curve if b >= TOT * t / 100), None)
    print(f"   평균 {t}점 -> 키워드 {hit}개" if hit else f"   평균 {t}점 -> 도달 못함 (최대 {pts*100//TOT}점)")
