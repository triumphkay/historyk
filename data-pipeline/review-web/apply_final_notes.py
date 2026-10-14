"""Apply explicitly approved October 14 notes, preserving source and review history."""
import json, sqlite3, time
import latest_requests_apply as core
from apply_record_linkage import merge
ps = core.ps
ROOT = core.ROOT
CHANGES = {
 'acd7fa72dd4b': dict(keyword='진성대군 추대', req='설명', sub='사건', answer='중종반정'),
 'aceef4c735ff': dict(req='촉발/관련 사건', sub='촉발된 사건', answer='정미의병'),
 '64ad611352c4': dict(keyword='단종 복위 운동으로 세조 폐지'),
 '6555e3df9871': dict(answer='향약', sub='제도'),
 'ff3c940583a7': dict(keyword='에도 파견', req='설명', sub='사절단'),
 '7613bf7c2aba': dict(keyword='경복궁 중건을 위해 제작', req='설명', sub='화폐'),
 '83451f475556': dict(req='해당 시대', sub='왕'),
 '94c22bf9040f': dict(req='해당 시대', sub='왕'),
 'a386c9cefbe1': dict(req='해당 시대', sub='왕'),
 'cdab708f6427': dict(keyword='수원 화성 주둔 국왕 친위 부대'),
}
def run():
    records=json.loads((ROOT.parent/'historyk-review-notes-2026-10-14.json').read_text())['records']
    fresh=[r for r in records if r.get('updated_at','') >= '2026-10-14']
    assert len(fresh)==13
    at=time.strftime('%Y-%m-%dT%H:%M:%S')
    backup=ROOT/'canonical/proposal-backups/before-final-notes-2026-10-14.sqlite3'
    operations=[]
    with ps.master.locked(ROOT):
        if backup.exists(): raise ValueError('Already applied: backup exists')
        with sqlite3.connect(f'file:{ps.master.path(ROOT)}?mode=ro',uri=True) as src:
            with sqlite3.connect(backup) as dst: src.backup(dst)
        with ps.master.connect(ROOT) as db:
            db.execute('begin immediate')
            for r in fresh:
                cid=r['card_id']; before=ps.snapshot(db,cid)
                assert all(before['cards'][0].get(k)==v for k,v in r['snapshot'].items()), cid
                target=None
                if cid=='328b9e04e7d5':
                    target='5576495919ee'; target_before=ps.snapshot(db,target)
                    merge(db,cid,target); status='merged'
                    db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(target,at,ps.master.dumps(dict(operation='final_notes_merge_target',before=target_before,after=ps.snapshot(db,target),backup=str(backup)))))
                elif cid in CHANGES:
                    changes=dict(CHANGES[cid]); c={**before['cards'][0],**changes}
                    q=(c['keyword']+': 어느 왕 때의 일인가?') if c['req']=='해당 시대' else (c['keyword']+': '+c['req']+' '+c['sub']+'은/는?')
                    changes.update(question=q,question_image=q)
                    core.set_card(db,cid,changes);status='update'
                else:
                    assert r['status']=='현행 유지';status='keep'
                review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
                resolution=dict(at=at,status=status,request=r,target_card_id=target,
                    snapshot={k:dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()).get(k) for k in ('keyword','act','req','sub','answer','question','question_image','date','excluded')})
                review.setdefault('history',[]).append(dict(operation='final_notes_apply',resolution=resolution))
                review['final_logic_resolution']=resolution
                review['after']=ps.master.values(dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()))
                db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(review),cid))
                db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps(dict(operation='final_notes_apply',before=before,after=ps.snapshot(db,cid),request=r,backup=str(backup)))))
                operations.append(dict(card_id=cid,status=status,target_card_id=target))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            for table in ('cards','card_answers','card_sources','distractors'):
                db.execute('insert or replace into meta values(?,?)',('count_'+table,str(db.execute('select count(*) from '+table).fetchone()[0])))
        ps.master.export_unlocked(ROOT)
    report=dict(at=at,operations=operations,older_records=len(records)-len(fresh),
        caveats=['향촌 자치 연결 출처는 57회 19번·64회 19번. 요청한 57회 17번이 없어 출처 삭제 안 함.','이전 223건은 누적 메모이며 이번 13건과 별도로 보존.'],check=ps.master.check(ROOT))
    (ROOT/'analysis/reports/FINAL_NOTES_APPLIED_2026-10-14.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__': run()
