"""Read-only factual review ledger. Pending is never converted to valid automatically."""
from pathlib import Path
from datetime import datetime,timezone
import sqlite3,json,hashlib,collections,sys
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'analysis/reports';OUT=D/'FACT_ANSWER_ALL2536_2026-10-08.json'
def run(decision_path=None):
 dbpath=ROOT/'canonical/cards.sqlite3';before=hashlib.sha256(dbpath.read_bytes()).hexdigest()
 db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
 active={x['card_id']:dict(x) for x in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null order by card_id')};db.close()
 if OUT.exists():r=json.loads(OUT.read_text());assert r['database_sha256']==before
 else:
  r=dict(started_at='2026-10-08T09:17:30+00:00',database_sha256=before,target=len(active),question_used=False,card_values_changed=False,records=[])
  pilot=json.loads((D/'FACT_ANSWER_PILOT20_2026-10-08.json').read_text())
  for x in pilot['records']:
   assert x['snapshot']==active[x['card_id']]
   r['records'].append(dict(card_id=x['card_id'],snapshot=x['snapshot'],verdict=x['verdict'],finding=x['finding'],sources=x['sources'],answer_value_error_confirmed=x['answer_value_error_confirmed'],evidence_origin='20장 테스트 재사용',reviewed_at=pilot['completed_at']))
 if decision_path:
  decision=json.loads(Path(decision_path).read_text());seen={x['card_id'] for x in r['records']}
  for x in decision['records']:
   assert x['card_id'] in active and x['card_id'] not in seen and x['sources']
   assert x['verdict'] in ['정답 타당','조건 부족으로 확정 불가','수정 필요','근거 충돌로 유보']
   x=dict(x,snapshot=active[x['card_id']],reviewed_at=datetime.now(timezone.utc).isoformat(),evidence_origin=Path(decision_path).name)
   r['records'].append(x);seen.add(x['card_id'])
 assert hashlib.sha256(dbpath.read_bytes()).hexdigest()==before
 seen={x['card_id'] for x in r['records']};assert len(seen)==len(r['records'])
 for x in r['records']:assert active[x['card_id']]==x['snapshot']
 r.update(reviewed=len(seen),remaining=len(active)-len(seen),pending_ids=[cid for cid in active if cid not in seen],counts=dict(collections.Counter(x['verdict'] for x in r['records'])),complete=seen==set(active),last_recorded_at=datetime.now(timezone.utc).isoformat())
 r['limitations']='공식 사료·기관 자료·전문 백과의 근거를 실제 확인한 카드만 집계한다. 미검토는 미검토로 유지한다. 원문 문항·질문 대조는 별도이고 복수 답을 허용한다. 유일성·답 전체의 완전성은 보증하지 않는다. 카드·사용자 상태·메모·웹 UI 변경 없음. 기존 논리 검토 태그와 별개다.'
 OUT.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 def clean(v):return str(v or '').replace('|','／').replace('\n',' ')
 t=f'# 전체 정답 근거 검토 — 진행 기록\n\n근거 검토 {r["reviewed"]:,} / {r["target"]:,}장. 미검토 {r["remaining"]:,}장. 전체 완료: {r["complete"]}.\n\n결과: {r["counts"]}.\n\n'+r['limitations']+'\n\n## 개별 판정\n\n| ID | 키워드 | 행위 | 요구조건 | 세부 | 정답 | 판정 | 사유 | 근거 |\n|---|---|---|---|---|---|---|---|---|\n'
 for x in r['records']:
  s=x['snapshot'];links=', '.join(f'[자료 {i}]({u})' for i,u in enumerate(x['sources'],1))
  t+='| '+' | '.join(clean(v) for v in [x['card_id'],s['keyword'],s['act'],s['req'],s['sub'],s['answer'],x['verdict'],x['finding'],links])+' |\n'
 t+='\n## 미검토 카드 ID\n\n'+', '.join(r['pending_ids'])+'\n';OUT.with_suffix('.md').write_text(t)
 print(json.dumps({k:r[k] for k in ['reviewed','remaining','counts','complete']},ensure_ascii=False))
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else None)
