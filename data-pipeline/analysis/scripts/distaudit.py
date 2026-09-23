# -*- coding: utf-8 -*-
"""학습 대상(필수) 카드의 오답 풀을 전수 검사한다.
   D1 정답이 보기에 섞였다 (같은 말·포함 관계·같은 것의 다른 이름 포함)
   D2 보기가 그 키워드·요구조건의 다른 정답이다 (실제로도 맞는 답)
   D3 보기 종류가 정답과 다르다 (왕 자리에 나라 이름 등)
   D4 보기가 겹친다 (중복)
   D5 보기가 4개 미만이다 (선사는 3개가 정상)
   D6 보기 이름이 데이터·연표 어디에도 없다 (만들어 낸 이름일 수 있다)
   D7 학습에서 뺀 카드의 답을 보기로 쓴다
   D7 보기가 정답과 같은 세부가 아니다 — 참고용(벌점으로만 쓰는 값이라 오류는 아니다)
   결과: analysis/DIST_AUDIT.csv"""
import csv, json, os, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
import quiz as Q
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
D = json.load(open(f"{B}/analysis/distractors.json", encoding="utf-8"))
D.pop("_사라짐", None)
live = {Q.card_key(c): c for c in Q.study}
for c in Q.studyw: live.setdefault(Q.card_key(c), c)
# 데이터에 실제로 있는 이름 (키워드·정답 전부)
NAMES = set()
for r in Q.cards + Q.wrong:
    NAMES.add(r["키워드"])
    for p in Q.parts(r["정답"]): NAMES.add(p)
for xs in Q.EXTRA.values(): NAMES |= set(xs)
# 연표에 있는 왕·시대·나라 이름 — 기출에 안 나온 왕도 오답으로 쓸 수 있다
for st, k in Q.SPAN: NAMES.add(f"{st} {k}")
for st, ag in Q.AGESTART: NAMES.add(f"{st} {ag}")
NAMES |= set(Q.STSTART) | set(Q.STATES) | Q.PREHIST
NAMES |= set(Q.NAMES) | set(Q.WARE)          # 사진 문화유산 이름·도자기 종류
# 학습에서 뺀 카드의 답 — 보기로 쓰이면 따로 알려 준다
DROPPED = set()
for r in Q._all + Q._allw:
    if r.get("학습제외"):
        for p_ in Q.parts(r["정답"]): DROPPED.add(p_)
DROPPED -= NAMES
TIMEK = {"왕", "나라·시대", "정부"}
out = []
def add(code, k, a, x, why):
    kw, req, ans = k.split("|")
    out.append({"사유코드": code, "사유": why, "키워드": kw, "요구조건": req, "정답": ans,
                "보인 정답": a, "문제 보기": x, "상태": D[k].get("상태", "")})
for k, v in D.items():
    if k not in live: continue                       # 학습 대상만
    c = live[k]; req = c["요구조건"]
    for a, xs in v["보기"].items():
        names = [x[0] for x in xs]
        Ka = Q.kind(a, req)
        if len(names) < 4 and a not in Q.PREHIST:
            add("D5", k, a, "", f"보기 {len(names)}개")
        if len(set(names)) != len(names):
            dup = [n for n, cnt in collections.Counter(names).items() if cnt > 1]
            add("D4", k, a, " / ".join(dup), "보기가 겹친다")
        for x in names:
            if x == a or Q.clash(x, a) or Q.same_group(x, a):
                add("D1", k, a, x, "정답과 같은 것을 가리킨다")
            elif c["키워드"] != "[사진]" and x in Q.ok_ans.get((c["키워드"], req), set()):
                add("D2", k, a, x, "이 키워드·요구조건의 다른 정답이다")
            elif Q.kind(x, req) != Ka and not (req in ("해당 시대",) and Ka in TIMEK and Q.kind(x, req) in TIMEK):
                add("D3", k, a, x, f"종류가 다르다 (정답 {Ka} / 보기 {Q.kind(x, req)})")
            elif x in DROPPED:
                add("D7", k, a, x, "학습에서 뺀 카드의 답이다")
            elif x not in NAMES:
                add("D6", k, a, x, "데이터·연표 어디에도 없는 이름")
P = f"{B}/analysis/DIST_AUDIT.csv"
if out:
    with open(P, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
c = collections.Counter(o["사유코드"] for o in out)
tot = sum(len(xs) for k, v in D.items() if k in live for xs in v["보기"].values())
print(f"학습 대상 풀 {sum(1 for k in D if k in live)}개 / 보기 {tot}자리 검사")
print(f"걸린 것 {len(out)}건 {dict(sorted(c.items()))} -> analysis/DIST_AUDIT.csv")
