#!/bin/sh
# 결과 DB 의 사본과 요약을 release/ 에 남긴다 (정리 2단계, 12-17).
# DB 는 git 에 넣지 않는다(.gitignore) — release/MANIFEST.tsv(날짜·git 커밋·카드 수·sha256)만 커밋한다.
set -e
cd "$(dirname "$0")/../../.."
python3 data-pipeline/analysis/scripts/verify_output.py | tail -1
D=$(date +%Y-%m-%d_%H%M); C=$(git rev-parse --short HEAD)
cp data-pipeline/output/historyk.db release/historyk-$D-$C.db
S=$(shasum -a 256 release/historyk-$D-$C.db | cut -c1-12)
N=$(sqlite3 release/historyk-$D-$C.db 'select count(*) from cards')
[ -f release/MANIFEST.tsv ] || printf '날짜\tgit\t카드 수\tsha256(12)\t파일\n' > release/MANIFEST.tsv
printf '%s\t%s\t%s\t%s\thistoryk-%s-%s.db\n' "$D" "$C" "$N" "$S" "$D" "$C" >> release/MANIFEST.tsv
echo "release/historyk-$D-$C.db 저장 ($N 장)"
