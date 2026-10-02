# -*- coding: utf-8 -*-
"""행위를 카드 신원에 넣기로 하면서 (K 결정 2026-10-02) review_edits.json 의 모든 기록에
   '행위' 칸을 더한다. 값은 act_hand.json 에서 그 기록의 전/후 신원으로 각각 찾는다.
   (before 와 after 의 키워드가 다른 기록이 있어 한 값으로 뭉개면 안 된다)
   한 번만 돌린다. 백업: analysis/review_edits.json.bak-actid"""
import json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actlib
D = os.path.expanduser("~/mnt/historyk/data-pipeline")
P = f"{D}/analysis/review_edits.json"
HAND = actlib.load(D)
d = json.load(open(P, encoding="utf-8"))
n = 0
def fill(snap, maps):
    global n
    if snap is None or "행위" in snap: return
    snap["행위"] = actlib.pick(HAND, maps, snap["키워드"], snap["요구조건"], snap["정답"]); n += 1
for store in (d["entries"], d.get("dropped", {})):
    for k, e in store.items():
        mp = e.get("maps", [])
        fill(e.get("before"), mp); fill(e.get("after"), mp)
        for h in e.get("history", []):
            fill(h.get("before"), mp); fill(h.get("after"), mp)
nonempty = sum(1 for e in d["entries"].values() if (e.get("after") or {}).get("행위"))
print(f"행위 칸을 더한 스냅샷 {n}개 / 행위가 있는 기록 {nonempty}건")
if "--apply" in sys.argv:
    shutil.copyfile(P, P + ".bak-actid")
    json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print("썼다.")
else:
    print("--apply 를 붙이면 실제로 쓴다.")
