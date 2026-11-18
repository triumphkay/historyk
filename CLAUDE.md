# historyk 작업 규칙

한능검 키워드 학습 시스템이다. 카드는 `제시 키워드(또는 이미지) + 조건 → 정답` 꼴이다. **기준 문서는 [PROJECT.md](PROJECT.md).**

## 세션 사이 일 주고받기 — HANDOFF.md

**시작할 때 [HANDOFF.md](HANDOFF.md) 부터 읽는다.** 이 저장소는 두 Claude 세션(데이터 · 웹)이 함께 맡고, 서로 직접 연결되지 않아 그 파일로 일을 넘기고 결과를 적는다. `대기` 인 항목 중 자기 몫을 하고, 끝나면 그 항목의 `결과` 에 한 일·커밋·남은 문제를 적는다. 상대 세션의 파일은 고치지 않고 요청란에 적는다.

**데이터 세션(Cowork)이 컨트롤 타워다 (K 11-18).** 웹 세션(Claude Code)에 시킬 일이 생기면 데이터 세션이 HANDOFF 에 항목을 적고, Claude Code 에 붙여 넣을 프롬프트를 정해 K 에게 준다. K 가 그 프롬프트를 건넨다.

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

## json 의 키워드는 K 가 정한다 (K 11-18)

**AI 는 제시 키워드·정답 키워드를 제안할 수는 있어도 결정하지 않는다. 결정은 K 가 한다.** json(`sources/handchecked/*.json`)의 분석 줄을 AI 가 임의로 바꾸거나 고치지 않는다.

- 괄호 `[]` 안의 이름을 바꾸거나 새로 짓는 것(제시 키워드), ` - ` 오른쪽을 바꾸는 것(정답 키워드)이 해당한다
- **꼬리(`@분류`·`:조건`)·괄호·문항 `type` 은 규칙대로 AI 가 넣어도 된다 (K 11-18).** 꼬리를 달려고 괄호를 새로 만들 때 안의 이름은 실제 문구 그대로 쓴다 — 이름이 달라지면 위 줄에 해당한다
- 고쳐야 할 것이 보이면(실제 문구의 오타 포함) **먼저 말하고 승인을 받은 뒤** 고친다 — 표로 제안하고 K 가 정한 것만 적용한다 (K 11-18). K 가 "일괄 적용하라" 고 해도 새 이름을 짓는 줄은 따로 표로 보여 확정받는다
- 적용할 때는 K 가 정한 값을 그대로 쓴다. 고친 줄은 K 에게 표로 알린다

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

## 데이터 세션 작업 순서 (11-18)

**새 채팅에서 이어 할 때:** 이 파일 → [HANDOFF.md](HANDOFF.md) → [PROJECT.md](PROJECT.md) 8장 `지금 여기`·작업 현황표 → 맨 끝 `문서 이력` 의 최근 항목을 읽는다. 대화 기록은 다음 채팅으로 넘어가지 않는다 — 남길 것은 모두 이 문서들에 적는다.

도구는 `data-pipeline/analysis/scripts/` 에 있다. Cowork 에서 이 폴더는 `$HOME/mnt/historyk` 로 보인다 (아래 `R=$HOME/mnt/historyk`).

1. **복사본에서 먼저 시험한다** — `sh $R/data-pipeline/analysis/scripts/sim_copy.sh simZ` → `$HOME/simZ/data-pipeline` 을 고치고 `sh $HOME/simZ/data-pipeline/analysis/scripts/run_full.sh $HOME/simZ/data-pipeline /tmp/out_Z`
2. **바뀐 것을 본다** — `python3 $R/data-pipeline/analysis/scripts/cmp_opts.py $R/data-pipeline/output /tmp/out_Z $R/data-pipeline/hardcodes/review-decisions.json` (바뀐 오답 · K 가 확인한 카드) · `audit_cards.py <data-pipeline 경로>` (카드 점검). 오답이 4개 안 되는 것과 K 가 확인한 카드가 바뀐 것은 K 에게 표로 알린다
3. **진짜 폴더에 같은 고침을 적용**하고 `run_full.sh $R/data-pipeline /tmp/out_X` — output 이 복사본과 같은지 본다
4. **빌드 뒤** `analysis/c3-carry.json` 은 HEAD 것으로 되돌린다 (`git show HEAD:data-pipeline/analysis/c3-carry.json > data-pipeline/analysis/c3-carry.json`). 빌드가 매번 새로 만들어 쓰므로 결과는 같다
5. **문서** — PROJECT.md(규칙 장 · 8장 · 문서 이력)·HANDOFF.md 를 고치고 `python3 $R/data-pipeline/analysis/scripts/doc_check.py PROJECT.md HANDOFF.md`
6. **커밋** — `hardcodes/review-decisions.json`(검토 웹이 쓰는 파일)·`analysis/distractor-review.tsv` 는 넣지 않는다. 커밋 뒤 `.git` 의 `*.lock`·`tmp_obj_*` 를 `data-pipeline/_waste/<날짜>/git-leftovers/` 로 옮긴다

- 명령이 너무 길면 `spawn E2BIG` 로 실패한다 — 데이터를 파일로 먼저 쓰고 나눠 돌린다
- 한 번 쓰고 마는 스크립트는 `analysis/_scratch/` 에 둔다 (11-18 교차 검증 일괄 반영 때 쓴 것: `_scratch/batch-2026-11-18/`)
