# 정리 후보 (읽기만 한 결과 — 지우는 것은 K 가 한다, 12-17)

| 위치 | 크기 | git 추적 | 내용 | 제안 |
|---|---|---|---|---|
| `data-pipeline/_waste` | 1.1G |        0개 | 2026-11-16 2026-11-18 2026-11-22 … | K 가 확인한 뒤 지움 (날짜 폴더별) |
| `temp` | 393M |        5개 | 57_json_dump.txt 57_ocr_dump.txt 58_json_dump.txt … | 임시 덤프(.gitignore) — 지워도 됨 |
| `backups` | 637M |        0개 | before-C-rebuild-20261102 before-C-run-20261112 before-D10-2026-11-13 … | sqlite 옛 백업 — 옛 파이프라인용, 지워도 됨 |
| `data-pipeline/_bak` |   0B |        0개 | … | 확인 필요 |
| `design-resources/temp` | 7.1M |        0개 | Screenshot-2023-07-21-110218.png Screenshot_1765879081.png Screenshot_1765879088.png … | 확인 필요 |
| `data-pipeline/database` | 4.6M |        3개 | korean-history.db ref-timeline.json … | 옛 DB(4.7MB, 8월) — 추적 중. archive 로 옮기거나 git rm |
| `data-pipeline/scripts` | 540K |       20개 | __pycache__ build_entities.py build_entity_links.py … | 8월 이전 옛 스크립트 — archive |

## git 에 추적 중인 큰 파일
- `app/assets/fonts/NotoSansKR_400Regular.ttf` 5.9MB
- `app/assets/fonts/NotoSansKR_700Bold.ttf` 5.9MB
- `app/assets/fonts/NotoSansKR_500Medium.ttf` 5.9MB
- `design-resources/aapp-icon.psd` 5.7MB
- `data-pipeline/database/korean-history.db` 4.6MB
- `design-resources/splash.psd` 3.5MB

## 날짜별 _waste
- 2026-11-16 2.8M
- 2026-11-18 6.9M
- 2026-11-22 284K
- 2026-11-23 144K
- 2026-11-24 1.5M
- 2026-11-25 4.4M
- 2026-11-26 5.2M
- 2026-12-01 0B
- 2026-12-02 36K
- 2026-12-07 1.3M
- 2026-12-17 11M
- historyk-084032.db 4.8M
- historyk-building-20261113083953.db 12K
- historyk-building-20261113083953.db-journal 4.0K
- old-pipeline-2026-11-16 1.1G
