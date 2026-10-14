"""Separate organization in 1907 from Seoul advance in 1908, retaining source lineage."""
import json,sqlite3,time
import latest_requests_apply as core
from apply_record_linkage import refresh_metrics,consolidate_decks
ps=core.ps

def apply(root):
    at=time.strftime('%Y-%m-%dT%H:%M:%S');old='18609fb87603';target='62d5f703b6ac';move={'6938501','7432401'}
    with ps.master.locked(root):
        backup=root/'canonical/proposal-backups/before-13do-split-2026-10-13.sqlite3'
        if backup.exists():raise ValueError('배치 백업 존재')
        with sqlite3.connect(f'file:{ps.master.path(root)}?mode=ro',uri=True) as src:
            with sqlite3.connect(backup) as dst:src.backup(dst)
        with ps.master.connect(root) as db:
            db.execute('begin immediate');before={cid:ps.snapshot(db,cid) for cid in (old,target)}
            assert {r['map_id'] for r in before[old]['card_sources']}=={'6232301',*move}
            core.set_card(db,old,{'act':'결성','req':'해당 시대','sub':'연도','answer':'1907년','date':'1907',
                                 'question':'13도 창의군이 결성된 연도는?','question_image':'13도 창의군이 결성된 연도는?'})
            core.set_card(db,target,{'act':'전개','req':'해당 시대','sub':'연도','answer':'1908년','date':'1908-01',
                                    'question':'13도 창의군의 서울 진공 작전이 전개된 연도는?','question_image':'13도 창의군의 서울 진공 작전이 전개된 연도는?'})
            for s in before[old]['card_sources']:
                if s['map_id'] in move:
                    db.execute('insert or ignore into card_sources values(?,?,?,?,?,?,?)',(target,s['map_id'],s['session'],s['qnum'],s['slot'],s['side'],s['hint']))
                    db.execute('delete from card_sources where card_id=? and map_id=?',(old,s['map_id']))
            for cid in (old,target):refresh_metrics(db,cid);consolidate_decks(db,cid)
            sources=db.execute('select * from card_sources where card_id=?',(old,)).fetchall()
            assert len(sources)==1 and sources[0]['side']=='오답'
            db.execute("update cards set tier='참고',study_order=null where card_id=?",(old,));consolidate_decks(db,old)
            request=next(r for r in core.input_records(root) if r['card_id']==old)
            core.resolve(db,{'card_id':old,'request':request,'fingerprint':core.fingerprint(request),'status':'held',
                             'reason':'결성/진공 작전 출처 분리 완료. 결성 카드는 오답 1회만 남아 학습 보류.'},at)
            for cid in (old,target):
                review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0]);review['after']=ps.master.values(dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()))
                if cid==old:review['learning_hold']={'reason':'오답 선택지에만 1회 등장','at':at}
                db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(review),cid))
                db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps({'operation':'13do_source_split_v2','at':at,'before':before[cid],'after':ps.snapshot(db,cid),'backup':str(backup)})))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            for table in ('cards','card_sources','card_answers','distractors'):db.execute('insert or replace into meta values(?,?)',('count_'+table,str(db.execute('select count(*) from '+table).fetchone()[0])))
        ps.master.export_unlocked(root)
    return {'formation_card':old,'advance_card':target,'moved_map_ids':sorted(move),'formation_held':True,'check':ps.master.check(root)}
