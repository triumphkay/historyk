# -*- coding: utf-8 -*-
"""2026-10-02 '핵심 행위 보완' 으로 바꾼 키워드 47개를 되돌리고, 꼬리말을 '행위' 값으로 옮긴다. (K 결정 2026-10-02)

   키워드는 실체의 이름만 두고(훈련도감), 그 카드가 묻는 행위는 카드의 '행위' 칸에 적는다(창설).
   같은 실체가 '훈련도감' 과 '훈련도감 창설' 로 갈라지지 않게 하려는 것이다.
   한 번만 돌리는 스크립트다. 결과:
     - analysis/review_edits.json   후 상태의 키워드를 되돌리고 되돌린 기록을 history 에 남긴다
     - analysis/types_hand.json     바뀐 이름에 달렸던 타입을 원래 이름으로 옮기고 바뀐 이름은 지운다
     - analysis/act_hand.json       키워드|요구조건|정답 -> 행위
   되돌리는 백업: analysis/*.bak-revertact"""
import csv, json, os, re, shutil, sys, time

D = os.path.expanduser("~/mnt/historyk/data-pipeline")
A = f"{D}/analysis"
MD = f"{D}/sources/original/EVENT_KEYWORD_APPLIED_2026-10-02.md"
APPLY = "--apply" in sys.argv

# 꼬리말만 떨어지지 않는 세 건 — 이름까지 손본 것이라 돌릴 이름을 따로 정한다 (K 보고 대상)
SPECIAL = {
    "한양의 남경 승격":   ("남경", "승격"),
    "고려 과거제 도입":   ("과거제", "도입"),
    # 경기도한정 -> 경기도 는 이름 고침이라 그대로 두고 '시행' 만 떼낸다
    "경기도 대동법 시행": ("경기도 대동법", "시행"),
}

txt = open(MD, encoding="utf-8").read()
PAIRS = []   # (바뀐 이름, 돌릴 이름, 행위, 정답)
for m in re.finditer(r"^\|\s*[0-9a-f]{12}\s*\|\s*[0-9a-f]{12}\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$", txt, re.M):
    old, new, ans = m.group(1), m.group(2), m.group(3)
    if new in SPECIAL:
        back, act = SPECIAL[new]
    elif new.startswith(old):
        back, act = old, new[len(old):].strip()
    else:
        print(f"!! 꼬리말을 못 가름: {old} -> {new}"); continue
    PAIRS.append((new, back, act, ans))
print(f"대응표 {len(PAIRS)}건")

# ── 1. 바뀐 이름이 지금 어느 카드에 붙어 있는지 (요구조건을 알아야 행위 키를 만든다)
cards = []
for fn in ("all.csv", "all_wrong.csv"):
    for r in csv.DictReader(open(f"{D}/sources/original/{fn}", encoding="utf-8-sig")):
        cards.append(r)
ACT = {}
missing = []
for new, back, act, ans in PAIRS:
    hit = [r for r in cards if r["키워드"] == new]
    if not hit: missing.append(new); continue
    for r in hit:
        ACT[f"{back}|{r['요구조건']}|{r['정답']}"] = act
if missing: print(f"지금 카드에 없는 이름 {len(missing)}건: {missing}")

# ── 2. review_edits.json 되돌리기
P = f"{A}/review_edits.json"
store = json.load(open(P, encoding="utf-8"))
NEW2BACK = {new: back for new, back, _, _ in PAIRS}
reverted, ids = 0, []
for k, e in store["entries"].items():
    a = e.get("after") or {}
    if a.get("키워드") not in NEW2BACK: continue
    hist = e.get("history") or []
    tail = [h for h in hist if "핵심 행위 보완" in (h.get("reason") or "")]
    if not tail:
        print(f"!! 10-02 기록이 없는 항목: {k} {a.get('키워드')}"); continue
    back = NEW2BACK[a["키워드"]]
    before_now = dict(a)
    a["키워드"] = back
    hist.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                 "before": before_now, "after": dict(a),
                 "status": e.get("status", "확인 완료"), "note": e.get("note", ""),
                 "reason": "행위 칸 도입에 따라 키워드를 실체 이름으로 되돌림 (꼬리말은 act_hand.json 의 행위로 옮김)"})
    e["history"] = hist
    reverted += 1; ids.append((k, back))
print(f"review_edits 되돌림 {reverted}건")

# ── 3. types_hand.json 정리
TP = f"{A}/types_hand.json"
TH = json.load(open(TP, encoding="utf-8"))
moved, dropped = 0, 0
for new, back, _, _ in PAIRS:
    if new in TH:
        if back not in TH: TH[back] = TH[new]; moved += 1
        del TH[new]; dropped += 1
print(f"types_hand: 원래 이름으로 옮김 {moved} · 바뀐 이름 지움 {dropped}")

# ── 4. act_hand.json
AP = f"{A}/act_hand.json"
old_act = json.load(open(AP, encoding="utf-8")) if os.path.exists(AP) else {}
old_act.update(ACT)
print(f"act_hand: {len(ACT)}건 기록 (파일 전체 {len(old_act)}건)")

if not APPLY:
    print("\n--apply 를 붙이면 실제로 쓴다. 미리보기:")
    for k, v in sorted(ACT.items())[:8]: print(f"   {k}  ->  {v}")
    raise SystemExit
for p in (P, TP):
    shutil.copyfile(p, p + ".bak-revertact")
json.dump(store, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
json.dump(TH, open(TP, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
json.dump(old_act, open(AP, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
print("썼다.")
