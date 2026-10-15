"""Snapshot-aware progress: generated candidates never count as verified."""
import json,sqlite3
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('keyword','act','req','sub','answer')
def run():
 db=sqlite3.connect(f'file:{ROOT}/canonical/cards.sqlite3?mode=ro',uri=True);db.row_factory=sqlite3.Row
 reviewed={};errors=[]
 for p in (ROOT/'analysis/reports').glob('DISTRACTOR_REVIEW_PART_*.json'):
  data=json.loads(p.read_text()); records=data.get('records',[]) if isinstance(data,dict) else data
  for r in records:
   cid=r['card_id']
   if cid in reviewed:errors.append('duplicate:'+cid)
   reviewed[cid]=r
 rows=[]
 for c in db.execute("select * from cards where tier='필수' and excluded is null order by card_id"):
  opts=[r[0] for r in db.execute('select distinct option from distractors where card_id=? order by option',(c['card_id'],))]
  r=reviewed.get(c['card_id']);state='pending'
  if r:
   if not all(r.get('snapshot',{}).get(k)==c[k] for k in FIELDS):errors.append('snapshot:'+c['card_id'])
   elif r.get('status')=='short_answer':state='short_answer_proposed'
   elif r.get('status')=='verified' and r.get('sources') and len(set(r.get('options',[])))>=4:state='awaiting_main_review'
   else:errors.append('incomplete:'+c['card_id'])
  rows.append(dict(card_id=c['card_id'],snapshot={k:c[k] for k in FIELDS},candidate_count=len(opts),state=state))
 summary=dict(total=len(rows),states=dict(Counter(r['state'] for r in rows)),under_four=sum(r['candidate_count']<4 for r in rows),validation_errors=errors,final_verified=0)
 (ROOT/'analysis/reports/DISTRACTOR_REVIEW_PROGRESS.json').write_text(json.dumps(dict(summary=summary,records=rows),ensure_ascii=False,indent=2))
 print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':run()
