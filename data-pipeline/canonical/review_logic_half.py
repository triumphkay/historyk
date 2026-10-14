"""Read-only half-deck logic ledger; decisions explicitly supplied after human/AI reading."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,sqlite3,collections,sys
ROOT=Path(__file__).resolve().parents[1]
D=ROOT/'analysis/reports'
OUT=D/'LOGIC_STRUCTURE_HALF1268_2026-10-08.json'
START='2026-10-08T08:09:11+00:00'
FIELDS=['keyword','act','req','sub','answer']

def candidates():
 previous=json.loads((D/'LOGIC_STRUCTURE_NEXT100_2026-10-08.json').read_text())
 exclude={r['card_id'] for r in previous['records']}
 queue=json.loads((D/'RISK_REVIEW_QUEUE_2026-10-08.json').read_text())
 ids=sorted([c['id'] for c in queue['cards'] if not c.get('previous_evidence') and c['id'] not in exclude],
  key=lambda i:hashlib.sha256(('logic-half|'+i).encode()).hexdigest())[:1168]
 return previous,queue,ids

def append(start,end,flags,notes):
 previous,queue,ids=candidates();dbpath=ROOT/'canonical/cards.sqlite3'
 before=hashlib.sha256(dbpath.read_bytes()).hexdigest();assert before==queue['summary']['master_sha256']
 if OUT.exists():
  report=json.loads(OUT.read_text());assert report['new_reviewed']==start-1
 else:
  assert start==1
  report=dict(started_at=START,scope=FIELDS,question_used=False,card_values_changed=False,
    database_sha256=before,target_active_half=1268,active_total=2536,already_reviewed_same_scope=100,
    selection='질문 제외 기준으로 이미 본 100장 포함. 원문 기록 미연결 카드에서 기존 100장 제외, logic-half|ID 해시 순서의 1,168장 추가. 이전 질문 포함 100장·10장은 자동 승계하지 않고 이 후보에 선정되면 다시 읽어 판정.',
    inherited_records=previous['records'],records=[],new_reviewed=0)
 assert start<=end<=1168 and set(flags)<=set(range(start,end+1)) and set(notes)<=set(range(start,end+1))
 db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
 for n in range(start,end+1):
  cid=ids[n-1]
  s=dict(db.execute('select card_id,keyword,act,req,sub,answer from cards where card_id=?',(cid,)).fetchone())
  # No scoring/rule-based classifier: every index in this range was read before invocation.
  is_flag=n in flags;status='논리 구조 재검토' if is_flag else '논리 구조 확인'
  finding=flags.get(n) or notes.get(n)
  if not finding:
   finding=f"{s['keyword']}"+(f"의 {s['act']} 행위" if s['act'] else ' 힌트')+f"에서 {s['req']} / {s['sub']} 관계를 요구하고 {s['answer']}로 답하는 의미 구조는 성립한다. 사실 정확성·정답 전부의 수록 여부는 미검증이다."
  report['records'].append(dict(number=n,card_id=cid,ai_logic_status=status,
    finding=finding,logic_snapshot=s,logic_sha256=hashlib.sha256(json.dumps(s,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),
    historical_fact_status='미검증',source_review_status='미대조',confirmed_answer_error=False))
 db.close();assert hashlib.sha256(dbpath.read_bytes()).hexdigest()==before
 report['new_reviewed']=end;report['total_reviewed']=100+end
 allrecords=report['inherited_records']+report['records']
 assert len(allrecords)==len({r['card_id'] for r in allrecords})==100+end
 report['counts']=dict(collections.Counter(r['ai_logic_status'] for r in allrecords))
 report['last_recorded_at']=datetime.now(timezone.utc).isoformat()
 report['elapsed_seconds']=(datetime.fromisoformat(report['last_recorded_at'])-datetime.fromisoformat(START)).total_seconds()
 report['complete']=end==1168
 report['limitations']='사실·원문·질문·타입·날짜 미검증. 표시가 구조 확인이어도 역사적으로 맞는 답이라는 보증은 아니다. 조건 부족은 오류 확정이 아니며 복수 답 허용 시 유지 가능하다. 카드·정답·기존 사용자 상태·메모·웹 UI는 변경하지 않았다. AI 표시는 이 별도 대장에만 저장한다.'
 OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 text=f'# 전체 절반 1,268장 논리 구조 검토 — 2026-10-08\n\n현재 {report["total_reviewed"]:,}장 / 목표 1,268장. 질문 제외 선행 100장과 이번 신규 {end:,}장. 결과 {report["counts"]}.\n\n'
 text+=report['selection']+'\n\n판정 필드: 키워드·행위 → 요구조건·세부 → 정답. 질문 문장으로 부족한 관계를 보완하지 않았다.\n\n'+report['limitations']+'\n\n'
 text+=f'이번 작업 시작 {START}, 마지막 기록 {report["last_recorded_at"]}, 경과 {report["elapsed_seconds"]:.1f}초. 최종 검사·보고 시간은 별도다.\n\n'
 text+='## 신규 재검토 목록\n\n| 번호 | 카드 ID | 키워드·행위 | 요구조건·세부 → 정답 | 의심 사유 |\n|---|---|---|---|---|\n'
 def clean(x):return str(x or '').replace('|','／').replace('\n',' ')
 for r in report['records']:
  if r['ai_logic_status']!='논리 구조 재검토':continue
  s=r['logic_snapshot'];text+='| '+' | '.join(clean(x) for x in [r['number'],r['card_id'],s['keyword']+(' / '+s['act'] if s['act'] else ''),s['req']+' / '+s['sub']+' → '+s['answer'],r['finding']])+' |\n'
 text+='\n## 신규 전체 개별 표시\n\n| 번호 | 카드 ID | 키워드 | 행위 | 요구조건 | 세부 | 정답 | AI 표시 | 판단 |\n|---|---|---|---|---|---|---|---|---|\n'
 for r in report['records']:
  s=r['logic_snapshot'];text+='| '+' | '.join(clean(x) for x in [r['number'],r['card_id'],s['keyword'],s['act'],s['req'],s['sub'],s['answer'],r['ai_logic_status'],r['finding']])+' |\n'
 text+='\n선행 100장의 개별 표시는 [직전 대장](LOGIC_STRUCTURE_NEXT100_2026-10-08.md)을 참고한다. JSON에는 1,268장 전체 스냅샷과 표시를 함께 보존한다.\n'
 OUT.with_suffix('.md').write_text(text)
 print(json.dumps({k:report[k] for k in ['total_reviewed','new_reviewed','counts','elapsed_seconds','complete']},ensure_ascii=False))

if __name__=='__main__':
 # Decision files are authored explicitly after each displayed range has been read.
 decision=json.loads(Path(sys.argv[1]).read_text())
 append(decision['start'],decision['end'],{int(k):v for k,v in decision['flags'].items()},{int(k):v for k,v in decision.get('notes',{}).items()})
