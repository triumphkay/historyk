# -*- coding: utf-8 -*-
"""같은 키워드·같은 요구조건인데 답의 굵기만 다르면 상세한 쪽으로 몬다.
   신라 / 신라 하대 / 신라 하대 흥덕왕  ->  신라 하대 흥덕왕
   서로 모순인 답(고려 전기 태조 / 신라 하대 경순왕)은 건드리지 않는다."""
import csv, os, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES
B = os.path.expanduser("~/hk")
S = list(range(57, 78))
def pref(a, b):
    """a 가 b 안에 통째로 들어 있는가 (낱말 경계 기준)"""
    return b == a or b.startswith(a + " ") or b.endswith(" " + a) or (" " + a + " ") in b
for suf, name in (("", "정답"), ("_오답", "오답")):
    files = {s: list(csv.DictReader(open(f"{B}/{s}{suf}.csv", encoding="utf-8-sig"))) for s in S}
    allr = [r for s in S for r in files[s]]
    g = collections.defaultdict(set)
    for r in allr: g[(r["고유 키워드"], r["표준 요구조건"])].add(r["정답"])
    tgt = {}
    for k, v in g.items():
        if len(v) < 2: continue
        xs = sorted(v, key=len)
        # 나라 이름으로 시작하는 시대·왕 표기에만 적용한다.
        # '불국사' -> '불국사 삼층석탑' 은 굵기 차이가 아니라 서로 다른 대상이다.
        # 나라 이름으로 시작하는 시대·왕 표기, 또는 뒤쪽이 앞쪽을 그대로 품은 제도·기구 이름
        if not (all(x.split()[0] in STATES for x in xs)
                or all(xs[i] in xs[i+1] for i in range(len(xs)-1))): continue
        if all(pref(xs[i], xs[i + 1]) for i in range(len(xs) - 1)):   # 일렬로 상세해질 때만
            tgt[k] = xs[-1]
    n = 0; log = []
    for r in allr:
        k = (r["고유 키워드"], r["표준 요구조건"])
        if k in tgt and r["정답"] != tgt[k]:
            log.append((r["매핑 ID"], k[0], r["정답"], tgt[k])); r["정답"] = tgt[k]; n += 1
    for s in S:
        p = f"{B}/{s}{suf}.csv"
        with open(p, "w", encoding="utf-8-sig", newline="") as fp:
            w = csv.DictWriter(fp, fieldnames=list(files[s][0].keys())); w.writeheader()
            [w.writerow(r) for r in files[s]]
    print(f"{name}: {len(tgt)}건을 상세한 답으로 통일 ({n}행 수정)")
    for m, k, o, t in log: print(f"     {m} {k[:22]:24s} {o}  →  {t}")
