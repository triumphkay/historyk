# -*- coding: utf-8 -*-
"""카드마다 오답 후보(최대 8개)를 굳혀 analysis/distractors.json 에 둔다. 문제는 이 풀에서만 고른다.
   대상은 학습등급 '필수' 카드만이다 ('참고' 는 문제로 안 내므로 풀도 안 만든다).
   - 이미 있는 카드는 건드리지 않는다 (사람이 고친 것을 지키기 위해)
   - 새로 생긴 카드만 자동으로 만들고, 이상해 보이면 '검토 필요' 로 표시한다
   - 없어진 카드(키워드를 바꾸거나 합친 것)는 지우지 않고 '_사라짐' 으로 옮겨 알려 준다
   상태: 자동 (문제 없어 보임) / 검토 필요 / 확인 (사람이 봤음)
   python3 distpool.py          새 카드만 추가
   python3 distpool.py --redo   '확인' 이 아닌 카드는 다시 만든다 (규칙을 고친 뒤)
   python3 distpool.py --flagged '검토 필요' 카드만 다시 만든다"""
import sys, os, json, random, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiz as Q
N = 8
P = Q.DISTP
old = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else {}
gone = old.pop("_사라짐", {})
redo = "--redo" in sys.argv
flagged = "--flagged" in sys.argv        # '검토 필요' 카드만 다시 만든다 (규칙을 고친 뒤)
today = datetime.date.today().isoformat()
def flags(card, pools):
    out = []
    for a, xs in pools.items():
        if len(xs) < 4 and a not in Q.PREHIST: out.append(f"보기 {len(xs)}개")
        Y = Q.year_of(a)
        if Y is None or a in Q.PREHIST: continue
        # 나라·왕·시대를 묻는 문제는 먼 나라/왕이 보기로 나오는 것이 정상, 신분·종교는 연도가 뜻이 없다
        if Q.kind(a, card["요구조건"]) in ("왕", "나라·시대", "정부") or card["요구조건"] in ("신분/사회", "종교/사상"): continue
        lim = 400 if Y < 1850 else 60
        far = [x for x, s in xs if s != "기출" and Q.year_of(x) is not None and abs(Q.year_of(x) - Y) > lim]
        if far: out.append("먼 보기: " + ", ".join(far))
    return out
new = {}; add = keep = 0
# 정답덱 카드 + 오답풀에만 있는 카드 (같은 키워드|요구조건|정답이면 한 장)
_seen = {Q.card_key(c) for c in Q.study}
ALL = list(Q.study) + [c for c in Q.studyw if Q.card_key(c) not in _seen and not _seen.add(Q.card_key(c))]
for c in ALL:
    k = Q.card_key(c)
    if k in old and not (redo and old[k].get("상태") != "확인") and not (flagged and old[k].get("상태") == "검토 필요"):
        new[k] = old[k]; keep += 1; continue
    if k in gone and gone[k].get("상태") == "확인":
        new[k] = gone.pop(k); keep += 1; continue
    rng = random.Random(k)                                      # 카드마다 같은 결과
    pools = {}
    for a in Q.parts(c["정답"]):
        ds, ss = Q.auto_build(c, n=N, rng=rng, target=a)
        xs = [[d, s] for d, s in zip(ds, ss)]
        Y = Q.year_of(a)
        if Y is not None and a not in Q.PREHIST:               # 먼 보기는 빼도 4개가 남으면 뺀다
            lim = 400 if Y < 1850 else 60
            ok = [x for x in xs if x[1] == "기출" or Q.year_of(x[0]) is None or abs(Q.year_of(x[0]) - Y) <= lim]
            if len(ok) >= 4: xs = ok
        pools[a] = xs
    f = flags(c, pools)
    new[k] = {"보기": pools, "상태": "검토 필요" if f else "자동", "사유": f, "만든날": today}
    add += 1
lost = {k: v for k, v in old.items() if k not in new}
gone.update(lost)
if gone: new["_사라짐"] = gone
json.dump(new, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
st = {}
for k, v in new.items():
    if k != "_사라짐": st[v["상태"]] = st.get(v["상태"], 0) + 1
print(f"오답 풀: 카드 {len(new) - (1 if gone else 0)}장 (정답덱 {len(Q.study)} + 오답풀만 {len(ALL) - len(Q.study)}) (유지 {keep} · 새로 {add}) / 상태 {st} / 사라진 카드 {len(gone)}장")
