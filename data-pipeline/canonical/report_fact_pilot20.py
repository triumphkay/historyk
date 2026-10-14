"""Generate a read-only factual pilot report from explicitly reviewed decisions."""
from pathlib import Path
import json,sqlite3,hashlib,collections
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'analysis/reports'
r=json.loads((D/'fact_pilot20_decisions_2026-10-08.json').read_text())
dbpath=ROOT/'canonical/cards.sqlite3';before=hashlib.sha256(dbpath.read_bytes()).hexdigest()
db=sqlite3.connect(f'file:{dbpath}?mode=ro',uri=True);db.row_factory=sqlite3.Row
assert len(r['records'])==len({x['card_id'] for x in r['records']})==20
for n,row in enumerate(r['records'],1):
 row['number']=n;row['logic_group']='논리 구조 확인' if n<=10 else '논리 구조 재검토'
 row['snapshot']=dict(db.execute('select card_id,keyword,act,req,sub,answer from cards where card_id=?',(row['card_id'],)).fetchone())
 row['answer_value_error_confirmed']=False
db.close();assert hashlib.sha256(dbpath.read_bytes()).hexdigest()==before
r['completed_at']=datetime.now(timezone.utc).isoformat();r['elapsed_seconds']=(datetime.fromisoformat(r['completed_at'])-datetime.fromisoformat(r['started_at'])).total_seconds()
r['counts']=dict(collections.Counter(x['verdict'] for x in r['records']));r['database_sha256']=before;r['card_values_changed']=False
r['limitations']='질문·원문 문항 대조는 하지 않았다. 기존 정답의 타당성과 요구 관계를 검증했고 유일성·가능한 정답 전부는 확증하지 않았다. 복수 답을 허용한다. 수정 필요는 요구조건 보강 제안이며 정답 값 오류 확정이 아니다. 추정 및 조건부 판정은 개별 사유에 명시했다. 20장의 의도 표본이며 전체 오류율을 추정하지 않는다.'
out=D/'FACT_ANSWER_PILOT20_2026-10-08.json';out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
text=f'# 정답 사실검증 테스트 20장\n\n시작: {r["started_at"]}\n\n완료: {r["completed_at"]}\n\n소요: {r["elapsed_seconds"]:.1f}초 (대상 선정·검색·근거 대조·기록 포함). 최종 보고 시간은 별도.\n\n결과: {r["counts"]}. 정답 값 자체의 사실 오류 확정: 0건.\n\n'+r['selection']+'\n\n'+r['limitations']+'\n\n원본 카드·메모·기존 검토 표시는 변경하지 않았다.\n\n'
for row in r['records']:
 s=row['snapshot'];text+=f'## {row["number"]}. {s["keyword"]} — {row["verdict"]}\n\n'
 text+=f'카드 ID: {row["card_id"]}. 기존 표시: {row["logic_group"]}.\n\n행위: {s["act"] or "없음"}. 요구조건: {s["req"]}. 세부: {s["sub"]}. 정답: {s["answer"]}.\n\n'+row['finding']+'\n\n근거: '+', '.join(f'[자료 {i}]({u})' for i,u in enumerate(row['sources'],1))+'.\n\n'
out.with_suffix('.md').write_text(text)
print(json.dumps({'counts':r['counts'],'elapsed_seconds':r['elapsed_seconds'],'unchanged_database':True},ensure_ascii=False))
