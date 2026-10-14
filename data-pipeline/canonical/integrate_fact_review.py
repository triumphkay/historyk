"""Integrate historical review ledgers without changing canonical card data.

This validates coverage and review provenance, not historical truth by automation.
Human/AI adjudication records must exist separately before a final report is made.
"""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
from urllib.parse import urlparse
import hashlib
import json
import sqlite3
import argparse

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'analysis/reports'
OUT = REPORTS / 'parallel-facts-2026-10-08'
VERDICTS = {'정답 타당', '수정 필요', '조건 부족으로 확정 불가', '근거 충돌로 유보'}


def read(path):
    return json.loads(path.read_text())


def assemble():
    dbpath = ROOT / 'canonical/cards.sqlite3'
    before = hashlib.sha256(dbpath.read_bytes()).hexdigest()
    direct = read(REPORTS / 'FACT_ANSWER_ALL2536_2026-10-08.json')
    assert before == direct['database_sha256'], 'Canonical database changed since review'
    db = sqlite3.connect(f'file:{dbpath}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    current = {r['card_id']: dict(r) for r in db.execute(
        'select card_id,keyword,act,req,sub,answer from cards where excluded is null')}
    db.close()
    first = direct['records'] + read(OUT / 'ALL_PROGRESS.json')['records']
    errors = []
    seen = set()
    for r in first:
        cid = r.get('card_id')
        if cid in seen:
            errors.append({'card_id': cid, 'error': 'duplicate first-pass ID'})
        seen.add(cid)
        if current.get(cid) != r.get('snapshot'):
            errors.append({'card_id': cid, 'error': 'first-pass snapshot mismatch'})
        if r.get('verdict') not in VERDICTS or not r.get('finding'):
            errors.append({'card_id': cid, 'error': 'missing verdict or rationale'})
        if not isinstance(r.get('answer_value_error_confirmed'), bool):
            errors.append({'card_id': cid, 'error': 'invalid answer-error flag'})
        missing_image = (r['snapshot']['keyword'] == '[사진]' and
                         r['verdict'] == '조건 부족으로 확정 불가' and
                         r['answer_value_error_confirmed'] is False)
        urls = r.get('sources')
        if not isinstance(urls, list) or (not urls and not missing_image):
            errors.append({'card_id': cid, 'error': 'missing evidence URLs'})
        elif any(urlparse(u).scheme not in ('https', 'http') or not urlparse(u).netloc for u in urls):
            errors.append({'card_id': cid, 'error': 'invalid evidence URL'})
    if seen != set(current):
        errors.append({'error': 'first-pass coverage mismatch',
                       'missing': sorted(set(current)-seen), 'extra': sorted(seen-set(current))})
    original = {r['card_id']: r for r in first}
    suspects = {r['card_id'] for r in first if r['verdict'] != '정답 타당'}
    audits = {}
    manifest = read(OUT / 'integration-audit/manifest.json')
    assignment_ids = set()
    for batch in manifest['batches']:
        folder = OUT / 'integration-audit'
        assignment = read(folder / batch['assignment'])['records']
        assigned = {r['card_id']: r for r in assignment}
        if assignment_ids.intersection(assigned):
            errors.append({'error': 'overlapping audit assignments'})
        assignment_ids.update(assigned)
        for cid, r in assigned.items():
            if r != original.get(cid):
                errors.append({'card_id': cid, 'error': 'audit assignment differs from first-pass record'})
        result = read(folder / batch['result'])
        accepted = set()
        for r in result['records']:
            cid = r['card_id']
            if cid not in assigned or cid in audits:
                errors.append({'card_id': cid, 'error': 'unassigned or duplicate audit ID'})
            if r.get('snapshot') != current.get(cid):
                errors.append({'card_id': cid, 'error': 'audit snapshot mismatch'})
            if r.get('previous_verdict') != original.get(cid, {}).get('verdict'):
                errors.append({'card_id': cid, 'error': 'audit previous verdict mismatch'})
            if r.get('verdict') not in VERDICTS or not r.get('finding') or not r.get('evidence_detail'):
                errors.append({'card_id': cid, 'error': 'incomplete audit evidence'})
            if not isinstance(r.get('answer_value_error_confirmed'), bool):
                errors.append({'card_id': cid, 'error': 'invalid audit answer-error flag'})
            urls = r.get('sources')
            missing_image = (r['snapshot']['keyword'] == '[사진]' and
                             r['verdict'] == '조건 부족으로 확정 불가')
            if not isinstance(urls, list) or (not urls and not missing_image):
                errors.append({'card_id': cid, 'error': 'missing audit URLs'})
            elif any(urlparse(u).scheme not in ('https', 'http') or not urlparse(u).netloc for u in urls):
                errors.append({'card_id': cid, 'error': 'invalid audit URL'})
            audits[cid] = r
            accepted.add(cid)
        if accepted != set(assigned) or result.get('pending_ids') or not result.get('complete'):
            errors.append({'error': 'audit batch incomplete', 'batch': batch['result']})
    if set(audits) != suspects or assignment_ids != suspects:
        errors.append({'error': 'suspect coverage mismatch', 'missing': sorted(suspects-set(audits)),
                       'extra': sorted(set(audits)-suspects)})
    prior_main = read(OUT / 'MAIN_SUSPECT_AUDIT_2026-10-08.json')['records']
    prior_conflicts = []
    for r in prior_main:
        newer = audits.get(r['card_id'])
        if not newer:
            errors.append({'card_id': r['card_id'], 'error': 'prior main audit not covered'})
        elif (r['verdict'], r['answer_value_error_confirmed']) != (
                newer['verdict'], newer['answer_value_error_confirmed']):
            prior_conflicts.append({'card_id': r['card_id'], 'prior': r, 'audit': newer})
    after = hashlib.sha256(dbpath.read_bytes()).hexdigest()
    assert before == after, 'Canonical database changed during validation'
    return dict(recorded_at=datetime.now(timezone.utc).isoformat(), database_sha256=before,
                target=len(current), first_pass_count=len(first), suspect_count=len(audits),
                first_pass_counts=dict(Counter(r['verdict'] for r in first)),
                audit_counts=dict(Counter(r['verdict'] for r in audits.values())),
                validation_errors=errors, prior_main_conflicts=prior_conflicts,
                original=original, audits=audits, current=current)


def finalize(report):
    """Require explicit adjudication and quality coverage; never infer a pass."""
    errors = list(report['validation_errors'])
    adjudications = {}
    inputs = [REPORTS / 'FACT_ANSWER_ALL2536_2026-10-08.json',
              ROOT / 'CARDS.md',
              OUT / 'ALL_PROGRESS.json', OUT / 'MAIN_SUSPECT_AUDIT_2026-10-08.json',
              OUT / 'integration-audit/manifest.json']
    inputs += sorted((OUT / 'integration-audit').glob('assignment-*.json'))
    inputs += sorted((OUT / 'integration-audit').glob('result-*.json'))
    for i in range(1, 4):
        path = OUT / f'main-integration-review-{i:02}.json'
        inputs.append(path)
        for r in read(path)['records']:
            cid = r['card_id']
            if cid in adjudications or cid not in report['audits']:
                errors.append({'card_id': cid, 'error': 'duplicate or unassigned adjudication'})
            if r.get('verdict') not in VERDICTS or not r.get('rationale'):
                errors.append({'card_id': cid, 'error': 'adjudication missing rationale/verdict'})
            if not isinstance(r.get('sources_reopened'), bool):
                errors.append({'card_id': cid, 'error': 'adjudication source provenance missing'})
            if not isinstance(r.get('answer_value_error_confirmed'), bool):
                errors.append({'card_id': cid, 'error': 'adjudication answer-error flag missing'})
            if r.get('snapshot', report['current'][cid]) != report['current'][cid]:
                errors.append({'card_id': cid, 'error': 'adjudication snapshot mismatch'})
            adjudications[cid] = r
    if set(adjudications) != set(report['audits']):
        errors.append({'error': 'adjudication coverage mismatch'})
    approved = {cid for cid, r in report['original'].items() if r['verdict'] == '정답 타당'}
    quality_ids = set()
    flags = {}
    quality_decisions = {}
    for i in range(1, 3):
        path = OUT / f'main-positive-quality-{i:02}.json'
        inputs.append(path)
        quality = read(path)
        ids = quality['checked_ids']
        if len(ids) != len(set(ids)) or quality_ids.intersection(ids):
            errors.append({'error': 'duplicate quality-check IDs'})
        quality_ids.update(ids)
        for r in quality['flags']:
            if r['card_id'] not in ids or r['card_id'] in flags:
                errors.append({'card_id': r['card_id'], 'error': 'invalid quality flag'})
            flags[r['card_id']] = r
        for r in quality.get('records', []):
            cid = r['card_id']
            if cid in quality_decisions or cid not in ids:
                errors.append({'card_id': cid, 'error': 'invalid quality adjudication ID'})
            if r.get('verdict') not in VERDICTS or not r.get('rationale'):
                errors.append({'card_id': cid, 'error': 'quality adjudication missing verdict/rationale'})
            if not isinstance(r.get('sources_reopened'), bool) or not isinstance(r.get('answer_value_error_confirmed'), bool):
                errors.append({'card_id': cid, 'error': 'quality adjudication provenance missing'})
            quality_decisions[cid] = r
    if quality_ids != approved:
        errors.append({'error': 'positive ledger quality coverage mismatch',
                       'missing': sorted(approved-quality_ids), 'extra': sorted(quality_ids-approved)})
    path = OUT / 'MAIN_FINAL_DECISIONS_2026-10-10.json'
    inputs.append(path)
    main = read(path)
    overrides = {r['card_id']: r for r in main['records']}
    spotchecks = {r['card_id']: r for r in main.get('positive_source_spotchecks', [])}
    if len(overrides) != len(main['records']):
        errors.append({'error': 'duplicate main decisions'})
    accepted = main.get('accepted_positive_quality_decision_ids', [])
    if len(accepted) != len(set(accepted)):
        errors.append({'error': 'duplicate accepted quality decisions'})
    for cid in accepted:
        if cid not in quality_decisions:
            errors.append({'card_id': cid, 'error': 'accepted quality decision missing'})
        elif cid not in overrides:
            overrides[cid] = dict(quality_decisions[cid],
                                  main_disposition='메인이 근거·관계와 제안 판정을 읽고 채택')
    required = set(flags) | {r['card_id'] for r in report['prior_main_conflicts']}
    if not required.issubset(overrides):
        errors.append({'error': 'unresolved quality flags/main conflicts',
                       'missing': sorted(required-set(overrides))})
    for cid, r in overrides.items():
        if cid not in report['current'] or r.get('verdict') not in VERDICTS or not r.get('rationale'):
            errors.append({'card_id': cid, 'error': 'invalid main decision'})
        if not isinstance(r.get('sources_reopened'), bool) or not isinstance(r.get('answer_value_error_confirmed'), bool):
            errors.append({'card_id': cid, 'error': 'main provenance flags missing'})
    assert not errors, json.dumps(errors, ensure_ascii=False)
    merged = []
    for cid, first in sorted(report['original'].items()):
        audit = report['audits'].get(cid)
        adjudication = overrides.get(cid, adjudications.get(cid))
        latest = adjudication or first
        entry = dict(card_id=cid, snapshot=first['snapshot'], verdict=latest['verdict'],
                     answer_value_error_confirmed=latest['answer_value_error_confirmed'],
                     finding=latest.get('rationale', latest.get('finding')),
                     sources=latest.get('sources', (audit or first)['sources']),
                     evidence_detail=(latest.get('evidence_detail') or latest.get('rationale')
                                      or (audit or first).get('evidence_detail') or first['finding']),
                     proposed_resolution=latest.get('proposed_resolution', (audit or first).get('proposed_resolution')),
                     first_pass_verdict=first['verdict'],
                     independent_audit_verdict=audit['verdict'] if audit else None,
                     integration_status='통합 판정 기록 완료',
                     evidence_record_quality_checked=True,
                     sources_reopened_during_final_integration=(latest.get('sources_reopened', False)
                                                                or spotchecks.get(cid, {}).get('sources_reopened', False)),
                     provenance=dict(first_pass=first, independent_audit=audit,
                                     integration_adjudication=adjudications.get(cid),
                                     positive_quality_flag=flags.get(cid), main_decision=overrides.get(cid),
                                     positive_quality_adjudication=quality_decisions.get(cid),
                                     main_positive_spotcheck=spotchecks.get(cid)))
        assert not entry['answer_value_error_confirmed'] or entry['verdict'] == '수정 필요'
        if not entry['sources']:
            assert entry['snapshot']['keyword'] == '[사진]' and entry['verdict'] == '조건 부족으로 확정 불가'
        assert all(urlparse(u).scheme in ('https', 'http') and urlparse(u).netloc for u in entry['sources'])
        merged.append(entry)
    dbhash = hashlib.sha256((ROOT / 'canonical/cards.sqlite3').read_bytes()).hexdigest()
    assert dbhash == report['database_sha256']
    counts = dict(Counter(r['verdict'] for r in merged))
    final = dict(recorded_at=datetime.now(timezone.utc).isoformat(), target=report['target'],
                 final_integration_complete=True, all_answers_factually_confirmed=all(r['verdict']=='정답 타당' for r in merged),
                 database_sha256=dbhash, card_values_changed=False, question_used=False,
                 validation_errors=[], pending_integration_ids=[], counts=counts,
                 confirmed_answer_value_errors=sum(r['answer_value_error_confirmed'] for r in merged),
                 first_pass_coverage=len(report['original']), suspect_audit_coverage=len(report['audits']),
                 positive_record_quality_coverage=len(quality_ids),
                 positive_record_quality_flags=len(flags),
                 sources_reopened_during_final_integration=sum(r['sources_reopened_during_final_integration'] for r in merged),
                 limitations=[
                     '통합 완료는 모든 답의 무오류 확증을 뜻하지 않는다. 조건 부족·근거 충돌·수정 필요 판정을 보존한다.',
                     '기존 정답 타당 기록은 카드와 근거 설명의 적합성을 점검했다. 모든 원문 URL을 이번 단계에서 재열람한 것은 아니다.',
                     '사진만 있는 카드의 실제 이미지는 이 입력에 포함되지 않는다. 정답 명칭의 존재와 사진 식별은 다르다.',
                     '복수 정답을 허용하며 저장된 답의 타당성과 가능한 모든 답의 완전성은 구분한다.',
                     '정답값 오류는 현재 요구조건을 유지할 때의 판정이다. 답을 보존하고 요구조건을 바꾸는 수정안과 구분한다.',
                     '원문 문제·질문·사용자 메모를 이번 카드 사실 검증의 근거로 사용하지 않았다.'
                 ],
                 source_files={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
                 records=merged)
    (OUT / 'FINAL_INTEGRATED_REVIEW_2026-10-10.json').write_text(json.dumps(final, ensure_ascii=False, indent=2)+'\n')
    text = '# 카드 사실 검토 최종 통합 결과\n\n'
    text += f'전체 {len(merged):,}장의 판정 기록 통합 완료. 이는 모든 카드가 정확하다는 승인이 아니다. 원본 데이터 변경 없음.\n\n'
    text += '| 최종 판정 | 카드 수 |\n|---|---:|\n'
    for verdict in ['정답 타당', '수정 필요', '조건 부족으로 확정 불가', '근거 충돌로 유보']:
        text += f'| {verdict} | {counts.get(verdict, 0):,} |\n'
    text += f'\n정답값 오류 확인: {final["confirmed_answer_value_errors"]}장(수정 필요의 부분집합).\n\n'
    text += f'수정 필요 중 나머지 {counts.get("수정 필요", 0)-final["confirmed_answer_value_errors"]}장은 정답값 오류 확정이 아니라 요구관계·행위·단서 표현 등의 수정 후보다.\n\n'
    photos = sum(r['verdict']=='조건 부족으로 확정 불가' and r['snapshot']['keyword']=='[사진]' for r in merged)
    text += f'조건 부족 중 {photos}장은 실제 사진이 없는 이미지 카드다. 원문 URL을 이번에 재열람하지 못한 기록도 별도로 제한을 기재했다.\n\n'
    text += '이 파일과 같은 이름의 JSON이 최종 통합본이다. ALL_PROGRESS.json/md는 별도의 1차 수집 집계이며 최종 판정으로 사용하지 않는다.\n\n'
    text += f'전체 활성 ID·스냅샷 검증 {len(merged):,}장, 의심 항목 독립 재검토 {len(report["audits"])}장, 기존 정상 기록 품질 점검 {len(quality_ids):,}장. 누락·중복·스냅샷 및 형식 오류 0건.\n\n'
    text += '## 검증 범위와 제한\n\n' + ''.join('- '+s+'\n' for s in final['limitations'])
    text += f'\n이번 최종 단계에서 실제 원문을 다시 연 기록: {final["sources_reopened_during_final_integration"]}장. 기존 기록의 근거 URL 존재와 원문 재열람을 구분했다.\n\n'
    text += '## 이전 메인 판정과의 충돌 조정\n\n'
    for conflict in report['prior_main_conflicts']:
        r = next(r for r in merged if r['card_id']==conflict['card_id'])
        text += f'- `{r["card_id"]}` {r["snapshot"]["keyword"]}: {r["verdict"]}. {r["finding"]}\n'
    text += '\n## 정답값 오류 확인 카드\n\n| 카드 | 현재 정답 | 수정·확인 방향 |\n|---|---|---|\n'
    for r in merged:
        if r['answer_value_error_confirmed']:
            s = r['snapshot']
            cells = [s['keyword']+' · '+r['card_id'], s['answer'], r['proposed_resolution'] or '상세 판정 참조']
            text += '| '+' | '.join(str(c).replace('|','\\|').replace('\n',' ') for c in cells)+' |\n'
    for verdict in ['수정 필요', '조건 부족으로 확정 불가', '근거 충돌로 유보']:
        text += f'\n## {verdict}\n\n'
        for r in merged:
            if r['verdict'] != verdict:
                continue
            s = r['snapshot']
            text += f'### {s["keyword"]} · `{r["card_id"]}`\n\n'
            text += f'- 행위: {s["act"] or "—"} / 요구조건: {s["req"]} / 세부: {s["sub"] or "—"} / 현재 정답: {s["answer"]}\n'
            text += f'- 판정 사유: {r["finding"]}\n'
            text += f'- 정답값 오류: {"확인" if r["answer_value_error_confirmed"] else "확정하지 않음"}\n'
            if r['proposed_resolution']:
                text += '- 수정·확인 방향: '+r['proposed_resolution']+'\n'
            if r['sources']:
                text += '- 근거: '+', '.join(f'[자료 {i+1}]({u})' for i,u in enumerate(r['sources']))+'\n'
            else:
                text += '- 근거 제한: 사진 미제공으로 이미지 식별 불가.\n'
            text += '\n'
    (OUT / 'FINAL_INTEGRATED_REVIEW_2026-10-10.md').write_text(text)
    print(json.dumps({k: v for k, v in final.items() if k not in ('records', 'source_files', 'limitations')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--finalize', action='store_true')
    args = parser.parse_args()
    report = assemble()
    if args.finalize:
        finalize(report)
    else:
        print(json.dumps({k: v for k, v in report.items()
                          if k not in ('original', 'audits', 'current')}, ensure_ascii=False, indent=2))
