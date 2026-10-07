# 카드 파이프라인

한능검 기출(57~77회)에서 학습 카드를 뽑아 `output/historyk.db` 를 만든다.
**카드 규격은 [CARDS.md](CARDS.md) · 작업 기록은 [CHANGELOG.md](CHANGELOG.md) · 남은 일은 [TODO.md](TODO.md).**
새 회차의 분석을 쓰는 규격은 [SPEC.md](SPEC.md), 검토 웹 사용법은 [review-web/README.md](review-web/README.md).

## 최신 상태 — 행위 분리 이후 기준

이 절은 현재 DB·통합 CSV·행위 처리 코드를 직접 확인한 요약이다. 아래 날짜별 작업 기록은 당시의 수치와 판단을 보존한 이력이며, 서로 다르면 이 요약과 가장 최근 사용자 결정을 우선한다.

| 항목 | 현재 값 |
|---|---:|
| 전체 카드 | 2,621장 |
| 고유 키워드(DB의 keyword 기준) | 2,069개 |
| 학습제외 아님·필수 | 1,829장 |
| 학습제외 아님·참고 | 689장 |
| 학습제외 | 103장 |
| 행위가 있는 카드 / 행위 종류 | 107장 / 34종 |
| 정답 덱 CSV / 오답 풀 CSV | 1,544행 / 1,738행 |

두 덱은 같은 카드를 공유하므로 행 수의 합이 전체 카드 수는 아니다. 이전 기록의 고유 키워드 2,118개는 현재 DB 기준 2,069개로 정정한다.

### 현재 작업 원칙

- 키워드는 실체 이름, 필요한 동작은 별도 **행위** 칸에 저장한다. 표시할 때만 두 값을 합친다.
- 카드 신원은 **키워드 + 행위 + 요구조건 + 정답**이다. 행위가 다르면 같은 답이라도 다른 카드일 수 있다. 설치/폐지, 창립/해소는 빈도로 합치지 않는다.
- 기본 행위의 기준은 `analysis/act_hand.json`이며 우선순위는 **매핑 ID → 키워드|요구조건|정답 → 키워드**다. 꼬리말 분리는 `analysis/act_strip.json`을 사용한다. `act.py`는 `build_all.py`보다 먼저 실행한다.
- 앞선 이름 변경 47건은 이름을 되돌리고 행위 칸으로 이관되었다. 기존 `EVENT_KEYWORD_*` 보고서와 이전/새 ID 표는 당시 이력이며 현재 적용 목록이 아니다.
- 사용자 원문 대조로 끝낸 보류 32건과 질문 문구 변경은 최신 결정을 유지한다. 기존 보류표를 근거로 다시 원상 복구하지 않는다.
- 과거 **남은 103장**은 옛 후보 집계다. 이후 이름 복원·합침·분리·보류 해결이 있었으므로 현재 미완료 수로 인용하지 않는다. **꼬리말 139개 중 36개를 옮겼다는 기록의 나머지 103개와도 서로 다른 집계**다.

### 진행 현황과 다음 작업

**한눈에 보는 최신 현황:** [진행 요약](sources/original/REVIEW_PROGRESS_2026-10-07.md) · [카드 검색 화면](sources/original/REVIEW_STATUS_2026-10-07.html)

- 이번에 추린 텍스트 후속 항목과 대동법 기록 불일치는 처리 완료.
- 기존 이미지 110장 전부 대조 완료. 86종·185개 사진·PDF 38문항 확인 후 현재 연결 116장. [사진별 결과](sources/original/IMAGE_REVIEW_2026-10-07.html). 다음은 이름이 적힌 사진 선택지·지문 사진의 미수집 범위 선별이다.
- IMAGE_MAP 안의 사진 185개는 모두 연결된 카드가 있음을 확인했다. IMAGE_MAP 밖의 사진은 전체 1,050문항에서 추가 선별해야 한다.
- 전체 2,621장의 역사적 정답 전수 검증은 완료하지 않았다. 정확한 미검증 잔여 장수는 아직 미집계다.
- 완료 묶음별 상세 보고서와 저장 위치는 진행 요약에서 확인한다. 과거 보고서의 수치는 당시 기록이다.

**도구 주의:** `analysis/keyword-action-review/apply_confirmed.py` 및 같은 폴더의 1~5차 보고서 생성기는 행위 분리 전 구조를 가정한다. 현 구조에 맞게 고치고 검증하기 전에는 실행하지 않는다. 카드 수정은 현재 행위 지원 검토 웹과 파이프라인 기준으로 한다.

이번 적용에서는 통합 CSV와 DB를 변경했고 출처·메모 보존, 동일 조건의 정답/오답 충돌, 생성 질문 일치와 DB 무결성을 검사했다. 전체 파이프라인 재생성 및 모든 역사적 사실의 전수 검증은 완료한 것이 아니다.


승인된 출처별 교정·통합·분리는 `analysis/card_consolidation.json`에 보존하며 통합 CSV 생성 뒤 검토 기록 반영 전에 적용한다. 이번 교정의 일부 행위도 이 규칙에 저장한다.

---

## 돌리는 법

```sh
cd data-pipeline/analysis/scripts
sh run_all.sh
```

스크립트는 `analysis/scripts/`, 작업본은 `~/hk` 다. **`~/hk` 는 세션마다 사라지는 임시 공간이다.**
`run_all.sh` 가 매번 `~/hk` 를 만들고 스크립트를 복사해 넣으므로 빈 상태에서 돌려도 같은 결과가 나온다.
다시 쓸 입력은 `~/hk` 에 두지 말고 `analysis/` 안에 둔다.

### 단계 (29개)

```
mkcsv.py               회차 JSON -> 회차 CSV (정답/오답 분리)
mg.py                  정답 표기 통일 + 안전한 키워드 병합
mg2.py                 키워드 추가 병합
finegrain.py           답의 굵기를 상세한 쪽으로
reqroll.py             요구조건을 상세한 쪽으로
trimdate.py            일 안 하는 연월일 제거
finegrain.py           (2차)
ktype.py               키워드 타입 재산정
rename.py              이름 통일
override.py            손으로 정한 카드 수정 + DROP
kingname.py            왕 이름을 '국가 왕이름' 으로 통일
ktype.py               (2차) 이름이 바뀐 키워드의 타입 다시 산정
dropself.py            자기참조 행 제거
subreq.py              세부 요구조건
requnify.py            같은 답을 해당 시대(왕)·실시한 국왕 둘로 묻는 카드를 실시한 국왕으로 통일
act.py                 행위 칸 (키워드는 실체 이름, 묻는 일은 행위로). 카드 신원에 들어가므로 build_all 앞
hold.py                상태/비고 + sources/original 배포 + HOLD.csv
build_all.py           all.csv / all_wrong.csv
imgmap.py              사진 -> 유물별 대표 사진
imglink.py             카드에 사진 연결 + [사진] 카드
extra_cards.py         손으로 더한 연결 고리 카드
card_consolidation.py  승인된 출처별 교정·통합
review_edits_sync.py   검토 기록을 지금 카드에 맞춤 (이름·요구조건이 바뀐 경우)
review_edits.py        검토 웹에서 고친 것 재적용
exclude.py             학습제외 표시
tier.py                학습등급(필수/참고) 표시
distpool.py            오답 풀 굳히기 -> analysis/distractors.json
build_db.py            카드·문제 DB -> output/historyk.db
order.py               학습 순서 -> cards.study_order
```

### 검사 (파이프라인 밖, 필요할 때)

```sh
cd analysis/scripts
python3 ver.py NN          # 회차별 검증. 21회차 전부 돌려 1049/1049 를 확인한다
python3 reqaudit.py        # 요구조건 ↔ 정답 전수 검사 → analysis/REQ_AUDIT.csv
                           #   REQAUDIT_SCOPE=must 를 주면 필수 카드만 본다 (기본은 참고까지 전부)
python3 distaudit.py       # 오답 풀 전수 검사 → analysis/DIST_AUDIT.csv
python3 audit_all_cards.py # 카드 전수 점검 → analysis/FULL_CARD_REVIEW_*.csv
python3 qreview.py N S     # 검토용 문제 N개 (시드 S) → QUIZ_REVIEW.csv · qhtml.py 로 .html
python3 quiz.py            # 카드 → 5지선다 (질문 문구·오답 고르기)
```

```sh
python3 data-pipeline/review-web/server.py      # 검토 웹 → http://127.0.0.1:8765
python3 data-pipeline/review-web/test_review.py # 검토 웹 테스트
python3 data-pipeline/analysis/scripts/test_card_consolidation.py
```

---

## 입력

```
sources/NN.json              K가 직접 작성한 분석 (form, asks, analyze, years, statements, actual-answer)
sources/original/NN.json     문항 원문 (question, options, answer)
sources/pdf/                 회차별 PDF (57~77회). 57·59~61·63~69·73·74회는 스캔본(글자 없음)
sources/images/              사진 (13장)
hardcodes/timetable.json     왕·시대 연표 (정답 표기 정규화에 사용)
keywords.txt                 표준 키워드 목록 1,208개
analysis/verified/NN.json    검증을 통과한 분석 — 이것이 정본
analysis/ocr_cache.tgz       스캔본 글자 인식 결과 (다시 인식하지 않도록 보관)
```

---

**지금 쓰는 입력은 `sources/original/NN.json`(원문) 과 `analysis/verified/NN.json`(정본) 둘이다.**
`sources/NN.json` 은 `sources/handchecked/NN.json` 으로 옮겨져 파이프라인에서 빠져 있다.
`conv.py`·`extract_original.py` 는 그 입력을 찾으므로 지금 돌지 않으며, **돌리면 `verified` 의 교정이 날아간다.**
`handchecked` 는 `original` 의 9개 필드를 모두 포함하고 있다 (2026-10-07 확인, 1,050문항 전부 일치).

### 손으로 정한 입력

| 파일 | 지금 | 내용 |
|---|---:|---|
| `analysis/act_hand.json` | 72건 | 행위 값. 키 우선순위는 매핑 ID → 키워드\|요구조건\|정답 → 키워드 |
| `analysis/act_strip.json` | 36건 | 키워드 꼬리말을 행위로 떼어낼 목록 |
| `analysis/types_hand.json` | 1053건 | 키워드 타입. `ktype.py` 보다 먼저 쓴다 |
| `analysis/req_hand.json` | 346건 | 세부. `subreq.py` 보다 먼저 쓴다 |
| `analysis/exclude_hand.json` | 102건 | 학습제외 카드와 사유 |
| `analysis/extra_cards.json` | 4건 | 기출에 없는 연결 고리 카드 (매핑 ID 없음) |
| `analysis/card_consolidation.json` | 131건 | 승인된 출처별 교정·통합·분리 |
| `analysis/card_questions.json` | 17건 | 카드별 질문 문구 |
| `analysis/reviewed_valid_answers.json` | 3건 | 외부 근거로 확인한 추가 유효 답 (오답 생성에서 보호) |
| `analysis/ban_options.json` | 11건 | 오답 보기로 쓰지 않을 이름 |
| `analysis/review_edits.json` | 1441건 | 검토 웹에서 고친 것·검토 상태·메모·이력 |
| `analysis/distractors.json` | 1852건 | 굳힌 오답 풀 (생성물이지만 사람 판정을 담아 보존한다) |
| `analysis/types_pilot.json` | 181건 | 타입 판정 초기 표본 |

그 밖에 `scripts/override.py`(매핑 ID 단위 교정·DROP) 와 `scripts/rename.py`(이름 통일) 에도 판정이 박혀 있다.

---

## 사람이 정한 것 — 어디를 고치면 되나
 (스크립트·파일에 박혀 있음)

| 파일 | 내용 |
|---|---|
| `analysis/types_hand.json` | 사람이 정한 키워드 타입 907건. **HOLD.csv 에 적으면 자동으로 여기 옮겨진다** |
| `analysis/exclude_hand.json` | 학습에서 뺄 카드 78건 (연표 표지·부가 사실·연쇄 대체·중복·막연한 키워드) |
| `analysis/req_hand.json` | 사람이 정한 세부 요구조건 (`키워드|요구조건|정답` → 세부). 지금 1건 |
| `scripts/rename.py` | 이름 통일 38종 (`공납의 폐단 → 방납의 폐단` 등) |
| `analysis/types_pilot.json` | 처음에 직접 지정한 키워드 타입 181건. 원래 `~/hk/pilot/types.json` 에만 있다가 사라져서 `all.csv` 에서 되살려 옮겼다 |
| `scripts/override.py` | 매핑 ID 로 집어서 고친 카드 97건 (`OV`, 타입 검토분은 `TR` 표), 타입도 바꿀 행 (`OVT`), 카드에서 뺄 행 (`DROP`) |
| `scripts/fix_pdf.py` | 원본(verified) 을 고친 기록. 예: 69-6 ③ 구황동 금제여래**좌상**, 77-13 ④ 호우총 청동 그릇 **바닥면** |
| `analysis/distractors.json` | 카드별 오답 후보 (최대 8개). 키 `키워드|요구조건|정답`. 상태 `자동 / 검토 필요 / 확인`. **사람이 고친 카드는 상태를 `확인` 으로** 두면 `--redo` 에도 지켜진다 |
| `scripts/imgmap.py` | 사진 이름 바로잡기(`NAME_FIX`)와 같은 유물 합치기(`ALIAS`) |

### HOLD.csv 쓰는 법
`타입` 칸에 값만 적으면 된다. 회차수 내림차순으로 정렬돼 있으니 위에서부터 채우면 효율이 좋다.
적어 두면 다음 실행 때 **최우선으로** 반영되고, `types_hand.json` 으로 옮겨져 지워지지 않는다.

---

