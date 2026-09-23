# -*- coding: utf-8 -*-
"""왕 이름 표기를 '국가 왕이름' 으로 통일한다 (K 결정 2026-09-23).

   조선 전기 세종 -> 조선 세종 · 고려 원간섭기 충렬왕 -> 고려 충렬왕 · 조선 개항기 고종 -> 조선 고종
   왕 이름 자체가 이미 시기를 가리키므로 가운데 시기는 군더더기다.

   가르는 법: '나라 + (시기) + 왕이름' 에서 연표(SPAN)에 있는 가장 긴 꼬리를 왕 이름으로 보고
   그 앞의 시기 토큰만 뗀다. 그래서 여러 낱말인 왕 이름도 안전하다.
     신라 상대 내물 마립간 -> 신라 내물 마립간      (왕 이름이 '내물 마립간')
     고려 전기 10대 정종  -> 고려 10대 정종        (3대 정종과 구분되는 '10대' 는 남는다)
   왕이 아닌 것(조선 흥선대원군 섭정기, 대한민국 박정희 정부, 일제강점기 문화통치기)은 건드리지 않는다."""
import csv, os, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES, SPAN
B = os.path.expanduser("~/hk"); S = list(range(57, 78))
def norm_one(a):
    t = a.split()
    if len(t) < 3 or t[0] not in STATES: return a
    st = t[0]
    for i in range(1, len(t)):                       # 가장 긴 꼬리부터
        tail = " ".join(t[i:])
        if (st, tail) in SPAN:
            return a if i == 1 else f"{st} {tail}"
    return a
def norm(a):
    xs = a.split("·")
    if len(xs) > 1 and all(len(x) >= 2 for x in xs):
        return "·".join(norm_one(x) for x in xs)
    return norm_one(a)
files = {(s, w): list(csv.DictReader(open(f"{B}/{s}{w}.csv", encoding="utf-8-sig"))) for s in S for w in ("", "_오답")}
ch = collections.Counter(); n = 0
for rs in files.values():
    for r in rs:
        for col in ("정답", "고유 키워드"):
            v = norm(r[col])
            if v != r[col]: ch[(r[col], v)] += 1; r[col] = v; n += 1
for (s, w), rs in files.items():
    with open(f"{B}/{s}{w}.csv", "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=list(rs[0].keys())); wr.writeheader(); [wr.writerow(r) for r in rs]
print(f"왕 이름 통일 {n}행 / 표기 {len(ch)}종")
for (a, b), c in ch.most_common(8): print(f"   {a} -> {b}  ({c}행)")
