#!/bin/sh
# K 판정 파일(커밋하지 않는 것)의 날짜별 사본을 만든다 (정리 7단계, 12-17). 인자: 보관 폴더(기본 ~/historyk-decisions-backup — 저장소 밖).
set -e
cd "$(dirname "$0")/../../.."
T=${1:-$HOME/historyk-decisions-backup}/$(date +%Y-%m-%d_%H%M); mkdir -p "$T"
cp data-pipeline/hardcodes/review-decisions.json data-pipeline/analysis/distractor-review.tsv "$T"/
echo "판정 파일 사본: $T"
