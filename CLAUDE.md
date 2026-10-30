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

## json 을 고치는 법

`sources/handchecked/*.json` 등은 **VSCode 기본 JSON 포매터** 모양이다. 저장소에 `.prettierrc` 도
`.editorconfig` 도 없다. 규칙은 둘이다.

- **들여쓰기 2칸**
- **배열의 줄 구조는 작성자가 둔 그대로다.** 짧은 배열은 한 줄(`"passage-analyze": ["주먹도끼 - 구석기"],`),
  긴 배열은 펼친 상태로 섞여 있다. 포매터가 접거나 펴지 않는다.

그래서 **`json.dump` 로 파일을 통째로 다시 쓰지 않는다.** 줄 구조가 전부 풀려 diff 가 수천 줄로 터진다.

- 한 줄을 고칠 때는 **텍스트 치환**으로 그 줄만 바꾼다
- 줄을 새로 넣을 때는 주변 줄의 모양을 따른다
- 통째로 다시 써야 한다면 먼저 `_waste/<날짜>/` 에 사본을 뜨고, 쓴 뒤 파싱 결과가 같은지 비교한다

**커밋되지 않은 작업 위에 `git show`/`git checkout` 으로 덮어쓰지 않는다.** 되돌릴 일이 생기면
먼저 사본을 뜬다 (2026-10-28 사고 — 커밋 전 6일치를 날렸다. K 가 편집기 언두로 되살렸다).

## 일회용 스크립트와 덤프

한 번 쓰고 버릴 스크립트·CSV 덤프는 **`data-pipeline/analysis/_scratch/`** 에 둔다
(`.gitignore` 에 걸려 커밋되지 않는다). `canonical/` 과 `analysis/scripts/` 에는
다시 쓸 도구만 둔다.

**검사 도구의 산출물도 `_scratch/` 에 쓴다.** 추적되는 자리에 떨어뜨리면 커밋마다 쌓인다.

**검토용 파일은 판정이 끝나면 커밋 전에 치운다.** 사람이 보려고 만든 표·목록은
판정이 끝나면 쓸모가 없다. 판정 결과는 파일 자체가 아니라 **예외 파일**에 사유와 함께
남긴다 — `analysis/scripts/{kfix,missing_ok,action_ok}.tsv` 가 그 자리다.
그러면 같은 것을 다시 묻지 않고 검출기도 다시 보고하지 않는다.

- 추적되는 파일이면 `git rm` 한다. 커밋 이력에 남아 되돌릴 수 있다
- 추적되지 않는 파일이면 `_waste/<날짜>/` 로 옮긴다. 지우면 되돌릴 수 없다
- 아직 닫히지 않은 것은 남긴다. 다음 단계의 입력인지 먼저 확인한다

## git

마운트 폴더에서 git 이 자기 lock 파일을 지우지 못한다. 명령 전후로
`mv .git/index.lock .git/stale-index-<시각>` 처럼 옮긴다. `_waste` 안으로 옮겨도 된다.

## 검사

- `python3 analysis/scripts/check_axis.py --db` — 카드 DB 의 정답 축 ↔ 요구조건
- `python3 analysis/scripts/check_axis.py --csv <파일>` — 회차 초안 CSV
- 새 회차 초안은 매핑 ID·덱 배치·선택지 커버리지·과다추출 묶음 수도 함께 본다
  (기존 회차 평균: 카드 317장 · 재사용률 74% · 과다추출 묶음 52개)
