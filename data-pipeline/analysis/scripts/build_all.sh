#!/bin/sh
# json(sources/handchecked) → 카드 → 오답 → 질문 → 앱 DB(output/historyk.db) 를 차례로 다시 만든다 (D-10, 11-13).
# 옛 run_all.sh 는 canonical/store.py export 로 옛 DB 를 같은 자리에 쓴다 — 둘 중 하나만 쓴다.
set -e
cd "$(dirname "$0")/../.."
for v in fields excerpt years type rules match; do python3 analysis/scripts/verify_$v.py | tail -1; done
python3 analysis/scripts/build_cards.py | tail -3
python3 analysis/scripts/build_image_cards.py | tail -1
python3 analysis/scripts/c3_carry.py | tail -1
python3 analysis/scripts/build_distractors.py | tail -4
python3 analysis/scripts/build_questions.py | head -2
python3 analysis/scripts/build_app_db.py
