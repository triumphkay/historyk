# -*- coding: utf-8 -*-
"""정답덱의 학습 대상(필수)으로 문항을 만들어 보기 품질을 자동 채점한다.
   ① 보기가 4개 안 되는 카드
   ② 정답의 연도를 몰라 오답을 아무렇게나 고른 카드
   ③ 너무 쉬운 카드 — 정답과 시대가 너무 먼 오답이 섞인 경우
      (1900년 이전은 400년, 이후는 40년 넘게 떨어지면 '먼 보기')"""
import sys, os, collections, random
sys.path.insert(0, os.path.expanduser("~/hk"))
import quiz as Q
rng = random.Random(1)
res = collections.Counter(); far = []; short = []; noyear = []
src = collections.Counter()
for c in Q.study:
    ds, ss = Q.build(c, rng=rng); src.update(ss)
    Y = Q.year_of(c["정답"])
    if len(ds) < 4 and c["정답"] not in Q.PREHIST: short.append((c, ds))   # 선사는 4지선다가 정상
    if Y is None: noyear.append(c); continue
    if c["정답"] in Q.PREHIST: continue
    # 왕·나라·시대를 묻는 문제는 먼 왕/나라가 보기로 나오는 것이 정상(그게 곧 문제다).
    # 신분·종교도 연도가 뜻이 없다 — distpool.flags() 와 같은 기준.
    if Q.kind(c["정답"], c["요구조건"]) in ("왕", "나라·시대", "정부") \
       or c["요구조건"] in ("신분/사회", "종교/사상"): continue
    lim = 400 if Y < 1850 else 60
    # 출제자가 고른 기출 보기는 판정에서 뺀다
    bad = [d for d, s_ in zip(ds, ss) if s_ != "기출" and Q.year_of(d) is not None and abs(Q.year_of(d) - Y) > lim]
    if bad: far.append((c, bad))
N = len(Q.study)
print(f"카드 {N}장")
print(f"  보기 출처          {dict(src)}")
print(f"  보기 4개 미만       {len(short):4d}장 ({len(short)*100//N}%)")
print(f"  정답 연도 모름      {len(noyear):4d}장 ({len(noyear)*100//N}%)  — 시대를 갖지 않는 답(인물·단체·책 등)")
print(f"  먼 보기가 섞인 카드  {len(far):4d}장 ({len(far)*100//N}%)")
if "-v" in sys.argv:
    print("\n── 먼 보기 예시 ──")
    for c, b in far[:20]: print(f"   {c['키워드'][:18]:20s} -> {c['정답']:22s}  먼 보기: {b}")
    print("\n── 보기 부족 예시 ──")
    for c, d in short[:15]: print(f"   {c['키워드'][:18]:20s} [{c['요구조건']}] -> {c['정답']:18s} 보기 {len(d)}개 {d}")
