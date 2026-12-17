# 사진 형식 통일 방법 (H-18, K 12-17) — 새 회차 이미지가 생길 때 다시 쓴다

규칙은 PROJECT.md `사진 형식 통일 마무리` 를 따른다. 요약: ① 유물 사진은 **손 컬러 마커 그림 스타일**(`style-ref.webp`)·흰 배경·긴 변 400px 이하. ② **건축물(궁궐·사당 등)만 배경 포함**. 탑·석등·불상은 건축물이 아니다. ③ **그림류는 원작 도판을 웹에서 찾아** 쓴다(여백 제거·400px 이하, 못 찾으면 마커 그림으로 재현). ④ 같은 유물의 같은 사진은 `hardcodes/image-same.json` 으로 합친다(덩어리감 좋은 것이 대표). ⑤ 바꾸기 전 원본은 `_waste/<날짜>/` 에 보관하고 `sources/images/REPLACED.tsv` 에 출처를 적는다.

## 순서
1. 새 사진을 `sources/images/` 에 둔다 → `build_all.sh`
2. 묶음(20장 안팎)으로 나눠 코덱스에 시킨다: `codex exec -s workspace-write --skip-git-repo-check --ephemeral -o report.txt - < prompt-유물.txt` (건축물은 `prompt-건축물.txt`, 그림은 `prompt-그림재현.txt`). 폴더에 `in/ out/ style-ref.webp` 를 두고, 도구가 기본 저장소에 사본을 남기는 것을 허용한다고 적어야 멈추지 않는다.
3. 결과를 400px 이하로 줄여(PIL) `sources/images/` 에 덮어쓰고 `build_all.sh`
4. `analysis/scripts/image_review.py` 로 검수표를 만들어 K 에게 보인다
5. 웹 검수: 이름과 사진이 맞는지 `codex --search exec`(안티그라비티가 막히면)로 대조한다. 문양이 사라진 것은 원본 유지 또는 다시 그린다
