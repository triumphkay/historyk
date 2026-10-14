"""Source-preserving confirmed record links; original IDs retained as archived aliases."""
import copy,hashlib,json,time
from pathlib import Path
import latest_requests_apply as core
import record_linkage_plan
ps=core.ps

def refresh_metrics(db,cid):
    rows=list(db.execute('select * from card_sources where card_id=?',(cid,)))
    if not rows:return
    sessions=[r['session'] for r in rows];ans=sum(r['side']=='정답' for r in rows)
    db.execute('update cards set exam_count=?,answer_count=?,in_answer_deck=?,in_wrong_pool=?,first_session=?,last_session=? where card_id=?',
               (len(rows),ans,int(ans>0),int(ans<len(rows)),min(sessions),max(sessions),cid))

def consolidate_decks(db,cid):
    c=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
    for deck in ('all.csv','all_wrong.csv'):
        rows=db.execute('select * from deck_rows where card_id=? and deck=? order by position',(cid,deck)).fetchall()
        if not rows:continue
        maps=sorted({s['map_id'] for s in db.execute('select * from card_sources where card_id=?',(cid,)) if (s['side']=='정답')==(deck=='all.csv')})
        value=json.loads(rows[0]['row_json']);value.update(ps.master.values(c));value['매핑 ID']=' '.join(maps)
        db.execute('update deck_rows set row_json=? where deck=? and position=?',(ps.master.dumps(value),deck,rows[0]['position']))
        for r in rows[1:]:db.execute('delete from deck_rows where deck=? and position=?',(deck,r['position']))
    ps.sync_deck(db,c)

def merge(db,old,target):
    for s in db.execute('select * from card_sources where card_id=?',(old,)).fetchall():
        db.execute('insert or ignore into card_sources values(?,?,?,?,?,?,?)',(target,s['map_id'],s['session'],s['qnum'],s['slot'],s['side'],s['hint']))
    db.execute('delete from card_sources where card_id=?',(old,))
    db.execute('update deck_rows set card_id=? where card_id=?',(target,old))
    core.set_card(db,old,{'excluded':'통합 보관 → '+target})
    refresh_metrics(db,target);consolidate_decks(db,target)

def apply(root,backup_name='before-record-linkage-2026-10-13.sqlite3'):
    import sqlite3
    at=time.strftime('%Y-%m-%dT%H:%M:%S');out=[]
    requests={r['card_id']:r for r in core.input_records(root)}
    with ps.master.locked(root):
        backup=root/'canonical/proposal-backups'/backup_name
        if backup.exists():raise ValueError('분리 배치 백업이 이미 있습니다.')
        with sqlite3.connect(f'file:{ps.master.path(root)}?mode=ro',uri=True) as src:
            with sqlite3.connect(backup) as dst:src.backup(dst)
        with ps.master.connect(root) as db:
            db.execute('begin immediate');p=record_linkage_plan.plan(db)
            unexpected=[i for i in p['unresolved'] if i['card_id']!='13fc2c75c907']
            if unexpected:raise ValueError(str(unexpected))
            before={cid:ps.snapshot(db,cid) for cid in {u['card_id'] for u in p['updates']}|{m['original_card_id'] for m in p['merges']}}
            source_total=db.execute('select count(*) from card_sources').fetchone()[0]
            # Keep approved identification cards; publication dates live on record cards.
            for u in p['updates']:
                now=dict(db.execute('select * from cards where card_id=?',(u['card_id'],)).fetchone())
                if now!=u['before']:raise ValueError('연결 계획 이후 변경됨')
                core.set_card(db,u['card_id'],u['changes'])
            for m in p['merges']:merge(db,m['original_card_id'],m['target_card_id'])
            for n in p['new_cards']:
                origin=n['original_card_ids'][0];c=dict(before[origin]['cards'][0]);c.update(n['fields'])
                cid=hashlib.sha1(('latest-linkage:'+n['plan_key']).encode()).hexdigest()[:12]
                if db.execute('select 1 from cards where card_id=?',(cid,)).fetchone():raise ValueError('신규 ID 충돌')
                c['card_id']=cid;c['study_order']=db.execute('select coalesce(max(study_order),0)+1 from cards').fetchone()[0]
                cols=list(c);db.execute('insert into cards('+','.join(cols)+') values('+','.join('?' for _ in cols)+')',list(c.values()))
                for s in n['source_allocation']:
                    db.execute('insert into card_sources values(?,?,?,?,?,?,?)',(cid,s['map_id'],s['session'],s['qnum'],s['slot'],s['side'],s['hint']))
                review={'before':ps.master.values(c),'after':ps.master.values(c),'maps':[s['map_id'] for s in n['source_allocation']],
                        'note':'','status':'미검토','history':[{'operation':'confirmed_record_split','origin':origin,'at':at}]}
                db.execute('insert into reviews values(?,?)',(cid,ps.master.dumps(review)))
                core.set_card(db,cid,{})
                for deck in {r['deck'] for r in db.execute('select deck from deck_rows where card_id=?',(origin,))}:
                    row=db.execute('select row_json from deck_rows where card_id=? and deck=? limit 1',(origin,deck)).fetchone()
                    position=db.execute('select coalesce(max(position),0)+1 from deck_rows where deck=?',(deck,)).fetchone()[0]
                    db.execute('insert into deck_rows values(?,?,?,?)',(deck,position,cid,row[0]))
                refresh_metrics(db,cid);consolidate_decks(db,cid)
                out.append({'kind':'new','card_id':cid,'origin':origin})
            affected=set(before)
            for cid in affected:
                merge_target=next((m['target_card_id'] for m in p['merges'] if m['original_card_id']==cid),None)
                if cid in requests:
                    item={'card_id':cid,'fingerprint':core.fingerprint(requests[cid]),'request':requests[cid],
                          'status':'merged' if merge_target else 'update','reason':'사용자 승인에 따른 기록물 연결 반영'}
                    core.resolve(db,item,at)
                    if merge_target:
                        review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0]);review['latest_request']['target_card_id']=merge_target
                        db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(review),cid))
                else:
                    review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0]);review['after']=ps.master.values(dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()))
                    db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(review),cid))
                after=ps.snapshot(db,cid)
                db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps({'operation':'record_linkage_apply_v2','before':before[cid],'after':after,'merge_target':merge_target,'backup':str(backup),'at':at})))
                out.append({'kind':'merge' if merge_target else 'update','card_id':cid,'target_card_id':merge_target})
            for i in p['preserved']:
                assert [r['map_id'] for r in db.execute('select * from card_sources where card_id=? order by map_id',(i['card_id'],))]==i['map_ids_to_preserve']
            for table in ('cards','card_answers','card_sources','distractors'):db.execute('insert or replace into meta values(?,?)',('count_'+table,str(db.execute('select count(*) from '+table).fetchone()[0])))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        ps.master.export_unlocked(root)
    return {'at':at,'operations':out,'check':ps.master.check(root)}
