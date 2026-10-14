"""Integrate separately inspected photo cards; never modify canonical data."""
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import sqlite3

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'analysis/reports/parallel-facts-2026-10-08'


def main():
    old_path = OUT / 'FINAL_INTEGRATED_REVIEW_2026-10-10.json'
    old = json.loads(old_path.read_text())
    db_path = ROOT / 'canonical/cards.sqlite3'
    db_hash = hashlib.sha256(db_path.read_bytes()).hexdigest()
    db = sqlite3.connect(f'file:{db_path}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    current = {r['card_id']: dict(r) for r in db.execute(
        'select card_id,keyword,act,req,sub,answer from cards where excluded is null')}
    images = {r['card_id']: r['file'] for r in db.execute(
        'select c.card_id,i.file from cards c left join images i on c.image_id=i.image_id '
        "where c.image_id is not null and c.excluded is null")}
    db.close()
    assert len(current) == len(old['records'])
    assert all(current[r['card_id']] == r['snapshot'] for r in old['records'])
    previously_held = {r['card_id'] for r in old['records'] if
                r['snapshot']['keyword'] == '[사진]' and r['verdict'] == '조건 부족으로 확정 불가'}
    expected = set(images)
    assert previously_held <= expected and len(previously_held) == 57 and len(expected) == 116
    reviews = {}
    inputs = {old_path.name: hashlib.sha256(old_path.read_bytes()).hexdigest()}
    names = [f'PHOTO_REVIEW_2026-10-12_batch{n}.json' for n in range(1, 4)]
    names += [f'PHOTO_REVIEW_2026-10-12_extra{n}.json' for n in range(1, 3)]
    for name in names:
        path = OUT / name
        batch = json.loads(path.read_text())
        assert batch['complete'] and not batch['pending_ids']
        inputs[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
        for r in batch['records']:
            cid = r['card_id']
            assert cid in expected and cid not in reviews
            assert r['snapshot'] == current[cid]
            assert r['image_viewed'] is True
            image = ROOT / 'sources/images/unique' / images[cid]
            assert Path(r['image_file']).resolve() == image.resolve()
            assert r['image_sha256'] == hashlib.sha256(image.read_bytes()).hexdigest()
            assert r['verdict'] in {'정답 타당', '수정 필요', '조건 부족으로 확정 불가', '근거 충돌로 유보'}
            assert isinstance(r['answer_value_error_confirmed'], bool)
            assert r['sources'] and all(u.startswith(('http://', 'https://')) for u in r['sources'])
            assert r['visual_observations'] and r['finding'] and r['evidence_detail']
            reviews[cid] = r
    assert set(reviews) == expected
    main_path = OUT / 'PHOTO_REVIEW_2026-10-12_MAIN.json'
    main_review = json.loads(main_path.read_text())
    inputs[main_path.name] = hashlib.sha256(main_path.read_bytes()).hexdigest()
    for cid, decision in main_review['overrides'].items():
        assert cid in reviews
        reviews[cid]['prior_photo_adjudication'] = {k: reviews[cid][k] for k in decision}
        reviews[cid].update(decision)
    for cid, reason in main_review['main_suspect_review'].items():
        assert cid in reviews
        reviews[cid]['main_adjudication_note'] = reason
    records = []
    for r in old['records']:
        r = dict(r)
        if r['card_id'] in reviews:
            photo = reviews[r['card_id']]
            r['previous_integrated_verdict'] = r['verdict']
            for key in ('verdict', 'answer_value_error_confirmed', 'finding', 'sources',
                        'evidence_detail', 'proposed_resolution'):
                r[key] = photo[key]
            r['photo_review'] = photo
            r['sources_reopened_during_final_integration'] = True
        records.append(r)
    counts = dict(Counter(r['verdict'] for r in records))
    result = dict(old)
    result.update(recorded_at=datetime.now(timezone.utc).isoformat(), records=records,
                  counts=counts, database_sha256=db_hash,
                  confirmed_answer_value_errors=sum(r['answer_value_error_confirmed'] for r in records),
                  photo_review_count=116, photo_review_counts=dict(Counter(r['verdict'] for r in reviews.values())),
                  previously_held_photo_counts=dict(Counter(reviews[cid]['verdict'] for cid in previously_held)),
                  photo_review_source_files=inputs,
                  photo_review_limitations='사진 실제 파일을 확인했다. 이전 보고서의 사진 부재는 검토 입력 미첨부이며 실제 파일 누락이 아니었다.',
                  all_answers_factually_confirmed=all(r['verdict'] == '정답 타당' for r in records))
    result['sources_reopened_during_final_integration'] = sum(
        r.get('sources_reopened_during_final_integration', False) for r in records)
    result['limitations'] = [s for s in old['limitations'] if
                             s != '사진만 있는 카드의 실제 이미지는 이 입력에 포함되지 않는다. 정답 명칭의 존재와 사진 식별은 다르다.']
    result['limitations'].append('사진 연결 116장만 이번에 실물 이미지로 재검토했다. 나머지 카드에는 기존 통합 판정을 유지했다.')
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == db_hash
    target = OUT / 'FINAL_INTEGRATED_REVIEW_2026-10-12.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    lines = ['# 사진 재검토 반영 통합 결과', '',
             '기존 사진 보류 57장 모두 실제 파일이 있었다. 이전 보고서의 “사진 없음”은 검토 입력에 사진이 미첨부되었다는 뜻이며 파일 누락이 아니었다.', '',
             '사진 연결 카드 전체 116장을 직접 확인한 별도 판정을 반영했다. 원본 DB·CSV·사용자 메모 변경 없음. 기존 보고서는 과거 기록으로 보존.', '',
             '## 전체 판정', '']
    lines += [f'- {k}: {v}장' for k, v in counts.items()]
    lines += ['', '## 사진 연결 116장 판정', '']
    lines += [f'- {k}: {v}장' for k, v in result['photo_review_counts'].items()]
    lines += ['', '## 기존 사진 보류 57장 재판정', '']
    lines += [f'- {k}: {v}장' for k, v in result['previously_held_photo_counts'].items()]
    lines += ['', '## 범위와 제한', ''] + [f'- {s}' for s in result['limitations']]
    lines += ['', '## 먼저 확인할 사진 카드', '',
              '명칭 정밀화 후보는 정답값 오류 확정과 다르다. 보류는 오답 판정이 아니다.', '',
              '| 카드 ID | 키워드 → 정답 | 판정 | 확인 방향 |',
              '|---|---|---|---|']
    for cid in sorted(reviews):
        r = reviews[cid]
        if r['verdict'] != '정답 타당':
            text = str(r['proposed_resolution']).replace('|', '\\|').replace('\n', ' ')
            label = f"{r['snapshot']['keyword']} → {r['snapshot']['answer']}"
            lines.append(f"| {cid} | {label} | {r['verdict']} | {text} |")
    lines += ['', '## 사진 카드별 대조 기록']
    for cid in sorted(reviews):
        r = reviews[cid]
        lines += ['', f"### {cid} · {r['snapshot']['answer']}", '',
                  f"- 판정: {r['verdict']}", f"- 사진 관찰: {r['visual_observations']}",
                  f"- 사유: {r['finding']}", f"- 근거 대조: {r['evidence_detail']}",
                  f"- 수정·확인 방향: {r['proposed_resolution']}"]
        if r.get('main_adjudication_note'):
            lines.append(f"- 통합 확인: {r['main_adjudication_note']}")
        lines += [f'- 근거: {url}' for url in r['sources']]
    target.with_suffix('.md').write_text('\n'.join(lines) + '\n')
    print(json.dumps({'counts': counts, 'photo_counts': result['photo_review_counts'],
                      'answer_value_errors': result['confirmed_answer_value_errors'],
                      'output': str(target)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
