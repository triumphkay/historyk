# 한국사 키워드 (historyk)

> **2026-11-16: 아래는 옛 설명이다.** 지금 기준은 [PROJECT.md](PROJECT.md) — 카드와 앱 DB 는 `data-pipeline/sources/handchecked/*.json` 에서 `data-pipeline/analysis/scripts/build_all.sh` 로 다시 만든다. 옛 카드 DB(`canonical/`)·옛 검토 웹(`review-web/`)·`run_all.sh` 는 `data-pipeline/_waste/old-pipeline-2026-11-16/` 로 옮겼다.

한국사능력검정시험 기출(57~77회)에서 **학습 카드**를 뽑아 모바일 앱에 공급하는 프로젝트다.
카드 한 장은 `키워드(또는 사진) + 행위 + 요구조건 → 정답` 꼴이다.

```
훈련도감 + 창설  ·  실시한 국왕  →  조선 선조
고인돌          ·  해당 시대     →  청동기
[사진]          ·  문화유산 명칭 →  금동 대향로
```

## 지금 살아 있는 것

| | 무엇 | 상태 |
|---|---|---|
| **카드 파이프라인** | `data-pipeline/` → `data-pipeline/output/historyk.db` | **진행 중.** 지금 주 작업 |
| **검토 웹** | `data-pipeline/review-web/` | 쓰고 있다. 카드 검색·원문 대조·수정 |
| **모바일 앱** | `app/` (Expo, iOS·Android) | 스토어 배포본. **데이터 연결 대기** |

문서는 여기서 시작한다.

- **[data-pipeline/README.md](data-pipeline/README.md)** — 파이프라인 돌리는 법, 입력·출력, 현재 수치
- **[data-pipeline/CARDS.md](data-pipeline/CARDS.md)** — 카드 규격 (칸·요구조건·세부·타입·행위·학습등급·DB)
- **[data-pipeline/TODO.md](data-pipeline/TODO.md)** — 남은 일
- **[data-pipeline/CHANGELOG.md](data-pipeline/CHANGELOG.md)** — 작업 일지
- **[data-pipeline/SPEC.md](data-pipeline/SPEC.md)** — 새 회차 분석(힌트→답) 작성 규격
- [data-pipeline/review-web/README.md](data-pipeline/review-web/README.md) — 검토 웹 사용법
- [app/README.md](app/README.md) — 앱

## 멈춘 것

`app/assets/*.json` 이 아직 **옛 파이프라인**의 산출물이다. 루트 README 가 오래 설명해 온 그 파이프라인이다.

| | 옛 파이프라인 | 지금 |
|---|---|---|
| 실행 | `data-pipeline/scripts/make_database.py` | `data-pipeline/analysis/scripts/run_all.sh` |
| 입력 | `data-pipeline/sources/*.json` → **없다.** `sources/handchecked/` 로 옮겨졌다 | `sources/original/NN.json` + `analysis/verified/NN.json` |
| 산출 | `data-pipeline/database/korean-history.db` (2026-08-28) | `data-pipeline/output/historyk.db` |
| 테이블 | `sessions` · `events` · `keywords` | `cards` · `distractors` · `exam_questions` … |

**옛 파이프라인은 입력이 자리를 옮겨 지금 돌지 않는다** (2026-09-23, 커밋 `222de4a`).
`archives-app/`(Next.js 웹) 도 2026-07-22 이후 멈춰 있다. 둘 다 지우지 않고 남겨 둔 상태다.

## 폴더

```
data-pipeline/
  sources/
    original/     회차 원문 JSON 21개 (진짜 원본) + 카드 CSV·보고서가 섞여 있다
    handchecked/  K 가 쓴 회차 분석. original 의 상위 집합. 파이프라인 입력에서 빠져 있다
    pdf/          회차 PDF 280MB      images/  사진
  analysis/
    verified/     힌트 → 정답 정본. 이것만 고친다
    scripts/      98개 중 34개가 살아 있다 (run_all 27 + import 7)
    *_hand.json   사람이 정한 입력 13개
  output/         historyk.db
  review-web/     검토 웹
app/              Expo 앱 (iOS·Android)
archives-app/     Next.js 웹 (멈춤)
```

> 폴더가 어질러져 있다. 정리 계획은 [TODO.md](data-pipeline/TODO.md) 의 "폴더·문서 정리" 를 본다.

## 브랜치

카드 파이프라인 작업은 `feature/keyword-graph` 에만 있다. `main` 보다 99 커밋 앞서 있고 **원격에 푸시되지 않았다.**
앱 쪽 작업은 `main` · `dev` · `version-*` 에 있다.
