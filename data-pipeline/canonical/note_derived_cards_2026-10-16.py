# -*- coding: utf-8 -*-
"""출처 행이 없는 관계 카드 3장에 근거를 적어 둔다 (2026-10-16).
   세 장 모두 같은 키워드의 형제 카드가 쥔 출처 안에 관계가 그대로 적혀 있다.
   고조선 건국사 → 제왕운기 와 같은 종류다 (출처 한 자리를 축마다 쪼개 저장한 것)."""
import sqlite3,sys,os
W=os.path.expanduser(sys.argv[1]); sys.path.insert(0,W+"/canonical")
import store as master, review_store
NOTES={
 ("우금치 전투","동학농민운동"):
  "출처 행은 형제 카드(우금치 전투 → 조선 고종)가 쥐고 있다. 58-29 지문이 '1부 고부 민란 … 4부 우금치에서 패배하다' 로, "
  "62-32 가 '동학 농민 운동의 전개 과정 … (가) → 우금치 전투' 로 이 관계를 그대로 쓴다. 관계 축만 다른 같은 출처다 (2026-10-16).",
 ("계백의 결사대","황산벌 전투"):
  "출처 행은 형제 카드(계백의 결사대 → 백제 의자왕·신라 무열왕)가 쥐고 있다. 62-6 (가) 지문이 "
  "'장군 계백을 시켜 결사대 5천 명을 거느리고 황산으로 가서 신라 군사와 싸우게 하였다' 로 이 관계를 그대로 쓴다 (2026-10-16).",
 ("2차 조선 교육령","민립 대학 설립 운동"):
  "출처 행은 민립대학기성회 카드가 쥐고 있다. 65-40·76-37 이 2차 조선 교육령 조문을 싣고 '이 법령이 발표된 이후의 사실' 을 "
  "묻는 문항이고 그 답이 민립 대학 설립 운동이다. 즉 이 관계가 바로 출제된 것이다 (2026-10-16).",
}
DRY = "--apply" not in sys.argv
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
rows=[]
for (kw,ans),note in NOTES.items():
    r=db.execute('select card_id,keyword,req,sub,answer,tier from cards where keyword=? and answer=?',(kw,ans)).fetchone()
    if not r: print('  ! 못 찾음',kw,ans); continue
    rows.append((dict(r),note)); print(f"  {kw[:26]:28}|{r['req']}/{r['sub']:6}| {ans[:24]:26}|{r['tier']}")
db.close()
if not DRY:
    for r,note in rows:
        review_store.set_review(W,r['card_id'],'확인 완료',note,master.revision(W))
print("[적용]" if not DRY else "[미리보기]")
