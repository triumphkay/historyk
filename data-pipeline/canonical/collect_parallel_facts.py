"""Validate and collect agent evidence; do not silently promote it to final approval."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse
import sqlite3, json, hashlib, collections
ROOT = Path(__file__).resolve().parents[1]
D = ROOT / 'analysis/reports/parallel-facts-2026-10-08'

def collect():
    manifest = json.loads((D / 'manifest.json').read_text())
    dbpath = ROOT / 'canonical/cards.sqlite3'
    assert hashlib.sha256(dbpath.read_bytes()).hexdigest() == manifest['database_sha256'], 'Database changed: review snapshots need reconciling'
    db = sqlite3.connect(f'file:{dbpath}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    active = {r['card_id']: dict(r) for r in db.execute('select card_id,keyword,act,req,sub,answer from cards where excluded is null')}
    db.close()
    records, seen, shards, errors = [], set(), [], []
    for shard in manifest['shards']:
        assignment = json.loads((D / shard['assignment']).read_text())['cards']
        assigned = {r['card_id']: r for r in assignment}
        assert len(assigned) == shard['count']
        for cid, snapshot in assigned.items():
            assert active[cid] == snapshot
        path = D / shard['result']
        if not path.exists():
            shards.append(dict(shard, collected=0, remaining=len(assigned), status='검토 중 · 결과 저장 전'))
            continue
        try:
            result = json.loads(path.read_text())
        except json.JSONDecodeError:
            errors.append({'file': path.name, 'error': 'Invalid JSON; writer may still be saving'})
            continue
        accepted = set()
        for r in result.get('records', []):
            cid = r.get('card_id')
            why = []
            if cid not in assigned: why.append('Outside assignment')
            elif r.get('snapshot') != assigned[cid]: why.append('Snapshot absent or mismatched')
            if cid in seen or cid in accepted: why.append('Duplicate card ID')
            if r.get('verdict') not in ['정답 타당', '조건 부족으로 확정 불가', '수정 필요', '근거 충돌로 유보']: why.append('Invalid verdict')
            if not isinstance(r.get('answer_value_error_confirmed'), bool): why.append('Missing error confirmation flag')
            if not r.get('finding') or not r.get('evidence_detail'): why.append('Missing rationale or evidence detail')
            urls = r.get('sources', [])
            if not isinstance(urls, list) or not urls or any(not isinstance(u, str) or urlparse(u).scheme not in ['http', 'https'] or not urlparse(u).netloc for u in urls):
                why.append('Missing or invalid evidence URLs')
            if why:
                errors.append({'file': path.name, 'card_id': cid, 'error': '; '.join(why)})
                continue
            accepted.add(cid)
            records.append(dict(r, assignment_file=shard['assignment'], integration_status='담당 근거 검토 기록 · 통합 확인 대기'))
        seen.update(accepted)
        declared = set(result.get('pending_ids', []))
        expected = set(assigned) - accepted
        if declared != expected:
            errors.append({'file': path.name, 'error': 'Declared pending IDs do not match validated records'})
        if result.get('complete') and expected:
            errors.append({'file': path.name, 'error': 'Premature complete flag'})
        shards.append(dict(shard, collected=len(accepted), remaining=len(expected), status='담당 검토 완료' if not expected else '검토 중'))
    assert hashlib.sha256(dbpath.read_bytes()).hexdigest() == manifest['database_sha256']
    report = dict(recorded_at=datetime.now(timezone.utc).isoformat(), assigned=manifest['assigned'], collected=len(records), remaining=manifest['assigned']-len(records), final_approval=False, shards=shards, counts=dict(collections.Counter(r['verdict'] for r in records)), validation_errors=errors, records=records)
    (D / 'collected.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    text = '# 병렬 정답 검토 진행\n\n'
    text += f'배정 {report["assigned"]:,}장. 담당 검토 기록 수집 {len(records):,}장. 미수집 {report["remaining"]:,}장. 기존 직접 검토 66장과 별도 집계.\n\n'
    text += '수집은 형식·배정·현재 카드 내용과의 일치 확인이며, 역사적 근거의 최종 재확인을 뜻하지 않는다. 원본 데이터와 메모는 수정하지 않는다.\n\n'
    text += '| 담당 | 배정 | 수집 | 남음 | 상태 |\n|---|---:|---:|---:|---|\n'
    for s in shards: text += f'| {s["assignment"]} | {s["count"]} | {s["collected"]} | {s["remaining"]} | {s["status"]} |\n'
    text += '\n## 의심 항목 — 통합 재확인 대기\n\n'
    for r in records:
        if r['verdict'] != '정답 타당':
            text += f'- {r["card_id"]} — {r["snapshot"]["keyword"]}: {r["verdict"]}. {r["finding"]}\n'
    text += f'\n형식 검증 문제: {len(errors)}건. 담당 기록 파일의 자세한 근거는 collected.json 참고.\n'
    (D / 'PROGRESS.md').write_text(text)
    print(json.dumps({k: report[k] for k in ['assigned','collected','remaining','counts','validation_errors']}, ensure_ascii=False))

if __name__ == '__main__': collect()
