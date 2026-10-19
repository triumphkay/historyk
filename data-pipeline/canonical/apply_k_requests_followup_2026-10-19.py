# -*- coding: utf-8 -*-
"""합치기·질문 변경의 뒤처리 (2026-10-19).
   1) 참고에서 필수로 올린 '대한제국 군대 해산 → 정미 7조약' 은 오답이 없다. 조약 축으로 깐다.
   2) '최현배' 는 질문을 '관련된 사건은?' 으로 바꿨으니 세부도 전개 → 관련 으로 맞춘다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master, review_store
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
POOL=["시모노세키 조약","1차 한일협약","을사늑약","강화도 조약","제물포 조약","한성 조약","한일병합조약","간도 협약"]
NOTE1=("참고에서 필수로 올려 오답이 비어 있었다. 정미 7조약이 답이므로 보기를 모두 조약으로 깔았다 "
       "(K 요청 2026-10-16, 2026-10-19 적용).")
NOTE2=("질문을 '관련된 사건은?' 으로 바꿨으니 세부도 전개 → 관련 으로 맞췄다. 그대로 두면 다음 일괄 생성 때 "
       "'어떤 사건 중에 있었던 일인가?' 로 되돌아간다 (K 요청 2026-10-16, 2026-10-19 적용).")
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
r=dict(c.execute("select * from cards where card_id='beaa52b74fa6'").fetchone()); c.close()
v=master.values(r); print("최현배 세부",v.get("세부"),"-> 관련"); v["세부"]="관련"
print("정미 7조약 보기:",POOL)
if DRY: print("[미리보기]"); raise SystemExit
master.save(W,{"revision":master.revision(W),"card_id":"beaa52b74fa6","values":v,
  "status":"확인 완료","note":NOTE2,
  "settings":{"question":"최현배와 관련된 사건은?","question_image":"최현배와 관련된 사건은?"}},
  ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    db.execute("delete from distractors where card_id='392e8a3a5529'")
    for rank,o in enumerate(POOL,1):
        db.execute("insert into distractors values(?,?,?,?,?)",("392e8a3a5529","정미 7조약",rank,o,"지정"))
    db.execute("update cards set pool_status='확인' where card_id='392e8a3a5529'")
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_requests_followup",at=at))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute("insert or replace into meta values(?,?)",
        ('count_distractors',str(db.execute("select count(*) from distractors").fetchone()[0])))
    db.commit()
master.export_unlocked(W)
review_store.set_review(W,"392e8a3a5529","확인 완료",NOTE1,master.revision(W))
print("[적용]")
