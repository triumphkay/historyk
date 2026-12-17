# 한국사 키워드 (historyk)

한국사능력검정시험 기출(57~80회)에서 **학습 카드**를 뽑아 모바일 앱에 공급하는 프로젝트다. 카드 한 장은 `제시 키워드(또는 이미지) + 조건 → 정답` 꼴이다.

**기준 문서: [PROJECT.md](PROJECT.md)** (규칙·현황·결정 이력) · 남은 일: [HANDOFF.md](HANDOFF.md) · 작업 규칙: [CLAUDE.md](CLAUDE.md)

## 무엇이 어디에 있나

| 폴더 | 역할 | 상태 |
|---|---|---|
| `data-pipeline/sources/handchecked/*.json` | **정본** — K 가 확인한 회차별 분석 | 계속 늘어남 |
| `data-pipeline/hardcodes/` | K 가 정한 규칙 입력(분류·시대표·질문 이름·오답 보충 등) | 계속 |
| `data-pipeline/analysis/scripts/` | 빌드·검사 도구 ([안내](data-pipeline/analysis/scripts/README.md)) | 계속 |
| `data-pipeline/output/` | **결과물**(카드·오답·질문·`historyk.db`) — 직접 고치지 않는다. git 에는 없고 [release/](release/MANIFEST.tsv) 에 이력만 남긴다 | 빌드로 다시 만듦 |
| `web/` | 검토 웹(카드 확인·판정) | 사용 중 |
| `app/` | 모바일 앱(Expo) — **아직 옛 데이터(`assets/data.json`, 10-28)** 를 읽는다 | 연결 대기 |
| `archives-app/` | 옛 Next.js 시험 프로젝트 | 중단 |
| `docs/archive/` | 옛 문서(이력·완료 항목·옛 TODO/CHANGELOG) | 보관 |
| `_waste/` 계열 · `temp/` · `backups/` | 옮겨 둔 것·임시·옛 백업 — K 가 직접 지운다 ([정리 후보](docs/cleanup-candidates.md)) | 정리 대상 |

## 빌드와 검사

```sh
sh data-pipeline/analysis/scripts/build_all.sh   # 검사 → 카드 → 오답 → 질문 → DB → 출력 검사
sh data-pipeline/analysis/scripts/release.sh     # 결과 DB 의 사본과 요약을 release/ 에 남김
```
