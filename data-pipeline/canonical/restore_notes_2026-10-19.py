# -*- coding: utf-8 -*-
"""2026-10-16 질문 일괄 변경이 덮어쓴 검토 메모를 되살린다.
   apply_keyword_questions_2026-10-16.py 가 e.update(note=NOTE) 로 2,100장의 note 를
   내 문구로 바꿔버렸다. 원래 메모는 payload['history'] 의 previous_note 와
   proposal-backups/before-kwq-2026-10-16.sqlite3 에 남아 있다.
   원래 메모를 위에 두고 내 문구를 구분선 아래에 붙인다. 상태도 원래대로 돌린다."""
import sqlite3,sys,os,json,time
W=os.path.expanduser(sys.argv[1])
sys.path.insert(0,W+"/canonical"); import store as master
DRY = "--apply" not in sys.argv
NOTE=("질문만 읽어도 말이 되도록 키워드를 넣었다. 앱에서 키워드 줄을 따로 두지 않기 위해서다. "
      "키워드를 목적어로 받으면 깨지는 틀은 '키워드: 질문' 으로 뒀다 (K 결정 2026-10-16).")
SEP="\n─── 2026-10-16 질문 문구 변경 ───\n"
old=sqlite3.connect(W+"/canonical/before.sqlite3"); old.row_factory=sqlite3.Row
now=sqlite3.connect(W+"/canonical/cards.sqlite3"); now.row_factory=sqlite3.Row
prev={r["card_id"]:json.loads(r["payload"]) for r in old.execute("select card_id,payload from reviews")}
plan=[]
for r in now.execute("select card_id,payload from reviews").fetchall():
    cid=r["card_id"]; e=json.loads(r["payload"])
    if (e.get("note") or "").strip()!=NOTE.strip(): continue  # K 가 뒤에 쓴 메모는 안 건드린다
    p=(prev.get(cid,{}).get("note") or "").strip()
    if not p: continue                                        # 원래 비어 있었다
    e["note"]=p+SEP+NOTE
    e["status"]=prev[cid].get("status") or e.get("status")
    plan.append((cid,e))
old.close(); now.close()
print("메모를 되살릴 카드:",len(plan),"장")
if not DRY:
    with master.locked(W), master.connect(W) as dbw:
        dbw.execute("begin immediate")
        at=time.strftime("%Y-%m-%dT%H:%M:%S")
        for cid,e in plan:
            e.setdefault("history",[]).append({"at":at,"status":e.get("status"),"note":e["note"],
                "operation":"restore_notes","restored_from":"before-kwq-2026-10-16.sqlite3"})
            dbw.execute("update reviews set payload=? where card_id=?",(master.dumps(e),cid))
        dbw.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
                    ("*",at,master.dumps(dict(operation="restore_notes",at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.commit()
    print("적용 완료")
