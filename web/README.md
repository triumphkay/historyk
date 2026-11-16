# historyk 검토 웹

키워드·카드를 검토하는 웹 (프로덕션 예정). 정본 json 을 직접 읽고, json 이 바뀌면 3초 안에 화면이 갱신된다.

```
cd ~/Desktop/historyk/web
npm install      # 처음 한 번
npm run dev      # http://localhost:3000
```

화면: `/` 키워드 목록 (G-1) · `/cards` 한 장씩 검토 (확인 Enter · 점검 Space) · `/cards/check` 점검 모음 (고쳐서 저장하면 `build_all.sh` 를 돌린다) · `/cards/list` 카드 목록 (G-2, PROJECT.md 8장). 카드 화면은 `data-pipeline/output/historyk.db` 를 읽기 전용으로 읽고(python3 필요), 판정은 `hardcodes/review-decisions.json` 에만 쓴다.
