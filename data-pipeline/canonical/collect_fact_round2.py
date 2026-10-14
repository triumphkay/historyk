"""Collect disjoint 50-card batches without promoting unverified evidence."""
from pathlib import Path
import json, sqlite3, collections, hashlib
from datetime import datetime, timezone
root = Path(__file__).resolve().parents[1]
d = root/'analysis/reports/parallel-facts-2026-10-08'
out = d/'round2'
manifest = json.loads((out/'manifest.json').read_text())
base = json.loads((d/'collected.json').read_text())
direct = json.loads((root/'analysis/reports/FACT_ANSWER_ALL2536_2026-10-08.json').read_text())
dbpath = root/'canonical/cards.sqlite3'
assert hashlib.sha256(dbpath.read_bytes()).hexdigest() == direct['database_sha256']
db = sqlite3.connect(f'file:{dbpath}?mode=ro', uri=True); db.row_factory = sqlite3.Row
current = {r['card_id']:dict(r) for r in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null')}; db.close()
records = list(base['records']); seen = {r['card_id'] for r in direct['records']}
for r in records:
    assert r['card_id'] not in seen and current[r['card_id']] == r['snapshot']
    seen.add(r['card_id'])
batches, errors = [], []
for b in manifest['batches']:
    assigned = {r['card_id']:r for r in json.loads((out/b['assignment']).read_text())['cards']}
    accepted = set()
    path = out/b['result']
    if path.exists():
        try: result = json.loads(path.read_text())
        except json.JSONDecodeError:
            errors.append({'batch':b['assignment'],'error':'JSON 저장 중 또는 형식 오류'}); result = {'records':[]}
        for r in result.get('records',[]):
            cid = r.get('card_id')
            try:
                assert cid in assigned and cid not in seen
                assert r['snapshot'] == assigned[cid] == current[cid]
                assert r['verdict'] in ['정답 타당','수정 필요','조건 부족으로 확정 불가','근거 충돌로 유보']
                assert r['finding'] and r['evidence_detail'] and isinstance(r['answer_value_error_confirmed'],bool)
                missing_image = assigned[cid]['keyword'] == '[사진]' and r['verdict'] == '조건 부족으로 확정 불가' and r['answer_value_error_confirmed'] is False
                assert isinstance(r['sources'],list) and (r['sources'] or missing_image) and all(isinstance(u,str) and u.startswith(('https://','http://')) for u in r['sources'])
            except (AssertionError,KeyError):
                errors.append({'batch':b['assignment'],'card_id':cid,'error':'배정·스냅샷·근거 형식 검증 실패'}); continue
            records.append(dict(r,assignment_file='round2/'+b['assignment'],integration_status='담당 근거 검토 기록 · 통합 확인 대기'))
            seen.add(cid); accepted.add(cid)
        expected = set(assigned)-accepted
        if set(result.get('pending_ids',[])) != expected: errors.append({'batch':b['assignment'],'error':'미검토 목록 불일치'})
    batches.append(dict(b,collected=len(accepted),remaining=len(assigned)-len(accepted)))
pending = sorted(set(current)-seen)
report = dict(recorded_at=datetime.now(timezone.utc).isoformat(),target=len(current),direct_reviewed=len(direct['records']),agent_records=len(records),pending=len(pending),pending_ids=pending,complete=not pending,final_integration_complete=False,counts=dict(collections.Counter(r['verdict'] for r in records)),batches=batches,validation_errors=errors,records=records)
(d/'ALL_PROGRESS.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
t = f'# 전체 정답 검토 진행\n\n대상 {len(current):,}장. 직접 검토 {len(direct["records"]):,}장. 담당 근거 기록 {len(records):,}장(최종 통합 확인 전). 미검토 {len(pending):,}장.\n\n'
t += '담당 검토 기록이 있다는 사실과 최종 통합 검증 완료를 구분한다. 원본 DB·사용자 메모·상태 변경 없음. 1차 담당은 모두 종료했고, 아래는 50장 이하 재배정 현황이다.\n\n| 묶음 | 배정 | 근거 기록 | 남음 |\n|---|---:|---:|---:|\n'
for b in batches: t += f'| {b["assignment"]} | {b["count"]} | {b["collected"]} | {b["remaining"]} |\n'
t += f'\n담당 판정 집계: {report["counts"]}. 형식 검증 문제: {len(errors)}건.\n'
(d/'ALL_PROGRESS.md').write_text(t)
print(json.dumps({k:report[k] for k in ['target','direct_reviewed','agent_records','pending','counts','validation_errors']},ensure_ascii=False))
