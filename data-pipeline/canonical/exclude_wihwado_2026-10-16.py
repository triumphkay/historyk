# -*- coding: utf-8 -*-
"""위화도 회군 → 조선 태조 (참고) 학습제외 (K 결정 2026-10-16)."""
import sqlite3,json,sys,os,time
W=os.path.expanduser(sys.argv[1]); sys.path.insert(0,W+"/canonical")
import store as master, review_store
WHY=("출처 66-25 ② '위화도 회군과 과전법의 시행' 은 조선 효종 문항의 오답 보기이고, 보기가 위화도 회군(1388 고려 우왕)과 "
 "과전법(1391 고려 공양왕)을 묶어 태조 이성계의 일로 뭉뚱그린 것이다. 위화도 회군의 왕대는 고려 우왕이고 "
 "그 필수 카드가 출처 4자리(63-17·65-18·75-15·77-18 모두 정답)로 이미 있다 (K 결정 2026-10-16).")
DRY = "--apply" not in sys.argv
with master.locked(W), master.connect(W) as db:
    db.execute('begin immediate')
    r=db.execute("select * from cards where keyword='위화도 회군' and answer='조선 태조'").fetchone()
    if not r: raise SystemExit('못 찾음')
    print(f"  {r['keyword']} | {r['req']}/{r['sub']} -> {r['answer']} | {r['tier']}")
    if DRY: db.rollback()
    else:
        db.execute("update cards set excluded=?,study_order=null where card_id=?",(WHY,r['card_id']))
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for d in db.execute('select deck,position,row_json from deck_rows where card_id=?',(r['card_id'],)).fetchall():
            item=json.loads(d['row_json']); item['학습제외']=WHY
            db.execute('update deck_rows set row_json=? where deck=? and position=?',(master.dumps(item),d['deck'],d['position']))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   (r['card_id'],at,master.dumps(dict(operation='exclude_wihwado',at=at,reason=WHY))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.commit()
cid=r['card_id']
if not DRY:
    master.export_unlocked(W)
    review_store.set_review(W,cid,'확인 완료',WHY,master.revision(W))
print("[적용]" if not DRY else "[미리보기]")
