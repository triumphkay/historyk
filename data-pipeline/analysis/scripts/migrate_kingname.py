# -*- coding: utf-8 -*-
"""왕 이름 '국가 시기 왕' -> '국가 왕' 통일에 맞춰 손으로 만든 파일들을 옮긴다 (1회용, 2026-09-23)."""
import json, os, sys, shutil
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES, SPAN
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
def norm_one(a):
    t = a.split()
    if len(t) < 3 or t[0] not in STATES: return a
    st = t[0]
    for i in range(1, len(t)):
        tail = " ".join(t[i:])
        if (st, tail) in SPAN: return a if i == 1 else f"{st} {tail}"
    return a
def norm(a):
    if not isinstance(a, str): return a
    xs = a.split("·")
    if len(xs) > 1 and all(len(x) >= 2 for x in xs): return "·".join(norm_one(x) for x in xs)
    return norm_one(a)
n = {}
def bak(p): shutil.copyfile(p, p + ".bak-kingname")
# ① req_hand.json — 키 '키워드|요구조건|정답'
p = f"{B}/analysis/req_hand.json"; bak(p)
d = json.load(open(p, encoding="utf-8")); new = {}; c = 0
for k, v in d.items():
    ps = k.split("|")
    k2 = "|".join([norm(ps[0]), ps[1], norm(ps[2])]) if len(ps) == 3 else k
    if k2 != k: c += 1
    new[k2] = v
json.dump(dict(sorted(new.items())), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["req_hand"] = c
# ② types_hand.json — 키가 키워드
p = f"{B}/analysis/types_hand.json"; bak(p)
d = json.load(open(p, encoding="utf-8")); new = {}; c = 0
for k, v in d.items():
    k2 = norm(k)
    if k2 != k: c += 1
    new[k2] = v
json.dump(dict(sorted(new.items())), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["types_hand"] = c
# ③ exclude_hand.json · extra_cards.json — 키워드·정답 칸
for name in ("exclude_hand.json", "extra_cards.json"):
    p = f"{B}/analysis/{name}"; bak(p)
    d = json.load(open(p, encoding="utf-8")); c = 0
    for e in d:
        for col in ("키워드", "정답"):
            if col in e and e[col] and norm(e[col]) != e[col]: e[col] = norm(e[col]); c += 1
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n[name.split(".")[0]] = c
# ④ distractors.json — 키와 보기 이름
p = f"{B}/analysis/distractors.json"; bak(p)
d = json.load(open(p, encoding="utf-8")); new = {}; c = 0
def fixpool(v):
    global c
    if "보기" not in v: return v
    b2 = {}
    for a, xs in v["보기"].items():
        b2[norm(a)] = [[norm(x), s] for x, s in xs]
    v["보기"] = b2
    return v
for k, v in d.items():
    if k == "_사라짐":
        g = {}
        for k2, v2 in v.items():
            ps = k2.split("|"); nk = "|".join([norm(ps[0]), ps[1], norm(ps[2])]) if len(ps) == 3 else k2
            g[nk] = fixpool(v2)
        new[k] = g; continue
    ps = k.split("|"); nk = "|".join([norm(ps[0]), ps[1], norm(ps[2])]) if len(ps) == 3 else k
    if nk != k: c += 1
    new[nk] = fixpool(v)
json.dump(new, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True); n["distractors"] = c
# ⑤ review_edits.json
p = f"{B}/analysis/review_edits.json"; bak(p)
d = json.load(open(p, encoding="utf-8")); c = 0
def fix(v):
    global c
    if not v: return
    for col in ("키워드", "정답"):
        if v.get(col) and norm(v[col]) != v[col]: v[col] = norm(v[col]); c += 1
for e in list(d.get("entries", {}).values()) + list(d.get("dropped", {}).values()):
    fix(e.get("before")); fix(e.get("after"))
    for h in e.get("history", []): fix(h.get("before")); fix(h.get("after"))
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["review_edits"] = c
# ⑥ hint_trim.json (있으면)
p = f"{B}/analysis/hint_trim.json"
if os.path.exists(p):
    bak(p); d = json.load(open(p, encoding="utf-8")); c = 0
    for e in d:
        for col in ("뺄 단서", "남길 단서", "정답"):
            if e.get(col) and norm(e[col]) != e[col]: e[col] = norm(e[col]); c += 1
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["hint_trim"] = c
print("왕 이름 통일 반영:", n)
