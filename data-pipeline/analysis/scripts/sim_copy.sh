#!/bin/sh
# 데이터 세션 도구 (11-18). 고치기 전에 data-pipeline 을 복사본에 떠서 시험한다 — 진짜 폴더는 결과를 본 뒤에 고친다.
#   sh data-pipeline/analysis/scripts/sim_copy.sh simZ   → $HOME/simZ/data-pipeline (_waste·sources/pdf·_scratch 는 빼고, _scratch 의 json 만)
# 복사본에서: sh <복사본>/analysis/scripts/run_full.sh <복사본> /tmp/out_Z  → cmp_opts.py 로 진짜 output 과 오답을 견준다
SRC=$(cd "$(dirname "$0")/../../.." && pwd)   # 저장소 뿌리 (historyk)
d=$HOME/$1; rm -rf "$d"; mkdir -p "$d"
(cd "$SRC" && tar cf - --exclude=data-pipeline/_waste --exclude=data-pipeline/sources/pdf --exclude=data-pipeline/analysis/_scratch data-pipeline) | (cd "$d" && tar xf -)
mkdir -p "$d/data-pipeline/analysis/_scratch"; cp "$SRC"/data-pipeline/analysis/_scratch/*.json "$d/data-pipeline/analysis/_scratch/" 2>/dev/null
echo "made $d/data-pipeline"
