# historyk 작업 규칙

한능검 키워드 학습 시스템이다. 카드는 `키워드(또는 사진) + 행위 + 요구조건 → 정답` 꼴이다.

## 매번 지킬 것

**작업한 내용은 그때그때 문서에 적는다.** 커밋 메시지에만 남기지 않는다.

- `data-pipeline/CHANGELOG.md` — 한 일. 날짜별 절에 무엇을 왜 바꿨는지, 수치와 스크립트 이름까지.
- `data-pipeline/TODO.md` — 남은 일. 끝난 항목은 지우고 CHANGELOG 로 넘긴다.
  판단이 필요한 것은 `K 판단 대기` 에 모은다.
- 한 묶음의 작업이 끝날 때마다 두 파일을 함께 갱신한다. 세션이 끊겨도 이어서 할 수 있어야 한다.

## 말과 글

- **답은 한국어로 한다.**
- 유산 이름에서 불필요한 지역 접두사는 뺀다 (`안동 봉정사 극락전` → `봉정사 극락전`).

## 파일을 지우지 않는다

지워야 할 것은 `_waste/<날짜>/` 로 **옮겨 두고** K 가 직접 지운다. DB 행을 지우는 작업
(카드 합치기 등)은 먼저 `cards.sqlite3` 를 `_waste/.../backup/` 에 복사한다.

## canonical 에 쓰는 법

`data-pipeline/canonical/cards.sqlite3` 가 최종본이다. 마운트된 폴더에서는 큰 트랜잭션이
저널 파일을 지우지 못해 `disk I/O error` 로 죽는다. 그래서:

1. `canonical/{cards.sqlite3,store.py,answer_parts.py}`, `analysis/atomic_answers.json`,
   `sources/original/all*.csv`, `output/historyk.db` 를 `~/hk/<작업이름>/` 으로 복사한다
2. 거기서 고치고 `store.export_unlocked` 를 돌린다
3. `cards.sqlite3` · `exported_revision.txt` · `output/historyk.db` · `all.csv` · `all_wrong.csv` 를 되돌린다

**되돌리기 전에 K 에게 검토 웹을 끄게 한다.** 서버가 떠 있는 채로 파일을 덮으면 열려 있던
SQLite 연결이 깨진다 (2026-10-19 사고). 끝나면 다시 띄우라고 알린다.

`store.save()` 는 **기존 카드 갱신만** 한다. 새 카드를 만들 수 없고, 합치기는
`canonical/merge_cards.py` 를 쓴다. `note` 와 `status` 를 넘기지 않으면 **K 의 메모가 지워진다** —
반드시 현재 값을 읽어서 함께 넘긴다 (2026-10-16 사고).

## git

마운트 폴더에서 git 이 자기 lock 파일을 지우지 못한다. 명령 전후로
`mv .git/index.lock .git/stale-index-<시각>` 처럼 옮긴다. `_waste` 안으로 옮겨도 된다.

## 검사

- `python3 analysis/scripts/check_axis.py --db` — 카드 DB 의 정답 축 ↔ 요구조건
- `python3 analysis/scripts/check_axis.py --csv <파일>` — 회차 초안 CSV
- 새 회차 초안은 매핑 ID·덱 배치·선택지 커버리지·과다추출 묶음 수도 함께 본다
  (기존 회차 평균: 카드 317장 · 재사용률 74% · 과다추출 묶음 52개)
