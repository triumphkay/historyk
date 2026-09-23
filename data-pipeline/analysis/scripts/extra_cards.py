"""기출에 없는 연결 고리 카드를 더한다 (analysis/extra_cards.json).
   A→B→C 로 쪼갤 때 중간 관계가 기출에 없으면 여기에 손으로 적는다.
   매핑 ID 가 없으므로 출제형태는 '추가' 로 적어 기출 카드와 구분한다."""
import csv, json, os
B = os.path.expanduser("~/mnt/historyk/data-pipeline"); O = f"{B}/sources/original"
P = f"{B}/analysis/extra_cards.json"
X = json.load(open(P, encoding="utf-8")) if os.path.exists(P) else []
if X:
    p = f"{O}/all.csv"
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig")))
    fields = list(rows[0].keys())
    have = {(r["키워드"], r["요구조건"], r["정답"]) for r in rows}
    n = 0
    for i, x in enumerate(X, 1):
        k = (x["키워드"], x["요구조건"], x["정답"])
        if k in have: continue
        r = {f: "" for f in fields}
        r.update({"고유넘버": f"X{i:04d}", "키워드": x["키워드"], "타입": x.get("타입", "미분류"),
                  "요구조건": x["요구조건"], "세부": x.get("세부", "-"), "정답": x["정답"],
                  "연월일": x.get("연월일", ""), "매핑 ID": "", "출제형태": "추가"})
        rows.append(r); n += 1
    with open(p, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=fields); w.writeheader(); w.writerows(rows)
    print(f"추가 카드 {n}장 (목록 {len(X)}장)")
