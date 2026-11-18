#!/bin/sh
# 데이터 세션 도구 (11-18). 키워드 목록표 → 검사 → build_all → 검출기를 한 번에 돌리고 결과·output·DB 덤프를 한 폴더에 모은다.
#   sh data-pipeline/analysis/scripts/run_full.sh <data-pipeline 경로> /tmp/out_X   (진짜 폴더에 돌린 뒤에는 analysis/c3-carry.json 을 HEAD 것으로 되돌린다 — CLAUDE.md)
cd "$1" || exit 1
mkdir -p "$2"
for s in a b c; do python3 analysis/scripts/build_registry_$s.py > "$2/registry_$s.txt" 2>&1; done
for v in fields excerpt years type cat rules match; do python3 analysis/scripts/verify_$v.py > "$2/verify_$v.txt" 2>&1; done
sh analysis/scripts/build_all.sh > "$2/build_all.txt" 2>&1; echo "build_all exit $?" >> "$2/build_all.txt"
for d in act cond desc kfix missing missing_action missing_cross reverse; do python3 analysis/scripts/detect_$d.py > "$2/detect_$d.txt" 2>&1; echo "exit $?" >> "$2/detect_$d.txt"; done
cp analysis/keyword-registry-draft.tsv "$2/"
cp output/*.json "$2/"
python3 - "$2" <<'PY'
import sqlite3,sys,os
db=sqlite3.connect('file:output/historyk.db?mode=ro',uri=True)
with open(os.path.join(sys.argv[1],'db_dump.sql'),'w') as w:
    for l in db.iterdump(): w.write(l+'\n')
PY
