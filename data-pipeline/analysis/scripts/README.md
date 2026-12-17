# analysis/scripts 안내

`build_all.sh` 가 순서대로 부르는 것이 **필수**다. 나머지는 필요할 때 따로 돌린다. (정리 4단계, 12-17 — 파일 위치는 옮기지 않았다. 문서·스크립트가 경로를 직접 부르기 때문)

| 종류 | 파일 | 설명 |
|---|---|---|
| 필수(빌드) | `build_cards.py` `build_image_cards.py` `c3_carry.py` `build_questions.py` `build_distractors.py` `build_app_db.py` | json → 카드 → 이미지 카드 → 질문 → 오답 → DB |
| 필수(입력 검사) | `verify_fields/excerpt/years/type/cat/rules/match.py` | 정본 json 의 값·발췌·연도·분류·규칙 |
| 필수(출력 검사) | `verify_output.py` | 빌드 결과의 불변식. `--update-baseline` 로 카드 수 기준 갱신 |
| 시험·비교 | `sim_copy.sh` `run_full.sh` `cmp_opts.py` `audit_cards.py` | 복사본에서 시험하고 바뀐 오답·카드를 본다 |
| 탐지기(필요할 때) | `detect_*.py` `kwdates.py` `checkmark.py` `json_category.py` | 누락·행동·조건 등을 찾아 판정표 후보를 만든다 |
| 키워드 목록 | `build_registry_a/b/c.py` `build_crosscheck.py` | 분류가 바뀌면 차례로 |
| 이미지 | `image_review.py` `whiten_bg.py` | 이미지 교체 검수표·배경 하얗게 (방법은 `analysis/image-style/README.md`) |
| 문서 | `doc_check.py` | 문서의 경로·표기 점검 |
| 판정표(K 입력) | `*.tsv` (`kfix` `missing_ok` `action_ok` `cross_ok` `reverse_ok` `cat_ok` `nosplit` …) | 예외와 사유 — 다시 묻지 않고 탐지기가 다시 보고하지 않게 한다 |
