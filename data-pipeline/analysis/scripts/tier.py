# -*- coding: utf-8 -*-
"""카드를 '꼭 외울 것(필수)' 과 '안 외워도 되는 것(참고)' 으로 나눈다. (K 기준 2026-09-23)

   필수 — 정답 선택지에서 나온 키워드의 카드
        — 오답 보기에서만 나왔더라도 두 문항 이상에 나온 키워드의 카드
   참고 — 오답 보기에서만, 그것도 한 문항에만 나온 키워드의 카드

   판정 단위는 '키워드' 다. 한 키워드가 정답덱에 있으면 그 키워드의 오답풀 카드도 필수다.
   '학습제외'(사람이 손으로 뺀 것)와는 별개의 칸이다.
   결과: sources/original/all.csv · all_wrong.csv 의 '학습등급' 칸"""
import csv, os, collections
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
D = f"{B}/sources/original"
F = {n: list(csv.DictReader(open(f"{D}/{n}", encoding="utf-8-sig"))) for n in ("all.csv", "all_wrong.csv")}
ansdeck = {r["키워드"] for r in F["all.csv"]}
seen = collections.defaultdict(set)                      # 키워드 -> 나온 문항
for rs in F.values():
    for r in rs:
        for m in r["매핑 ID"].split(): seen[r["키워드"]].add(m[:4])
def tier(kw):
    if kw in ansdeck: return "필수"
    return "필수" if len(seen[kw]) >= 2 else "참고"
n = collections.Counter()
for name, rs in F.items():
    for r in rs:
        r["학습등급"] = tier(r["키워드"]); n[(name, r["학습등급"])] += 1
    fn = [k for k in rs[0].keys() if k != "학습등급"] + ["학습등급"]
    with open(f"{D}/{name}", "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=fn); w.writeheader(); w.writerows(rs)
kw_ref = {r["키워드"] for rs in F.values() for r in rs if r["학습등급"] == "참고"}
for name in F: print(f"{name}: 필수 {n[(name,'필수')]}장 · 참고 {n[(name,'참고')]}장")
print(f"참고 키워드 {len(kw_ref)}개 (오답 보기에 한 문항에서만 나온 것)")
