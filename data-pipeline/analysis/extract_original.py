#!/usr/bin/env python3
"""sources/handchecked/NN.json 에서 문항 원문만 떼어 sources/original/NN.json 으로 쓴다.

   원본은 `sources/handchecked/NN.json` 하나다 (K 가 쓴 회차 분석).
   거기서 분석 필드(form·type·passage·passage-analyze·analyze·years)를 뺀 것이 `original` 이다.
   2026-10-07 에 일원화했다 — 전에는 두 벌을 각각 손으로 고쳐서 62회 38번이 조용히 갈라졌다.

   **원문을 고칠 일이 있으면 `handchecked` 를 고친다.** `original` 을 고치면 다음 실행에서 덮어써진다.
   내용이 바뀌면 아래에서 회차·문항·필드를 찍는다 — 의도한 교정인지 반드시 확인한다.

   `run_all.sh` 의 첫 단계다. 단독 실행: python3 analysis/extract_original.py [--check]
     --check  쓰지 않고 달라지는 것만 보여준다
"""
import json, glob, os, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC  = os.path.join(BASE, "sources", "handchecked")
OUT  = os.path.join(BASE, "sources", "original")

KEEP = ["number", "score", "question", "passage-origin",
        "statements", "timeline", "options", "answer", "actual-answer"]
# 떼어내는 분석 필드: form · type · passage · passage-analyze · analyze · years

def build(path):
    out = []
    for q in json.load(open(path, encoding="utf-8")):
        out.append({k: q[k] for k in KEEP if k in q and q[k] not in (None, "", [], {})})
    return out

def main():
    check = "--check" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    total = wrote = 0
    changed = []
    for f in sorted(glob.glob(os.path.join(SRC, "*.json")),
                    key=lambda p: int(os.path.basename(p)[:-5])):
        sess = os.path.basename(f)[:-5]
        new = build(f)
        p = os.path.join(OUT, f"{sess}.json")
        old = json.load(open(p, encoding="utf-8")) if os.path.exists(p) else None
        if old != new:
            o = {q["number"]: q for q in (old or [])}
            for q in new:                                   # 무엇이 달라졌는지 찍는다
                a = o.get(q["number"])
                for k in KEEP:
                    if (a or {}).get(k) != q.get(k):
                        changed.append(f"{sess}회 {q['number']}번 {k}")
            for n in set(o) - {q["number"] for q in new}: changed.append(f"{sess}회 {n}번 문항 없어짐")
        if not check:
            with open(p, "w", encoding="utf-8") as fp:
                json.dump(new, fp, ensure_ascii=False, indent=2); fp.write("\n")
            wrote += 1
        total += len(new)
    print(f"원문 추출: {total}문항 / {len(glob.glob(os.path.join(SRC,'*.json')))}회차" + ("" if check else f" -> {wrote}개 파일"))
    if changed:
        print(f"   ! 내용이 바뀐 자리 {len(changed)}곳 — 의도한 교정인지 확인한다")
        for c in changed[:20]: print(f"     {c}")
    else:
        print("   내용 변화 없음 (handchecked 와 original 이 맞다)")

if __name__ == "__main__":
    main()
