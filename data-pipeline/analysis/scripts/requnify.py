# -*- coding: utf-8 -*-
"""같은 키워드가 같은 답을 '해당 시대(왕)' 과 '실시한 국왕' 두 요구조건으로 묻고 있으면
   '실시한 국왕' 쪽으로 통일한다. (K 결정 2026-10-02 — "실시한 국왕이 우선이다")

   왜: 둘 다 틀린 건 아니다. '어느 왕 때인가' 와 '누가 했나' 는 묻는 것이 다르다.
       그런데 답이 똑같으면 학습자에게는 같은 카드가 두 장이다.
   어떻게: 카드를 지우지 않고 요구조건만 바꿔 한 장으로 합친다 — 출처(매핑 ID)가 다 남으므로
          연표·커버리지가 깨지지 않는다. 지우는 쪽은 정답덱 카드를 32장 잃어 문항이 안 풀린다.
   범위: 세부가 '왕' 인 해당 시대 카드만. 정부·시대·선사는 건드리지 않는다
         (답이 왕이 아니므로 '실시한 국왕' 이 성립하지 않는다).
   subreq.py 다음에 돌린다 (세부가 정해진 뒤여야 '왕' 을 가릴 수 있다)."""
import csv, os, collections
B = os.path.expanduser("~/hk"); S = list(range(57, 78))
files = {(s, w): list(csv.DictReader(open(f"{B}/{s}{w}.csv", encoding="utf-8-sig")))
         for s in S for w in ("", "_오답")}
allr = [r for v in files.values() for r in v]
req = collections.defaultdict(set)
for r in allr:
    if r["표준 요구조건"] == "실시한 국왕":
        req[(r["고유 키워드"], r["정답"])].add("왕")
    elif r["표준 요구조건"] == "해당 시대" and r["세부"] == "왕":
        req[(r["고유 키워드"], r["정답"])].add("시대")
both = {k for k, v in req.items() if v == {"왕", "시대"}}
n = 0
for r in allr:
    if r["표준 요구조건"] == "해당 시대" and r["세부"] == "왕" \
       and (r["고유 키워드"], r["정답"]) in both:
        r["표준 요구조건"], r["세부"] = "실시한 국왕", "-"
        n += 1
for (s, w), rs in files.items():
    fn = list(rs[0].keys())
    with open(f"{B}/{s}{w}.csv", "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=fn); wr.writeheader(); wr.writerows(rs)
print(f"요구조건 통일: 카드 {len(both)}쌍 / {n}행을 해당 시대(왕) → 실시한 국왕")
