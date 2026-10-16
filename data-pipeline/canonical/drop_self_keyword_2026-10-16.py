# -*- coding: utf-8 -*-
"""카드 키워드가 자기 오답 선택지에 들어간 5장을 고친다 (K 결정 2026-10-16).
   '3.1 운동의 원인은?' 의 보기에 3.1 운동 이 있으면 안 된다.
   refresh_distractors.py 의 deny 는 '같은 단서에 딸린 정답' 만 막았고 단서 자체는 막지 않았다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); sys.path.insert(0,W+"/canonical")
import store as master, review_store
NOTE=("오답 선택지에 이 카드의 키워드 자신이 들어가 있어서 뺐다. 자기가 자기 원인·결과·조약이 될 수는 없다. "
 "오답 생성 규칙(refresh_distractors.py)의 deny 에 키워드 자신을 넣어 다시 생기지 않게 했다 (2026-10-16).")
DRY = "--apply" not in sys.argv
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
hits=[]
with master.locked(W), master.connect(W) as db:
    db.execute('begin immediate')
    for c in db.execute('select * from cards where excluded is null').fetchall():
        for d in db.execute('select rowid,* from distractors where card_id=?',(c['card_id'],)).fetchall():
            if norm(d['option'])==norm(c['keyword']): hits.append((dict(c),dict(d)))
    for c,d in hits:
        n=db.execute('select count(distinct option) from distractors where card_id=?',(c['card_id'],)).fetchone()[0]
        print(f"  {c['keyword'][:26]:28}|{c['req']}/{c['sub']:6}| 정답 {c['answer'][:16]:18}| '{d['option']}' 빼기 | {n} -> {n-1}")
    if DRY: db.rollback()
    else:
        for c,d in hits:
            db.execute('delete from distractors where card_id=? and option=?',(c['card_id'],d['option']))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   ('*',at,master.dumps(dict(operation='drop_self_keyword',at=at,
                    cards=[(c['keyword'],c['answer'],d['option']) for c,d in hits]))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
        db.commit()
if not DRY:
    master.export_unlocked(W)
    for c,d in {(c['card_id'],):(c,d) for c,d in hits}.values():
        review_store.set_review(W,c['card_id'],'확인 완료',NOTE,master.revision(W))
print(("[적용] " if not DRY else "[미리보기] ")+f"{len({c['card_id'] for c,_ in hits})}장")
