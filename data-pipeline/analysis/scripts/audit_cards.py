# -*- coding: utf-8 -*-
"""카드 전수 점검 — 사람이 봐야 할 것만 골라 analysis/CARD_SUSPECT.csv 로 낸다.
   규칙
    A 오답 문장 관계 의심 : 오답 보기에서만, 한 회차에서만 나왔는데 그 키워드가 정답덱에도 있다
    B 종류 불일치       : 요구조건이 기대하는 종류와 정답의 타입이 다르다 (제도 자리에 사건 이름 등)
    D 답이 갈린다        : 같은 키워드·요구조건에 정답이 둘 이상
    E 연쇄 보류          : B→C 카드가 없어 아직 못 바꾼 것 (hand 목록)
   --mark 를 붙이면 검토 웹(review_edits.json)에 '재검토' 로 표시한다."""
import csv, json, os, sys, re, collections, hashlib
B = os.path.expanduser("~/mnt/historyk/data-pipeline"); O = f"{B}/sources/original"
rows = []
for fn in ("all.csv", "all_wrong.csv"):
    for r in csv.DictReader(open(f"{O}/{fn}", encoding="utf-8-sig")):
        r["_덱"] = "정답덱" if fn == "all.csv" else "오답풀"; rows.append(r)
# 학습 대상만 본다 — 학습등급 '참고'(오답 보기에 한 번만 나온 키워드)와 학습제외는 뺀다
live = [r for r in rows if not r.get("학습제외") and (r.get("학습등급") or "필수") == "필수" and r["키워드"] != "[사진]"]
TOP = {}
for r in rows:
    t = r["타입"]
    if t and t != "미분류": TOP.setdefault(r["키워드"], t.split(">")[0])
ans_deck = {r["키워드"] for r in rows if r["_덱"] == "정답덱"}
ANSUSE = collections.Counter()
for r in rows: ANSUSE[r["정답"]] += len(r["매핑 ID"].split())
EXPECT = {"촉발/관련 사건": {"사건", "개혁"}, "해당 제도/기구": {"제도", "단체", "개혁"}, "소속 단체/부대": {"단체"},
          "문화유산/양식": {"문화"}, "체결 조약/법령": {"제도"}, "관련 지역/장소": {"장소", "문화"},   # 건축물은 문화>유산 타입이지만 장소 답이 된다
          "주도/관련 인물": {"인물"}, "종교/사상": {"문화"}, "대립 상대": {"단체"}}
HOLDCHAIN = json.load(open(f"{B}/analysis/chain_pending.json", encoding="utf-8")) if os.path.exists(f"{B}/analysis/chain_pending.json") else []
# 사람이 이미 '확인 완료' 로 본 카드는 목록에서 뺀다
DONE = set()
_sp = f"{B}/analysis/review_edits.json"
if os.path.exists(_sp):
    for _e in json.load(open(_sp, encoding="utf-8"))["entries"].values():
        if _e.get("status") == "확인 완료":
            for _v in (_e["before"], _e.get("after") or _e["before"]):
                DONE.add((_v["키워드"], _v["요구조건"], _v["정답"]))
g = collections.defaultdict(set)
for r in live: g[(r["키워드"], r["요구조건"])].add(r["정답"])
out = []
def add(r, code, why): out.append({"사유코드": code, "사유": why,
                                   "이미 확인": "Y" if (r["키워드"], r["요구조건"], r["정답"]) in DONE else "",
                                   "덱": r["_덱"], "키워드": r["키워드"],
                                   "타입": r["타입"], "요구조건": r["요구조건"], "세부": r["세부"],
                                   "정답": r["정답"], "출제횟수": len(r["매핑 ID"].split()), "매핑 ID": r["매핑 ID"]})
for r in live:
    ids = r["매핑 ID"].split()
    if r["_덱"] == "오답풀" and len(ids) == 1 and r["키워드"] in ans_deck and ANSUSE[r["정답"]] <= 1:
        add(r, "A", "오답 보기 한 번뿐이고 그 답이 다른 어디에도 안 나온다 — 문장이 사실인지 확인 필요")
    t = TOP.get(r["정답"])
    exp = EXPECT.get(r["요구조건"])
    if t and exp and t not in exp:
        add(r, "B", f"요구조건은 {r['요구조건']} 인데 정답 타입은 {t}")
for (k, q), a in g.items():
    if len(a) > 1:
        for r in live:
            if (r["키워드"], r["요구조건"]) == (k, q): add(r, "D", "같은 키워드·요구조건에 답이 " + str(len(a)) + "개")
for e in HOLDCHAIN:
    for r in live:
        if r["키워드"] == e["키워드"] and r["정답"] == e["정답"]: add(r, "E", e["메모"])
seen = set(); uniq = []
for o in out:
    k = (o["키워드"], o["요구조건"], o["정답"], o["사유코드"])
    if k in seen: continue
    seen.add(k); uniq.append(o)
uniq.sort(key=lambda o: (o["사유코드"], -o["출제횟수"], o["키워드"]))
P = f"{B}/analysis/CARD_SUSPECT.csv"
with open(P, "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(uniq[0].keys())); w.writeheader(); w.writerows(uniq)
c = collections.Counter(o["사유코드"] for o in uniq)
new = [o for o in uniq if not o["이미 확인"]]
print("검토 후보", len(uniq), dict(c), f"— 그중 아직 안 본 것 {len(new)}장", "->", P.split("/data-pipeline/")[-1])
if "--mark" in sys.argv:
    SP = f"{B}/analysis/review_edits.json"; d = json.load(open(SP, encoding="utf-8")); E = d["entries"]
    idmap = {}
    for r in rows: idmap[(r["키워드"], r["요구조건"], r["정답"])] = r
    n = 0
    for o in uniq:
        if o["이미 확인"]: continue          # 예전에 사람이 확인 완료로 본 카드는 다시 올리지 않는다
        key3 = (o["키워드"], o["요구조건"], o["정답"]); r = idmap[key3]
        kid = hashlib.sha1("|".join(key3).encode()).hexdigest()[:12]
        vals = {f: r[f] for f in ("키워드", "타입", "요구조건", "세부", "정답", "연월일")}
        note = f"[{o['사유코드']}] {o['사유']}"
        e = E.get(kid)
        if e is None:                                  # 같은 카드를 가리키는 기록이 다른 열쇠로 있을 수 있다
            mp = set(r["매핑 ID"].split())
            for k2, e2 in E.items():
                if mp & set(e2.get("maps", [])) and key3 in (
                        tuple(e2["before"][f] for f in ("키워드","요구조건","정답")),
                        tuple((e2.get("after") or e2["before"])[f] for f in ("키워드","요구조건","정답"))):
                    kid, e = k2, e2; break
        if e:
            if e.get("status") == "확인 완료": continue          # 사람이 이미 본 것은 건드리지 않는다
            e["status"] = "재검토"; e["note"] = note; e["after"] = vals; e["before"] = e.get("before", vals)
        else:
            E[kid] = {"before": vals, "after": vals, "maps": r["매핑 ID"].split(), "status": "재검토",
                      "note": note, "history": []}
        n += 1
    json.dump(d, open(SP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"검토 웹에 '재검토' 표시 {n}건")
