"""User-authorized common/year batch. Dry-run by default; isolated verification supported."""
import argparse,json,shutil,sqlite3,tempfile,time
from pathlib import Path
import facts_server as web
import proposal_store as store

CATEGORIES={'요구조건 공통 수정','연도 필수 · 확인된 연도'}

def run(root,apply=False,batch='common'):
    records=web.pilot(root,web.source_questions)['records']
    categories=CATEGORIES if batch=='common' else {'의견 승인 · 현행 유지','의견 반영 · 시대 요구조건','의견 반영 · 명시적 수정'}
    targets=[r for r in records if r['category'] in categories and r['ready'] and not r['adopted']]
    report={'at':time.strftime('%Y-%m-%dT%H:%M:%S'),'planned':len(targets),'applied':[],
            'held_in_225':[r['card_id'] for r in records if r.get('held')],
            'year_sources':{r['card_id']:r['year_source'] for r in targets if r.get('year_source')}}
    if not apply:return report
    backup=root/f'canonical/proposal-backups/before-{batch}-batch-2026-10-13.sqlite3'
    backup.parent.mkdir(parents=True,exist_ok=True)
    if backup.exists():raise ValueError('배치 백업이 이미 있습니다. 재실행 전 결과를 확인하세요.')
    with sqlite3.connect(f'file:{store.master.path(root)}?mode=ro',uri=True) as src:
        with sqlite3.connect(backup) as dst:src.backup(dst)
    for r in targets:
        result=store.toggle(root,r,True,r['etag'],r['proposal_signature'])
        if result.get('export_error'):raise RuntimeError(result['export_error'])
        report['applied'].append({'card_id':r['card_id'],'keyword':r['before']['keyword'],
                                  'category':r['category'],'before':r['before'],'after':r['after'][0]})
    # Hold is review metadata, not a replacement for user exclusion reasons or review status.
    with store.master.locked(root),store.master.connect(root) as db:
        held=[]
        for c in db.execute("select card_id from cards where tier!='필수' and coalesce(excluded,'')=''").fetchall():
            cid=c['card_id'];row=db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()
            if not row:raise ValueError('검토 기록 누락: '+cid)
            review=json.loads(row[0]);review['learning_hold']={'reason':'필수가 아닌 카드: 사용자 지시로 보류','at':report['at']}
            db.execute('update reviews set payload=? where card_id=?',(store.master.dumps(review),cid));held.append(cid)
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   ('__common_batch__',report['at'],store.master.dumps({'operation':'common_batch_hold_v1','held_ids':held,'backup':str(backup)})))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        report['held_active_total']=len(held)
    store.master.export(root)
    fresh=web.pilot(root,web.source_questions)['records'];byid={r['card_id']:r for r in fresh}
    for r in targets:
        assert byid[r['card_id']]['adopted'] and not byid[r['card_id']]['conflict'],r['before']['keyword']
    report['verified_applied']=len(targets)
    path=root/'analysis/reports/COMMON_YEAR_APPLIED_2026-10-13.json'
    # Save reports through the patch tool when using the command interactively.
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--apply',action='store_true');parser.add_argument('--test-copy',action='store_true');parser.add_argument('--batch',choices=['common','approved-notes','counterpart'],default='common');a=parser.parse_args()
    if a.test_copy:
        with tempfile.TemporaryDirectory(prefix='historyk-common-test-') as d:
            root=Path(d)/'data-pipeline';(root/'canonical').mkdir(parents=True)
            shutil.copyfile(store.master.path(web.ROOT),store.master.path(root))
            p=root/web.REPORT;p.parent.mkdir(parents=True);shutil.copyfile(web.ROOT/web.REPORT,p)
            for name in ['historyk-review-notes-2026-10-12 (2).json','historyk-proposal-feedback-2026-10-13 (1).json']:
                shutil.copyfile(web.ROOT.parent/name,root.parent/name)
            with store.master.connect(root) as db:
                originals={r['card_id']:store.snapshot(db,r['card_id']) for r in db.execute('select card_id from cards').fetchall()}
            report=run(root,True,a.batch)
            records={r['card_id']:r for r in web.pilot(root,web.source_questions)['records']}
            for applied in report['applied']:
                r=records[applied['card_id']]
                result=store.toggle(root,r,False,r['etag'],r['proposal_signature'])
                assert not result['export_error']
                with store.master.connect(root) as db:assert store.snapshot(db,r['card_id'])==originals[r['card_id']]
            report['verified_undo']=len(report['applied'])
            print(json.dumps({k:v for k,v in report.items() if k not in ['applied','held_in_225','year_sources']},ensure_ascii=False))
    else:print(json.dumps(run(web.ROOT,a.apply,a.batch),ensure_ascii=False))
