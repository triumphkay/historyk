# -*- coding: utf-8 -*-
"""카드를 '꼭 외울 것(필수)' 과 '안 외워도 되는 것(참고)' 으로 나눈다. (K 기준 2026-09-23)

   필수 — 정답 선택지(정답덱)에 있는 카드
        — 오답 보기에만 있어도 두 문항 이상에 나온 카드
   참고 — 오답 보기에만, 그것도 한 문항에만 나온 카드

   판정 단위는 '카드'(키워드+요구조건+정답) 다. 2026-10-01 이전에는 '키워드' 단위였는데,
   그러면 '백동화' 처럼 키워드는 자주 나오지만 '백동화 -> 대한제국' 조합은 오답 한 자리뿐인
   카드가 필수로 남았다. 그런 카드 256장이 학습 순서 959번째(90% 지점) 뒤에만 있었다.
   예외: [사진] 카드는 사진을 보고 이름을 맞히는 별도 학습이라 한 번만 나와도 필수로 둔다.
   '학습제외'(사람이 손으로 뺀 것)와는 별개의 칸이다.
   결과: sources/original/all.csv · all_wrong.csv 의 '학습등급' 칸"""
import csv, os, collections
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
D = f"{B}/sources/original"
F = {n: list(csv.DictReader(open(f"{D}/{n}", encoding="utf-8-sig"))) for n in ("all.csv", "all_wrong.csv")}
key = lambda r: (r["키워드"], r.get("행위") or "", r["요구조건"], r["정답"])
ansdeck = {key(r) for r in F["all.csv"]}
seen = collections.defaultdict(set)                      # 카드 -> 나온 문항
for rs in F.values():
    for r in rs:
        for m in r["매핑 ID"].split(): seen[key(r)].add(m[:4])
def tier(r):
    k = key(r)
    if k in ansdeck or r["키워드"] == "[사진]": return "필수"
    return "필수" if len(seen[k]) >= 2 else "참고"
n = collections.Counter()
for name, rs in F.items():
    for r in rs:
        r["학습등급"] = tier(r); n[(name, r["학습등급"])] += 1
    fn = [k for k in rs[0].keys() if k != "학습등급"] + ["학습등급"]
    with open(f"{D}/{name}", "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=fn); w.writeheader(); w.writerows(rs)
kw_ref = {r["키워드"] for rs in F.values() for r in rs if r["학습등급"] == "참고"}
for name in F: print(f"{name}: 필수 {n[(name,'필수')]}장 · 참고 {n[(name,'참고')]}장")
print(f"참고 카드의 키워드 {len(kw_ref)}개 (오답 보기에 한 문항에서만 나온 카드)")
