# -*- coding: utf-8 -*-
"""키워드가 곧 정답인 자기참조 행을 뺀다.
   지문·선택지가 답을 그대로 적어 준 자리라 카드로는 아무것도 묻지 못한다.
   글자가 똑같은 경우뿐 아니라 한쪽이 다른 쪽을 통째로 품은 경우도 같다.
     3.1 운동        -> 3.1 운동          (같음)
     광종            -> 고려 전기 광종      (답이 키워드를 품음)
     오페르트 도굴    -> 오페르트 도굴 사건   (답이 키워드를 품음)
     광주 학생 항일 운동 -> 광주            (키워드가 답을 품음)
   답을 떠올리는 데 키워드가 아무 일도 하지 않으므로 전부 뺀다."""
import csv, os, re, collections
B = os.path.expanduser("~/hk")
S = list(range(57, 78))
n = lambda s: re.sub(r"[^가-힣A-Za-z0-9]", "", s or "")
import sys as _s; _s.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES as _ST, SPAN as _SP
def _ruler_name(ans):
    t = ans.split()
    if not t or t[0] not in _ST: return None
    for i in range(1, len(t)):
        if (t[0], " ".join(t[i:])) in _SP: return t[-1]
    return None
def selfref(a, b):
    """a=키워드, b=정답"""
    # 키워드가 정답 왕의 다른 호칭 (태종 무열왕 -> 신라 중대 무열왕, 정조 -> 조선 후기 정조)
    k = _ruler_name(b)
    if k and len(a.split()) <= 2 and a.split()[-1] == k: return True
    a, b = n(a), n(b)
    return bool(a) and bool(b) and (a in b or b in a)
for suf, name in (("", "정답"), ("_오답", "오답")):
    tot = drop = 0
    log = collections.Counter()
    for s in S:
        p = f"{B}/{s}{suf}.csv"
        rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
        keep = [r for r in rows if not selfref(r["고유 키워드"], r["정답"])]
        tot += len(rows); drop += len(rows) - len(keep)
        for r in rows:
            if selfref(r["고유 키워드"], r["정답"]): log[r["표준 요구조건"]] += 1
        with open(p, "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=list(rows[0].keys())); w.writeheader()
            [w.writerow(r) for r in keep]
    print(f"{name}: {tot}행 중 자기참조 {drop}행 제거 -> {tot-drop}행")
    print("   ", ", ".join(f"{k} {v}" for k, v in log.most_common()))
