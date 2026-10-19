# -*- coding: utf-8 -*-
"""원수부 창설 → 대한제국 의 보기 손질 (2026-10-19).
   국가 축에서 시대 축으로 옮긴 카드라, 연표표 다시 채우기가 '후백제·발해·통일신라·대한민국' 을
   살려뒀다. 이 넷은 연표표의 시대 칸에도 있어서 KEEP 규칙에 걸렸을 뿐, 대한제국(1897)의 시기를
   묻는 문제의 보기로는 너무 멀다. 대한제국 앞뒤 시기로 다시 깐다."""
import sqlite3,sys,os,time
W=os.path.expanduser(sys.argv[1]); sys.path.insert(0,W+"/canonical")
import store as master, review_store
DRY = "--apply" not in sys.argv
POOL=["조선 세도정치기","조선 흥선대원군 섭정기","조선 개항기","일제강점기 무단통치기",
      "일제강점기 문화통치기","일제강점기 민족말살기","미군정기","대한민국 이승만 정부"]
NOTE=("국가 축에서 시대 축으로 옮긴 뒤 연표표 다시 채우기가 '후백제·발해·통일신라·대한민국' 을 "
      "살려뒀다. 넷 다 연표표의 시대 칸에도 있어 보존 규칙에 걸린 것인데, 대한제국(1897) 시기를 "
      "묻는 문제의 보기로는 너무 멀다. 세도정치기부터 이승만 정부까지 앞뒤 시기로 다시 깔았다 "
      "(2026-10-19).")
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
r=c.execute("select card_id,keyword,answer from cards where keyword='원수부 창설' and req='해당 시대'").fetchone()
cur=[x[0] for x in c.execute("select option from distractors where card_id=? order by rank",(r['card_id'],))]
c.close()
print(f"{r['keyword']} → {r['answer']}\n   {cur}\n=> {POOL}")
if DRY: print("[미리보기]"); raise SystemExit
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    db.execute("delete from distractors where card_id=?",(r['card_id'],))
    for rank,o in enumerate(POOL,1):
        db.execute("insert into distractors values(?,?,?,?,?)",(r['card_id'],r['answer'],rank,o,"지정"))
    db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        (r['card_id'],at,master.dumps(dict(operation="fix_wonsubu_pool",at=at))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute("insert or replace into meta values(?,?)",
        ('count_distractors',str(db.execute("select count(*) from distractors").fetchone()[0])))
    db.commit()
master.export_unlocked(W)
review_store.set_review(W,r['card_id'],"확인 완료",NOTE,master.revision(W))
print("[적용]")
