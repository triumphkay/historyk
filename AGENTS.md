# historyk 작업 규칙

한능검 키워드 학습 시스템이다. 카드는 `제시 키워드(또는 이미지) + 조건 → 정답` 꼴이다. **기준 문서는 [PROJECT.md](PROJECT.md).**

## 세션 사이 일 주고받기 — HANDOFF.md

**시작할 때 [HANDOFF.md](HANDOFF.md) 부터 읽는다.** 이 저장소는 두 Claude 세션(데이터 · 웹)이 함께 맡고, 서로 직접 연결되지 않아 그 파일로 일을 넘기고 결과를 적는다. `대기` 인 항목 중 자기 몫을 하고, 끝나면 그 항목의 `결과` 에 한 일·커밋·남은 문제를 적는다. 상대 세션의 파일은 고치지 않고 요청란에 적는다.

## 매번 지킬 것

**작업한 내용은 그때그때 문서에 적는다.** 커밋 메시지에만 남기지 않는다.

- `PROJECT.md` 8장 — 작업 현황표(남은 일·상태). 맨 끝 `문서 이력` — 한 일과 K 결정. 규칙이 정해지면 해당 장에 적는다.
- 한 묶음의 작업이 끝날 때마다 갱신한다. 세션이 끊겨도 이어서 할 수 있어야 한다.
- (`data-pipeline/CHANGELOG.md`·`TODO.md` 는 2026-10 까지의 옛 기록이다.)

## 말과 글

- **답은 한국어로 한다.**
- **K 가 확인할 것은 표로 보여 준다 (K 11-16).** 목록·문단으로 늘어놓지 않는다. 오답풀·사유처럼 판단에 필요한 것은 표 칸에 다 넣는다 — tsv·json 을 열어 보라고 하지 않는다.
- **K 확인용 파일은 이미 만든 것을 고친다.** 같은 주제로 새 파일·사본을 만들지 않는다. 바뀐 내용은 그 파일에 반영하고 어느 파일인지만 알린다.
- 유산 이름에서 불필요한 지역 접두사는 뺀다 (`안동 봉정사 극락전` → `봉정사 극락전`).

## 파일을 지우지 않는다

지워야 할 것은 `_waste/<날짜>/` 로 **옮겨 두고** K 가 직접 지운다. 

## 카드와 DB 는 json 에서 다시 만든다

**기준 문서는 [PROJECT.md](PROJECT.md) 다.** 규칙·현황·결정 이력이 모두 거기 있다. 무엇을 묻기 전에 먼저 읽는다.

`data-pipeline/sources/handchecked/57~79.json` 이 정본이다. 카드·오답·질문·앱 DB 는 결과물이고 직접 고치지 않는다.

```sh
sh data-pipeline/analysis/scripts/build_all.sh   # 검사 → 카드 → 오답 → 질문 → output/historyk.db
```

- 결과물: `data-pipeline/output/{cards,image_cards,distractors,questions}.json` · `historyk.db` (규격 [data-pipeline/CARDS.md](data-pipeline/CARDS.md) 0장)
- K 가 쓰는 입력: `hardcodes/` (분류 트리·시대표·순서 묶음·오답 보충·질문 이름), `analysis/scripts/*.tsv` (판정표)
- SQLite 는 마운트 폴더에서 임시 파일을 지우지 못해 죽는다 — DB 는 폴더 밖에서 만들어 복사한다 (`build_app_db.py` 가 그렇게 한다)
- **옛 파이프라인**(`canonical/cards.sqlite3` · `review-web/` · `run_all.sh`)은 2026-11-16 에 `data-pipeline/_waste/old-pipeline-2026-11-16/` 로 옮겼다. 쓰지 않는다. 옛 카드에서 물려받는 값은 `analysis/old-cards-snapshot.json` 에 떠 두었다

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
(`.gitignore` 에 걸려 커밋되지 않는다). `analysis/scripts/` 에는 다시 쓸 도구만 둔다.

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

`build_all.sh` 가 먼저 돌린다. 따로 돌릴 때:

- `python3 analysis/scripts/verify_{fields,excerpt,years,type,rules,match}.py` — 값 제약 · 발췌↔원문 · 연도↔재위 · type↔분류 · 규칙 묶음 · 지문↔선택지 정답 (`data-pipeline/` 에서)
- 분류가 바뀌면 `build_registry_{a,b,c}.py` 를 차례로 돌려 키워드 목록표를 다시 세운다
