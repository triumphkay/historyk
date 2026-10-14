"""Temporary-copy integration tests. Never edit production data."""
import csv,json,shutil,sqlite3,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review-web'))
import server
import store

class MasterTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
  (self.root/'canonical').mkdir();shutil.copyfile(store.path(store.ROOT),store.path(self.root))
  shutil.copytree(store.ROOT/'sources/handchecked',self.root/'sources/handchecked')
  self.review=server.Review(self.root)
  self.cid=self.review.catalog()['cards'][0]['card_id']
 def tearDown(self):self.tmp.cleanup()
 def payload(self,cid=None):
  d=self.review.detail(cid or self.cid)
  return {'card_id':d['card']['card_id'],'revision':d['revision'],'values':d['values'],'status':'확인 완료','note':'시험 메모',
   'settings':{k:d['card'][k] or '' for k in ['question','question_image','form','image_id','tier','excluded']}}
 def test_preserved_ids_sources_and_final_values(self):
  before=self.review.detail(self.cid);p=self.payload();p['values']['키워드']+=' 확인';p['values']['정답']='시험용 답';p['settings']['question']='시험용 질문은?';p['settings']['excluded']='시험 제외'
  result=self.review.save(p);self.assertEqual(self.cid,result['card_id']);after=self.review.detail(self.cid)
  self.assertEqual(before['sources'],after['sources']);self.assertEqual(after['card']['answer'],'시험용 답');self.assertEqual(after['edit']['note'],'시험 메모')
  self.assertEqual(after['card']['excluded'],'시험 제외');self.assertEqual(after['distractors'],[])
  # Export never touches the legacy rules or uses them as input.
  (self.root/'analysis').mkdir(exist_ok=True);(self.root/'analysis/review_edits.json').write_text('invalid old data')
  store.export(self.root);self.assertEqual(self.review.detail(self.cid)['card']['answer'],'시험용 답');store.check(self.root)
  with sqlite3.connect(self.root/'output/historyk.db') as d:self.assertEqual(d.execute('select answer from cards where card_id=?',(self.cid,)).fetchone()[0],'시험용 답')
 def test_export_idempotent_and_csv_consistent(self):
  files=[self.root/'sources/original'/n for n in ['all.csv','all_wrong.csv']]
  before=[p.read_bytes() for p in files];store.export(self.root);self.assertEqual(before,[p.read_bytes() for p in files]);store.check(self.root)
 def test_stale_and_duplicate_rollback(self):
  p=self.payload();self.review.save(p)
  with self.assertRaisesRegex(ValueError,'바뀌었습니다'):self.review.save(p)
  ids=[c['card_id'] for c in self.review.catalog()['cards']];p=self.payload();p['values']=self.review.detail(ids[1])['values'];rev=store.revision(self.root)
  with self.assertRaisesRegex(ValueError,'이미'):self.review.save(p)
  self.assertEqual(rev,store.revision(self.root))
 def test_invalid_image_rollback(self):
  p=self.payload();p['settings']['image_id']='missing';rev=store.revision(self.root)
  with self.assertRaises(ValueError):self.review.save(p)
  self.assertEqual(rev,store.revision(self.root))
 def test_source_change_warns_without_overwrite(self):
  old=self.review.detail(self.cid);s=old['sources'][0];f=self.root/f"sources/handchecked/{s['session']}.json";data=json.loads(f.read_text());next(q for q in data if q['number']==s['qnum'])['question']='변경된 원문';f.write_text(json.dumps(data))
  changes=self.review.catalog()['source_changes'];self.assertTrue(any(self.cid in x['cards'] for x in changes));self.assertEqual(old,self.review.detail(self.cid))
 def test_failed_export_committed_master_can_recover(self):
  p=self.payload()
  with patch.object(store,'export_unlocked',side_effect=OSError('test failure')):result=self.review.save(p)
  self.assertIn('재실행',result['message']);self.assertEqual('시험 메모',self.review.detail(self.cid)['edit']['note'])
  recovered=server.Review(self.root);self.assertEqual('시험 메모',recovered.detail(self.cid)['edit']['note']);store.check(self.root)
 def test_status_only_does_not_change_card_or_distractors(self):
  old=self.review.detail(self.cid);p=self.payload();p.pop('settings');self.review.save(p);new=self.review.detail(self.cid)
  self.assertEqual(old['card'],new['card']);self.assertEqual(old['distractors'],new['distractors'])
 def test_question_edit_keeps_card_answers_consistent(self):
  p=self.payload();p['settings']['question']='수정한 질문?';self.review.save(p)
  with store.connect(self.root) as d:self.assertTrue(all(r[0]=='수정한 질문?' for r in d.execute('select question from card_answers where card_id=?',(self.cid,))))
 def test_excluded_card_removed_from_study_order(self):
  p=self.payload();p['settings']['excluded']='사용자 제외';self.review.save(p)
  self.assertIsNone(self.review.detail(self.cid)['card']['study_order'])
  p=self.payload();p['settings']['excluded']='';p['settings']['tier']='필수';self.review.save(p)
  self.assertIsNotNone(self.review.detail(self.cid)['card']['study_order'])
 def test_existing_production_db_preserved_in_master(self):
  with sqlite3.connect(store.ROOT/'output/historyk.db') as before,store.connect(self.root) as after:
   for table in ['cards','card_sources','exam_questions','card_answers','distractors','images','requirements']:
    self.assertEqual(before.execute('select * from '+table+' order by 1,2').fetchall(),[tuple(r) for r in after.execute('select * from '+table+' order by 1,2')],table)

if __name__=='__main__':unittest.main()
