"""Independent five-field review ledger; explicit decisions supplied after reading."""
from pathlib import Path
from datetime import datetime, timezone
import sqlite3,json,hashlib,collections,sys
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'analysis/reports'
OUT=D/'LOGIC_STRUCTURE_ALL2536_2026-10-08.json'
def run(path):
 decision=json.loads(Path(path).read_text()); prior=json.loads((D/'LOGIC_STRUCTURE_HALF1268_2026-10-08.json').read_text())
 inherited=prior['inherited_records']+prior['records'];seen={r['card_id'] for r in inherited}
 dbpath=ROOT/'canonical/cards.sqlite3';before=hashlib.sha256(dbpath.read_bytes()).hexdigest()
 assert before==prior['database_sha256']
 db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
 candidates=[dict(s) for s in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null order by card_id') if s['card_id'] not in seen]
 assert len(candidates)==1268
 if OUT.exists():r=json.loads(OUT.read_text())
 else:r=dict(started_at=datetime.now(timezone.utc).isoformat(),scope=['keyword','act','req','sub','answer'],database_sha256=before,question_used=False,card_values_changed=False,inherited_records=inherited,records=[],remaining_target=1268)
 start,end=decision['start'],decision['end'];assert len(r['records'])==start-1 and start<=end<=1268
 flags={int(k):v for k,v in decision['flags'].items()};notes={int(k):v for k,v in decision.get('notes',{}).items()}
 assert set(flags)<=set(range(start,end+1))
 for n in range(start,end+1):
  s=candidates[n-1]
  finding=flags.get(n) or notes.get(n) or '키워드·행위에서 요구조건·세부에 따라 해당 유형의 정답을 연결하는 구조는 성립한다. 역사적 사실·답의 완전성은 미검증이다.'
  r['records'].append(dict(number=n,card_id=s['card_id'],ai_logic_status='논리 구조 재검토' if n in flags else '논리 구조 확인',finding=finding,logic_snapshot=s,logic_sha256=hashlib.sha256(json.dumps(s,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),historical_fact_status='미검증',source_review_status='미대조',confirmed_answer_error=False))
 db.close();assert hashlib.sha256(dbpath.read_bytes()).hexdigest()==before
 allrows=r['inherited_records']+r['records'];assert len(allrows)==len({s['card_id'] for s in allrows})
 r.update(total_reviewed=len(allrows),new_reviewed=end,counts=dict(collections.Counter(s['ai_logic_status'] for s in allrows)),complete=end==1268,last_recorded_at=datetime.now(timezone.utc).isoformat(),limitations='질문·사진·원문·역사적 사실 미검증. 복수 정답 허용. 재검토는 오류 확정이 아니다. 원본 카드·사용자 상태·메모·웹 UI 변경 없음. 사진만 제시된 힌트는 이 다섯 필드만으로 연결을 확인할 수 없어 재검토로 분리했다.')
 OUT.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
 def clean(v):return str(v or '').replace('|','／').replace('\n',' ')
 text=f'# 전체 카드 논리 구조 검토\n\n검토 {len(allrows):,} / 2,536장. 결과: {r["counts"]}.\n\n키워드·행위 → 요구조건·세부 → 정답만 검토했다.\n\n'+r['limitations']+'\n\n## 전체 재검토 목록\n\n| 카드 ID | 키워드 | 행위 | 요구조건 | 세부 | 정답 | 사유 |\n|---|---|---|---|---|---|---|\n'
 for row in allrows:
  if row['ai_logic_status']!='논리 구조 재검토':continue
  s=row['logic_snapshot'];text+='| '+' | '.join(clean(v) for v in [s['card_id'],s['keyword'],s['act'],s['req'],s['sub'],s['answer'],row['finding']])+' |\n'
 text+='\n## 이번 나머지 개별 표시\n\n| 번호 | 카드 ID | 키워드 | 행위 | 요구조건 | 세부 | 정답 | 표시 | 사유 |\n|---|---|---|---|---|---|---|---|---|\n'
 for row in r['records']:
  s=row['logic_snapshot'];text+='| '+' | '.join(clean(v) for v in [row['number'],s['card_id'],s['keyword'],s['act'],s['req'],s['sub'],s['answer'],row['ai_logic_status'],row['finding']])+' |\n'
 text+='\n기존 절반의 개별 판정은 [이전 기록](LOGIC_STRUCTURE_HALF1268_2026-10-08.md)에 보존되어 있으며 전체 JSON에는 모든 판정을 함께 수록했다.\n'
 OUT.with_suffix('.md').write_text(text)
 print(json.dumps({k:r[k] for k in ['total_reviewed','new_reviewed','counts','complete']},ensure_ascii=False))
if __name__=='__main__':run(sys.argv[1])
