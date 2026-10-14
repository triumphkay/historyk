#!/bin/sh
# 전체 재생성. analysis/scripts 에서 돌린다: sh run_all.sh
# 중간 파일(회차별 CSV)은 ~/hk 에 쌓인다. ~/hk 는 세션마다 사라지는 임시 공간이므로
# 다시 쓸 입력(hand 파일)은 반드시 analysis/ 안에 둔다.
set -e
if [ -f "$(dirname "$0")/../../canonical/cards.sqlite3" ]; then
  echo "최종본 전환 이후 옛 분석으로 운영 데이터를 덮어쓸 수 없습니다. 별도 작업 복사본에서 실행하세요." >&2
  exit 1
fi
cd "$(dirname "$0")"
mkdir -p ~/hk
cp *.py ~/hk/ 2>/dev/null || true
S="57 58 59 60 61 62 63 64 65 66 67 68 69 70 71 72 73 74 75 76 77"
python3 ../extract_original.py                     # handchecked -> sources/original (원문 원본은 handchecked 하나다)
for s in $S; do python3 mkcsv.py $s; done        # 회차 JSON -> 회차 CSV (정답/오답 분리)
python3 mg.py $S                                    # 정답 표기 통일 + 안전한 키워드 병합
python3 mg2.py --apply                           # 키워드 추가 병합
python3 finegrain.py                             # 답의 굵기를 상세한 쪽으로
python3 reqroll.py                               # 요구조건을 상세한 쪽으로
python3 trimdate.py                              # 일 안 하는 연월일 제거
python3 finegrain.py                             # (2차)
python3 ktype.py                                 # 키워드 타입 재산정
python3 rename.py                                # 이름 통일
python3 override.py                              # 손으로 정한 카드 수정 + DROP
python3 kingname.py                              # 왕 이름을 '국가 왕이름' 으로 통일
python3 ktype.py                                 # (2차) 이름이 바뀐 키워드의 타입 다시 산정
python3 dropself.py                              # 자기참조 행 제거
python3 subreq.py                                # 세부 요구조건
python3 requnify.py                              # 같은 답을 해당 시대(왕)·실시한 국왕 둘로 묻는 카드를 실시한 국왕으로 통일
python3 act.py                                   # 행위 칸 (키워드는 실체 이름, 묻는 일은 행위로). 카드 신원에 들어가므로 build_all 앞
python3 hold.py $S | head -3                     # 상태/비고 + sources/original 배포 + HOLD.csv
python3 build_all.py                             # all.csv / all_wrong.csv
python3 imgmap.py                                # 사진 -> 유물별 대표 사진
python3 imglink.py                               # 카드에 사진 연결 + [사진] 카드
python3 extra_cards.py                           # 손으로 더한 연결 고리 카드
python3 card_consolidation.py                   # 승인된 출처별 교정·통합
python3 review_edits_sync.py                     # 검토 기록을 지금 카드에 맞춤 (이름·요구조건이 바뀐 경우)
python3 review_edits.py                          # 검토 웹에서 고친 것 재적용
python3 exclude.py                               # 학습제외 표시
python3 tier.py                                  # 학습등급(필수/참고) 표시
python3 distpool.py                              # 오답 풀 굳히기 -> analysis/distractors.json
python3 build_db.py                              # 카드·문제 DB -> output/historyk.db
python3 order.py                                 # 학습 순서 -> cards.study_order
