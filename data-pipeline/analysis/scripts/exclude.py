"""학습에서 뺄 카드 표시 (지우지 않는다 — 연표·커버리지 계산에는 원자료가 필요하다).
   analysis/exclude_hand.json : [{"키워드","요구조건","정답","사유"}]  (요구조건·정답은 생략 가능 = 전부)
   all.csv / all_wrong.csv 에 '학습제외' 칸을 더한다. 문제 생성기는 이 칸이 비어 있는 카드만 쓴다."""
import csv, json, os
B = os.path.expanduser("~/mnt/historyk/data-pipeline"); O = f"{B}/sources/original"
HP = f"{B}/analysis/exclude_hand.json"
H = json.load(open(HP, encoding="utf-8")) if os.path.exists(HP) else []
def hit(r, e):
    return (r["키워드"] == e["키워드"]
            and e.get("요구조건", r["요구조건"]) == r["요구조건"]
            and e.get("정답", r["정답"]) == r["정답"])
used = set()
excluded = []
for fn in ["all.csv", "all_wrong.csv"]:
    rows = list(csv.DictReader(open(f"{O}/{fn}", encoding="utf-8-sig")))
    n = 0
    for r in rows:
        r["학습제외"] = ""
        for i, e in enumerate(H):
            if hit(r, e):
                r["학습제외"] = e.get("사유", "제외"); used.add(i); n += 1; excluded.append(r); break
    with open(f"{O}/{fn}", "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    print(f"{fn}: 학습제외 {n}장")
miss = [e["키워드"] for i, e in enumerate(H) if i not in used]
if miss: print("  ! 목록에 있는데 카드가 없다:", miss)

# 학습에서 뺀 카드는 검토 웹에서도 '확인 완료' 로 내려 목록을 어지럽히지 않는다
SP = f"{B}/analysis/review_edits.json"
if os.path.exists(SP):
    store = json.load(open(SP, encoding="utf-8")); E = store["entries"]
    ident = lambda r: (r["키워드"], r.get("행위","") or "", r["요구조건"], r["정답"])
    done = 0
    for r in excluded:
        for k, e in E.items():
            if set(r["매핑 ID"].split()) & set(e.get("maps", [])) and ident(r) in (
                    ident(e["before"]), ident(e.get("after") or e["before"])):
                if e.get("status") != "확인 완료":
                    e["status"] = "확인 완료"
                    e["note"] = ("학습제외: " + r["학습제외"] + "\n" + (e.get("note") or "")).strip()
                    done += 1
                break
    if done:
        json.dump(store, open(SP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"  검토 웹에서 '확인 완료' 로 내린 카드 {done}장")
