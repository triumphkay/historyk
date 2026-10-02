# -*- coding: utf-8 -*-
"""사람이 검토할 문항 묶음을 만든다. 보기 순서는 섞고, 정답 번호를 따로 적는다.
   평가 칸: 좋음 / 쉬움 / 이상함 / 카드오류  (메모는 자유)"""
import sys, os, csv, random, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
import quiz as Q
N = int(sys.argv[1]) if len(sys.argv) > 1 else 60
rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 11)
cards = sorted(Q.cards, key=lambda c: -len(c["매핑 ID"].split()))
by = collections.defaultdict(list)
for c in cards: by[c["요구조건"]].append(c)
# 절반은 자주 나온 카드, 절반은 무작위 — 요구조건이 골고루 섞이게
pick, seen = [], set()
reqs = sorted(by, key=lambda r: -len(by[r]))
i = 0
while len(pick) < N // 2:
    r = reqs[i % len(reqs)]; lst = by[r]; j = i // len(reqs)
    if j < len(lst) and lst[j]["고유넘버"] not in seen: pick.append(lst[j]); seen.add(lst[j]["고유넘버"])
    i += 1
    if i > 5000: break
# 사진 카드도 충분히 (최대 N/4)
imgc = [c for c in cards if (c.get("출제형태", "텍스트만") != "텍스트만" or Q.img_of(c["정답"])) and c["고유넘버"] not in seen]
for c in rng.sample(imgc, min(len(imgc), N // 4)): pick.append(c); seen.add(c["고유넘버"])
rest = [c for c in cards if c["고유넘버"] not in seen]
pick += rng.sample(rest, max(0, N - len(pick)))
out = []
for k, c in enumerate(pick, 1):
    ans = Q.shown(c, rng)
    ds, ss = Q.build(c, rng=rng, target=ans)
    m = Q.mode(c, rng)
    items = [(ans, "정답")] + list(zip(ds, ss))
    rng.shuffle(items)
    oi = None   # 보기는 항상 글자 (사진 보기는 공간을 너무 차지함 — 사진은 [사진] 명칭 카드로 묻는다)
    row = {"번호": k, "키워드": Q.front(c), "질문": Q.ask(c, m, m == "text" and bool(Q.img_of(ans)), ans), "형식": "사진" if m == "image" else "글자",
           "이미지": c.get("이미지", "") if m == "image" else "",
           "요구조건": f"{c['요구조건']} > {c.get('세부','-')}",
           "정답번호": [x for x, _ in items].index(ans) + 1, "정답": ans,
           "출제횟수": len(c["매핑 ID"].split())}
    for n, (x, s_) in enumerate(items, 1):
        row[f"보기{n}"] = x; row[f"출처{n}"] = s_
        if oi: row[f"보기이미지{n}"] = oi[n - 1]
    row["평가"] = ""; row["메모"] = ""; row["고유넘버"] = c["고유넘버"]
    out.append(row)
p = os.path.expanduser("~/mnt/historyk/data-pipeline/sources/original/QUIZ_REVIEW.csv")
fn = ["번호","키워드","형식","이미지","질문","보기1","보기2","보기3","보기4","보기5","정답번호","정답",
      "평가","메모","요구조건","출제횟수","출처1","출처2","출처3","출처4","출처5","고유넘버","보기이미지1","보기이미지2","보기이미지3","보기이미지4","보기이미지5"]
with open(p, "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=fn, restval=""); w.writeheader(); [w.writerow(r) for r in out]
print(f"검토용 {len(out)}문항 -> QUIZ_REVIEW.csv")
for r in out[:6]:
    print(f"\n{r['번호']}. 「{r['키워드']}」 {r['질문']}")
    for n in range(1, 6):
        if r.get(f'보기{n}'): print(f"   {n}) {r[f'보기{n}']}")
    print(f"   정답 {r['정답번호']}")

import subprocess, os
subprocess.run(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "qhtml.py")])
