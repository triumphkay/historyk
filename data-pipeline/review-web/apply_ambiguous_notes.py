"""Apply the second review export; retain explicitly deferred decisions."""
import json,sqlite3,re,time
from collections import Counter
import latest_requests_apply as core
from apply_record_linkage import merge,refresh_metrics,consolidate_decks
ps=core.ps; ROOT=core.ROOT
HOLD={'3165a45f810c','ef19b72fd4a3','2711d2ab4946','bad3523ca625','dc10827678a9'}
CHANGES={
 '778f23b92967':dict(req='설명',sub='개편 전 부대'),
 'ad15261bf784':dict(keyword='한미상호방위조약',act='체결',sub='정부·날짜',answer='대한민국 이승만 정부 1953년 10월 1일',date='1953-10-01'),
 '819ae38619ad':dict(req='설명',sub='회의'),
 '68f4b128bd20':dict(req='설립 주체',sub='단체'),
 '188f09b89e56':dict(keyword='신유박해'),
 '6cbb85bb616d':dict(req='설명',sub='사건'),
 'a171f2cb3099':dict(keyword='유엔군과 국군의 서울 퇴각',sub='정부·날짜',answer='대한민국 이승만 정부 1951년 1월 4일',date='1951-01-04'),
 'b5b0d54311aa':dict(answer='한국 독립군·조선혁명군'),
 '4cd922dd4e02':dict(act='지원'),
 '941236a1f985':dict(keyword='대통령 5년 단임 직선제 개헌'),
 '6ff3824dd422':dict(req='설명',sub='기록'),
}
MERGES={'c23ed83dfded':'b5b0d54311aa','8590a8661c53':'941236a1f985'}
def run():
 records=json.loads((ROOT.parent/'historyk-review-notes-2026-10-14 (1).json').read_text())['records']
 fresh=[r for r in records if r.get('updated_at','')>'2026-10-14T02:13:36'];assert len(fresh)==50
 at=time.strftime('%Y-%m-%dT%H:%M:%S');out=[]
 with ps.master.locked(ROOT):
  backup=ROOT/'canonical/proposal-backups/before-ambiguous-notes-2026-10-14.sqlite3'
  if backup.exists():raise ValueError('Already applied')
  with sqlite3.connect(f'file:{ps.master.path(ROOT)}?mode=ro',uri=True) as src:
   with sqlite3.connect(backup) as dst:src.backup(dst)
  with ps.master.connect(ROOT) as db:
   db.execute('begin immediate');before={r['card_id']:ps.snapshot(db,r['card_id']) for r in fresh}
   for r in fresh:
    cid=r['card_id'];c=before[cid]['cards'][0]
    assert cid=='70dcc4c589a3' or all(c.get(k)==v for k,v in r['snapshot'].items()),cid
   for r in fresh:
    cid=r['card_id'];changes={};target=MERGES.get(cid);status='keep';note=r.get('note') or ''
    if cid in HOLD or r.get('status')=='보류':status='held'
    elif target:
     merge(db,cid,target);status='merged'
    elif cid=='28b1c97f67fb':
     removed=[s for s in before[cid]['card_sources'] if (s['session'],s['qnum']) in {(64,12),(65,11)}];assert len(removed)==2
     for s in removed:db.execute('delete from card_sources where card_id=? and map_id=?',(cid,s['map_id']))
     refresh_metrics(db,cid);consolidate_decks(db,cid);status='sources_updated'
    elif cid=='70dcc4c589a3':
     assert before[cid]['cards'][0]['answer']=='진묘수';status='already_applied'
    elif cid in CHANGES or r.get('status')=='수정 승인':
     changes=dict(CHANGES.get(cid,{}))
     if not changes:
      m=re.search(r'키워드(?:를)?\s*"([^"]+)"',note)
      if not m:raise ValueError('Unmapped request '+cid)
      changes={'keyword':m.group(1)}
     c={**before[cid]['cards'][0],**changes};clue=c['keyword']+(' '+c['act'] if c['act'] else '')
     if c['sub']=='정부·날짜':q=clue+': 어느 정부 때이며 정확한 날짜는?'
     elif c['req']=='해당 시대':q=clue+': 해당 '+c['sub']+'은/는?'
     elif c['req']=='설립 주체':q=clue+'를 설립한 단체는?'
     else:q=clue+': '+c['req']+' ('+c['sub']+')에 해당하는 것은?'
     changes.update(question=q,question_image=q);core.set_card(db,cid,changes);status='update'
    review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
    resolution=dict(at=at,status=status,request=r,target_card_id=target,snapshot={k:dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()).get(k) for k in ('keyword','act','req','sub','answer','question','question_image','date','excluded')})
    if cid=='28b1c97f67fb':
     review.setdefault('ignored_sources',[]).extend([dict(s,reason='순서 학습 문항 연결 제외',at=at) for s in removed])
    review.setdefault('history',[]).append(dict(operation='ambiguous_notes_apply',resolution=resolution));review['final_logic_resolution']=resolution
    review['after']=ps.master.values(dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()))
    db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(review),cid))
    out.append(dict(card_id=cid,keyword=before[cid]['cards'][0]['keyword'],status=status,changes=changes,target_card_id=target))
   for r in fresh:
    cid=r['card_id'];db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps(dict(operation='ambiguous_notes_apply',before=before[cid],after=ps.snapshot(db,cid),request=r,backup=str(backup)))))
   db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
   for t in ('cards','card_sources','card_answers','distractors'):db.execute('insert or replace into meta values(?,?)',('count_'+t,str(db.execute('select count(*) from '+t).fetchone()[0])))
  ps.master.export_unlocked(ROOT)
 report=dict(at=at,counts=dict(Counter(x['status'] for x in out)),records=out,check=ps.master.check(ROOT))
 (ROOT/'analysis/reports/AMBIGUOUS_NOTES_APPLIED_2026-10-14.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report['counts'],ensure_ascii=False))
if __name__=='__main__':run()
