#!/usr/bin/env python3
"""sources/*.json 에서 문제의 원 내용만 뽑아 sources/original/*.json 으로 저장한다.
분석 필드(passage, passage-analyze, analyze, type, form, years)는 가져오지 않는다.
"""
import json, glob, os

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC  = os.path.join(BASE, "sources")
OUT  = os.path.join(SRC, "original")

KEEP = ["number", "score", "question", "passage-origin",
        "statements", "timeline", "options", "answer", "actual-answer"]
DROP = ["form", "type", "passage", "passage-analyze", "analyze", "years"]

def main():
    os.makedirs(OUT, exist_ok=True)
    total = 0
    for f in sorted(glob.glob(os.path.join(SRC, "*.json")),
                    key=lambda p: int(os.path.basename(p)[:-5])):
        sess = os.path.basename(f)[:-5]
        data = json.load(open(f, encoding="utf-8"))
        out = []
        for q in data:
            row = {}
            for k in KEEP:
                if k in q and q[k] not in (None, "", [], {}):
                    row[k] = q[k]
            out.append(row)
        p = os.path.join(OUT, f"{sess}.json")
        with open(p, "w", encoding="utf-8") as fp:
            json.dump(out, fp, ensure_ascii=False, indent=2)
            fp.write("\n")
        total += len(out)
        print(f"  {sess}.json  {len(out)}문항")
    print(f"\n총 {total}문항 -> {OUT}")

if __name__ == "__main__":
    main()
