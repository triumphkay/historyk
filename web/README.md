# historyk 검토 웹

키워드·카드를 검토하는 웹 (프로덕션 예정). 정본 json 을 직접 읽고, json 이 바뀌면 3초 안에 화면이 갱신된다.

```
cd ~/Desktop/historyk/web
npm install      # 처음 한 번
npm run dev      # http://localhost:3000
```

화면: `/` 키워드 목록 (G-1) · `/cards` 한 장씩 검토 (확인 Enter · 질문 재검토 Q · 오답 재검토 W · 점검 메모 Space · ← → / 위 단추로 거르개 `교차 1`·`교차 2`·`후순위`) · `/cards/check` 점검 모음 (고쳐서 저장하면 `build_all.sh` 를 돌린다) · `/cards/list` 카드 목록 (G-2, PROJECT.md 8장). 카드 화면은 `data-pipeline/output/historyk.db` 를 읽기 전용으로 읽고(python3 필요), 판정은 `hardcodes/review-decisions.json` 에만 쓴다.

**시험 서버·build 는 복사본에서.** `npm run dev` 가 떠 있는 `web/` 에서 다른 `next dev`·`next build` 를 돌리면 `.next` 를 같이 써서 떠 있는 서버가 죽는다. 시험할 때는 `web/` 를 다른 폴더의 `x/web/` 로 복사하고(`node_modules` 는 빼고 심볼릭 링크), `x/data-pipeline` 을 진짜 `data-pipeline` 으로 심볼릭 링크한 뒤 거기서 돌린다 — 판정 파일은 진짜에 쓰이므로 시험 판정은 되돌린다.

**밖에서 보기 — Tailscale (K 11-18).** Mac 과 휴대폰·다른 컴퓨터에 Tailscale 을 깔고 같은 계정으로 로그인한 뒤, 다른 기기에서 `http://<Mac 의 Tailscale 이름>:3000/cards` 를 연다(이름·`100.x.x.x` 주소는 Tailscale 메뉴에 있다). `npm run dev` 는 모든 네트워크에서 받으므로 따로 설정할 것이 없다. Mac 이 깨어 있고 웹이 돌고 있어야 한다. **공개 주소(VS Code `Public`·cloudflared·ngrok)로 열지 않는다** — 웹에 로그인이 없어 주소를 아는 사람이 판정 파일에 쓰고(`/api/decide`) `build_all.sh` 를 돌릴 수 있다(`/api/rebuild`).
