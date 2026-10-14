"""Explicit user adoption, per-card optimistic locking, reversible canonical transactions."""
import copy
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
from contextlib import closing

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canonical'))
import store as master

OP = 'proposal_toggle_v1'
TABLES = ('cards', 'card_answers', 'distractors', 'card_sources', 'deck_rows')

def signature(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def snapshot(db, cid):
    return {t:[dict(r) for r in db.execute(f'select * from {t} where card_id=? order by rowid',(cid,))] for t in TABLES}

def latest(db,cid):
    for r in db.execute('select id,payload from edit_events where card_id=? order by id desc',(cid,)):
        e=json.loads(r['payload'])
        if e.get('operation')==OP:return {**e,'event_id':r['id']}
    return None

def state(db,cid):
    e=latest(db,cid);s=snapshot(db,cid)
    return {'adopted':bool(e and e['enabled']),
            'etag':signature({'snapshot':s,'event_id':e['event_id'] if e else None}),
            'conflict':bool(e and e['enabled'] and signature(s)!=e['after_signature']),
            'adopted_proposal':e.get('proposal_signature') if e and e['enabled'] else None}

def decorate(root, records):
    with closing(sqlite3.connect(f'file:{master.path(root)}?mode=ro',uri=True)) as db:
        db.row_factory=sqlite3.Row
        for r in records:
            st=state(db,r['card_id']);r.update(st)
            r['proposal_signature']=signature({'after':r['after'],'questions':[c.get('question') for c in r['after']],
                                              'action':r.get('action','update')})
            if st['adopted'] and st['adopted_proposal']!=r['proposal_signature']:
                r['conflict']=True
            current=db.execute('select * from cards where card_id=?',(r['card_id'],)).fetchone()
            r['current']={k:current[k] for k in r['before']} if current else None
            r['tier']=current['tier'] if current else None
            if not st['adopted'] and (not current or any(current[k]!=v for k,v in r['before'].items())):
                r['ready']=False;r['blocked_reason']='메모 당시와 현재 카드가 다릅니다. 다시 대조해야 합니다.'

def backup(root,db):
    directory=root/'canonical/proposal-backups';directory.mkdir(parents=True,exist_ok=True)
    target=directory/'before-first-adoption.sqlite3'
    if not target.exists():
        # Independent read connection: backing up the active write transaction would block.
        with closing(sqlite3.connect(f'file:{master.path(root)}?mode=ro',uri=True)) as src:
            with closing(sqlite3.connect(target)) as dest:src.backup(dest)
    return target

def sync_deck(db,c):
    image=db.execute('select file from images where image_id=?',(c['image_id'],)).fetchone()
    for row in db.execute('select * from deck_rows where card_id=?',(c['card_id'],)).fetchall():
        v=json.loads(row['row_json']);v.update(master.values(c))
        v.update({'출제형태':c['form'],'이미지':image[0] if image else '',
                  '학습등급':c['tier'],'학습제외':c['excluded'] or ''})
        db.execute('update deck_rows set row_json=? where deck=? and position=?',
                   (master.dumps(v),row['deck'],row['position']))

def toggle(root, record, enabled, etag, proposal_signature):
    root=Path(root)
    if type(enabled) is not bool:raise ValueError('채택 상태가 올바르지 않습니다.')
    cid=record['card_id']
    with master.locked(root),master.connect(root) as db:
        db.execute('begin immediate')
        st=state(db,cid)
        if etag!=st['etag']:raise ValueError('이 카드가 다른 화면에서 변경되었습니다. 새로고침 후 다시 확인하세요.')
        if proposal_signature!=record['proposal_signature']:raise ValueError('제안 내용이 변경되었습니다. 새로고침하세요.')
        if enabled==st['adopted']:raise ValueError('이미 처리된 요청입니다. 새로고침하세요.')
        if enabled and not record.get('ready'):raise ValueError(record.get('blocked_reason','아직 적용할 수 없는 제안입니다.'))
        if st['conflict']:raise ValueError('채택 후 이 카드가 추가 수정되었습니다. 자동 복원을 중단했습니다.')
        if not enabled and st['adopted_proposal']!=proposal_signature:raise ValueError('채택했던 제안 버전과 다릅니다. 기존 이력을 먼저 확인하세요.')
        before=snapshot(db,cid)
        if not before['cards']:raise ValueError('카드가 없습니다.')
        c=dict(before['cards'][0]);rev_before=db.execute("select value from master_meta where key='revision'").fetchone()[0]
        path=backup(root,db)
        if enabled:
            if record.get('action')=='exclude':
                c['excluded']='사용자 메모 검토 후 제외 · '+cid;c['study_order']=None
            elif record.get('action')=='keep':
                pass
            else:
                if len(record['after'])!=1:raise ValueError('연결 분리는 출처 배분 확정 후 적용할 수 있습니다.')
                candidate=record['after'][0]
                c.update({k:candidate[k] for k in ('keyword','act','req','sub','answer')})
                c['question']=candidate['question'];c['question_image']=candidate['question_image']
                c['pool_status']='검토 필요'
                # Never reuse answer-dependent distractors after a semantic change.
                db.execute('delete from distractors where card_id=?',(cid,))
                db.execute('delete from card_answers where card_id=?',(cid,))
                for part in c['answer'].split('·'):
                    db.execute('insert into card_answers values(?,?,?)',(cid,part,c['question']))
            cols=[k for k in c if k!='card_id']
            try:db.execute('update cards set '+','.join(k+'=?' for k in cols)+' where card_id=?',[c[k] for k in cols]+[cid])
            except sqlite3.IntegrityError:raise ValueError('같은 키워드·행위·요구조건·정답 카드가 이미 있습니다. 병합 제안을 먼저 확인하세요.')
            sync_deck(db,c)
        else:
            applied=latest(db,cid)
            # Restore only this card and its derived rows, never the whole database.
            for table in TABLES:
                db.execute(f'delete from {table} where card_id=?',(cid,))
                for row in applied['before'][table]:
                    cols=list(row)
                    db.execute(f'insert into {table}('+','.join(cols)+') values('+','.join('?' for _ in cols)+')',list(row.values()))
            c=applied['before']['cards'][0]
        after=snapshot(db,cid)
        event={'operation':OP,'enabled':enabled,'at':time.strftime('%Y-%m-%dT%H:%M:%S'),
               'proposal_signature':proposal_signature,'before':before,'after':after,
               'after_signature':signature(after),'original_note':record['note'],
               'revision_before':rev_before,'backup':str(path)}
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,event['at'],master.dumps(event)))
        review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
        # Existing user note and status are never overwritten by the adoption UI.
        review['after']=master.values(c)
        review.setdefault('history',[]).append({'operation':OP,'at':event['at'],'enabled':enabled,
                                               'before':master.values(before['cards'][0]),'after':master.values(c)})
        db.execute('update reviews set payload=? where card_id=?',(master.dumps(review),cid))
        for t in ('cards','card_answers','distractors','card_sources'):
            db.execute('insert or replace into meta values(?,?)',('count_'+t,str(db.execute('select count(*) from '+t).fetchone()[0])))
        db.execute("update master_meta set value=? where key='revision'",(str(int(rev_before)+1),))
        db.commit()
        export_error=None
        try:master.export_unlocked(root)
        except Exception as exc:export_error=str(exc)
        result=state(db,cid)
        return {**result,'card_id':cid,'export_error':export_error,
                'message':('실제 카드에 반영했습니다.' if enabled else '변경 전 카드로 복원했습니다.')+
                           (' 학습용 내보내기 실패: '+export_error if export_error else ' CSV·학습 DB도 갱신했습니다.')}
