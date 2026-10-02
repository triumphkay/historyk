# -*- coding: utf-8 -*-
"""카드의 '행위' 칸을 채운다. (K 결정 2026-10-02)

   키워드는 실체의 이름만 둔다 — '훈련도감', '경국대전', '청해진'.
   그 카드가 묻는 것이 실체가 아니라 그 실체에 일어난 일이면 행위 칸에 적는다 —
   '창설', '완성·반포', '폐지'. 그러면
     · 같은 실체가 '청해진' / '청해진 설치' / '청해진 폐지' 로 갈라지지 않고
     · 카드 앞면이 '청해진 설치' 로 보이며 (quiz.front)
     · 설치와 폐지는 서로 다른 카드로 남는다.

   행위는 카드의 신원(키워드+행위+요구조건+정답)에 **들어간다**. 그래서 이 스크립트는
   build_all.py 보다 먼저, 회차별 CSV 단계에서 돌려야 한다 (카드를 묶는 열쇠이기 때문).

   값은 analysis/act_hand.json 에 손으로 적는다. 키는 아래 셋 중 하나이고 위에서부터 먼저 쓴다.
     "5712201"                 매핑 ID — 그 출처 한 자리만. 같은 요구조건·정답에 행위가 갈릴 때 쓴다
                               (별기군 창설 / 별기군 폐지 → 둘 다 해당 시대 → 조선 고종)
     "훈련도감|실시한 국왕|조선 선조"   키워드|요구조건|정답 — 카드 한 장 (주로 이걸 쓴다)
     "훈련도감"                 키워드 — 그 키워드의 모든 자리
   결과: ~/hk/NN.csv · NN_오답.csv 의 '행위' 칸 (build_all 이 all.csv 로 옮긴다)"""
import csv, json, os, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actlib
B = os.path.expanduser("~/hk"); S = list(range(57, 78))
D = os.environ.get("HISTORYK_PIPELINE", os.path.expanduser("~/mnt/historyk/data-pipeline"))
HAND = actlib.load(D)
# analysis/act_strip.json — 키워드 꼬리말을 행위로 떼어낼 목록 {"청해진 설치": ["청해진", "설치"]}
#   여기서 떼는 이유: 떼면 '청해진 설치'·'청해진 폐지' 가 같은 이름이 되는데, 행위가 둘을
#   다시 갈라 준다. rename.py 는 행위를 모르므로 '답이 갈림' 으로 거부한다.
_sp = f"{D}/analysis/act_strip.json"
STRIP = json.load(open(_sp, encoding="utf-8")) if os.path.exists(_sp) else {}

files = {(s, w): list(csv.DictReader(open(f"{B}/{s}{w}.csv", encoding="utf-8-sig")))
         for s in S for w in ("", "_오답")}
# 꼬리말을 뗀 뒤에는 타입도 실체의 타입이어야 한다 —
# '독립 협회 결성' 은 사건이었지만 '독립 협회' 는 단체>기관 이다. 떼지 않은 행들이 기준이다.
BT = collections.defaultdict(collections.Counter)
for rs in files.values():
    for r in rs:
        if r["고유 키워드"] not in STRIP and r["키워드 타입"] not in ("", "미분류"):
            BT[r["고유 키워드"]][r["키워드 타입"]] += 1
n = collections.Counter()
stripped = collections.Counter()
retyped = 0
for (s, w), rs in files.items():
    for r in rs:
        base = ""
        if r["고유 키워드"] in STRIP:
            old = r["고유 키워드"]
            r["고유 키워드"], base = STRIP[old]
            stripped[old] += 1
            bt = BT.get(r["고유 키워드"])
            if bt and r["키워드 타입"] != bt.most_common(1)[0][0]:
                r["키워드 타입"] = bt.most_common(1)[0][0]; retyped += 1
        r["행위"] = actlib.pick(HAND, r["매핑 ID"], r["고유 키워드"],
                              r["표준 요구조건"], r["정답"], default=base)
        if r["행위"]: n[r["행위"]] += 1
    fn = [k for k in rs[0].keys() if k != "행위"]
    fn.insert(fn.index("고유 키워드") + 1, "행위")
    with open(f"{B}/{s}{w}.csv", "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=fn); wr.writeheader(); wr.writerows(rs)
print(f"행위: {sum(n.values())}자리 / {len(n)}종 — " + " · ".join(f"{k} {v}" for k, v in n.most_common()))
if STRIP: print(f"   꼬리말 떼어낸 키워드 {len(stripped)}개 / {sum(stripped.values())}자리 (타입을 실체 쪽으로 고친 행 {retyped}개)"
                + (f" (목록 {len(STRIP)}개 중)" if len(stripped) != len(STRIP) else ""))
