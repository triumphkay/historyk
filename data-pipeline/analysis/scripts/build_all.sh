#!/bin/sh
# json(sources/handchecked) → 카드 → 오답 → 질문 → 앱 DB(output/historyk.db) 를 차례로 다시 만든다 (D-10, 11-13).
# 옛 파이프라인(canonical·review-web·run_all.sh)은 11-16 에 _waste 로, 12-17 에 루트 _archive/old-pipeline-2026-11-16/ 로 옮겼다. 옛 카드에서 가져오는 값은 analysis/old-cards-snapshot.json 에서 읽는다.
set -e
cd "$(dirname "$0")/../.."
for v in fields excerpt years type cat rules match; do python3 analysis/scripts/verify_$v.py | tail -1; done
python3 analysis/scripts/build_cards.py | tail -3
python3 analysis/scripts/build_image_cards.py | tail -1
python3 analysis/scripts/c3_carry.py | tail -1
python3 analysis/scripts/build_questions.py > /dev/null   # 1차 — 오답 생성기가 2형 질문 꼴(`~한 왕은?`)을 읽는다 (K 11-18)
python3 analysis/scripts/build_distractors.py | tail -4
python3 analysis/scripts/build_questions.py | head -2     # 2차 — 1형 질문 끝말이 오답을 읽는다 (K 11-18)
python3 analysis/scripts/build_app_db.py
python3 analysis/scripts/verify_output.py
