# -*- coding: utf-8 -*-
"""'해당 시대/국가' 를 '해당 국가' 와 '해당 시대' 로 가른 것에 맞춰 손으로 만든 파일들을 옮긴다.
   한 번만 돌리면 된다 (2026-09-23). 요구조건을 키로 쓰는 파일이 다섯이다.
     analysis/req_hand.json · exclude_hand.json · extra_cards.json · distractors.json · review_edits.json"""
import json, os, re, sys, shutil, datetime
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES, SPAN
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
OLD = "해당 시대/국가"
PRE = {"구석기", "신석기", "청동기", "철기"}
def first(a):
    xs = a.split("·")
    return xs[0] if len(xs) > 1 and all(len(x) >= 2 for x in xs) else a
def is_ruler(a):
    t = a.split()
    if not t or t[0] not in STATES: return False
    return any((t[0], " ".join(t[i:])) in SPAN for i in range(1, len(t)))
def era(a):
    a = first(a)
    if a in PRE: return "선사"
    if re.search(r"(정부|군정기|내각)$", a): return "정부"
    if a.split()[0] in ("일제강점기",): return "시대"
    if is_ruler(a): return "왕"
    if a in STATES or re.search(r"가야$", a): return "나라"
    if a.split()[0] in STATES: return "시대"
    return ""
RH = json.load(open(f"{B}/analysis/req_hand.json", encoding="utf-8"))
def sub_of(kw, ans):
    h = RH.get(f"{kw}|{OLD}|{ans}")
    return h if h else era(ans)
def split(kw, ans):
    s = sub_of(kw, ans)
    return ("해당 국가", "-") if s == "나라" else ("해당 시대", s)
n = {}
def bak(p):
    shutil.copyfile(p, p + ".bak-reqsplit")
# ① req_hand.json — 키가 '키워드|요구조건|정답', 값이 세부
p = f"{B}/analysis/req_hand.json"; bak(p)
new = {}; c = 0
for k, v in RH.items():
    parts = k.split("|")
    if len(parts) == 3 and parts[1] == OLD:
        req, sub = ("해당 국가", "-") if v == "나라" else ("해당 시대", v)
        new[f"{parts[0]}|{req}|{parts[2]}"] = sub; c += 1
    else: new[k] = v
json.dump(dict(sorted(new.items())), open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["req_hand"] = c
# ② exclude_hand.json
p = f"{B}/analysis/exclude_hand.json"; bak(p)
ex = json.load(open(p, encoding="utf-8")); c = 0
for e in ex:
    if e.get("요구조건") == OLD:
        e["요구조건"] = split(e["키워드"], e["정답"])[0]; c += 1
json.dump(ex, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["exclude_hand"] = c
# ③ extra_cards.json
p = f"{B}/analysis/extra_cards.json"; bak(p)
xc = json.load(open(p, encoding="utf-8")); c = 0
for x in xc:
    if x.get("요구조건") == OLD:
        x["요구조건"], x["세부"] = split(x["키워드"], x["정답"]); c += 1
json.dump(xc, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["extra_cards"] = c
# ④ distractors.json — 키가 '키워드|요구조건|정답'
p = f"{B}/analysis/distractors.json"; bak(p)
D = json.load(open(p, encoding="utf-8")); new = {}; c = 0
for k, v in D.items():
    parts = k.split("|")
    if len(parts) == 3 and parts[1] == OLD:
        new[f"{parts[0]}|{split(parts[0], parts[2])[0]}|{parts[2]}"] = v; c += 1
    else: new[k] = v
if "_사라짐" in new:
    g = new["_사라짐"]; g2 = {}
    for k, v in g.items():
        parts = k.split("|")
        g2[f"{parts[0]}|{split(parts[0], parts[2])[0]}|{parts[2]}" if len(parts) == 3 and parts[1] == OLD else k] = v
    new["_사라짐"] = g2
json.dump(new, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True); n["distractors"] = c
# ⑤ review_edits.json — before/after 안의 요구조건·세부
p = f"{B}/analysis/review_edits.json"; bak(p)
d = json.load(open(p, encoding="utf-8")); c = 0
def fix(v):
    global c
    if v and v.get("요구조건") == OLD:
        v["요구조건"], v["세부"] = split(v["키워드"], v["정답"]); c += 1
for e in list(d.get("entries", {}).values()) + list(d.get("dropped", {}).values()):
    fix(e.get("before")); fix(e.get("after"))
    for h in e.get("history", []): fix(h.get("before")); fix(h.get("after"))
json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1); n["review_edits"] = c
print("요구조건 가르기 반영:", n)
