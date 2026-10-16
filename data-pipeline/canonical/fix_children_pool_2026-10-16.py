# -*- coding: utf-8 -*-
"""합친 어린이날 선포 카드에 시대 오답풀을 넣고, 학습제외한 제정 카드의 오답을 비운다 (2026-10-16).
   전 제정 카드 풀에는 고려 원간섭기·신라 하대 같은 자동 후보가 섞여 있었다 — 쓰지 않는다."""
import sqlite3,sys,os,time
W=os.path.expanduser(sys.argv[1]); sys.path.insert(0,W+"/canonical"); import store as master
OPTS=[("일제강점기 무단통치기","풀"),("일제강점기 민족말살기","풀"),("미군정기","풀"),
      ("조선 개항기","풀"),("대한제국 순종","풀"),("대한민국 이승만 정부","풀")]
with master.locked(W), master.connect(W) as db:
    db.execute('begin immediate')
    keep=db.execute("select * from cards where keyword='어린이날' and act='선포'").fetchone()
    drop=db.execute("select * from cards where keyword='어린이날' and act='제정'").fetchone()
    db.execute('delete from distractors where card_id=?',(drop['card_id'],))
    db.execute('delete from distractors where card_id=?',(keep['card_id'],))
    for rank,(o,s) in enumerate(OPTS,1):
        db.execute('insert into distractors values(?,?,?,?,?)',(keep['card_id'],keep['answer'],rank,o,s))
    db.execute("update cards set pool_status='확인' where card_id=?",(keep['card_id'],))
    at=time.strftime('%Y-%m-%dT%H:%M:%S')
    db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
               (keep['card_id'],at,master.dumps(dict(operation='fix_children_pool',at=at,options=[o for o,_ in OPTS]))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
    db.commit()
master.export_unlocked(W)
print('선포 카드 오답',len(OPTS),'개 · 제정 카드 오답 비움')
