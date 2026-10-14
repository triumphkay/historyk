"""User-confirmed linkage proposals only. No SQL writes, commits or fact approval.

plan(db) accepts a sqlite3 connection (including the main transaction's connection)
or a database path, opened with mode=ro. Returned IDs are stable legacy IDs, not
recomputed identities. Merges require an alias/lineage record before retirement.
"""
import json
import sqlite3
from pathlib import Path


FIELDS = ('keyword', 'act', 'req', 'sub', 'answer')
FEEDBACK = Path(__file__).resolve().parents[2] / 'historyk-proposal-feedback-2026-10-13 (2).json'


def plan(db):
    """Return a JSON-serializable proposal; execute SELECT statements only.

    Source allocations are lineage, not independent evidence for a new claim.
    Consumers must compare full before/source snapshots inside their transaction,
    preserve every original ID, reconcile dependent tables and recompute metrics.
    An unresolved operation must not be applied.
    """
    owned = not isinstance(db, sqlite3.Connection)
    conn = sqlite3.connect(Path(db).resolve().as_uri() + '?mode=ro', uri=True) if owned else db
    try:
        def rows(sql, args=()):
            cur = conn.execute(sql, args)
            names = [d[0] for d in cur.description]
            return [dict(zip(names, row)) for row in cur.fetchall()]

        cards = {r['card_id']: r for r in rows('SELECT * FROM cards ORDER BY card_id')}
        sources = rows('SELECT * FROM card_sources ORDER BY card_id, map_id')
        feedback = json.loads(FEEDBACK.read_text(encoding='utf-8'))
        result = dict(format='historyk-record-linkage-plan-v1', writes_database=False,
                      historical_facts_approved=False, updates=[], new_cards=[],
                      merges=[], preserved=[], source_allocation=[], unresolved=[],
                      feedback_file=FEEDBACK.name)

        def propose(original, expected, target, target_id=None, evidence_ids=()):
            old = cards.get(original)
            if old is None or tuple(old[k] for k in FIELDS) not in (expected, target):
                result['unresolved'].append(dict(card_id=original, reason='missing_or_changed_original', expected=list(expected)))
                return
            matches = [c for c in cards.values() if tuple(c[k] for k in FIELDS) == target and c['card_id'] != original]
            if target_id and target_id in cards and cards[target_id] not in matches:
                candidate = cards[target_id]
                # Explicit existing legacy equivalent: the only allowed normalization.
                if tuple(candidate[k] for k in FIELDS) != (target[0], None, expected[2], '-', target[4]):
                    result['unresolved'].append(dict(card_id=target_id, reason='reuse_target_changed'))
                    return
                matches.append(candidate)
            if len(matches) > 1:
                result['unresolved'].append(dict(card_id=original, reason='multiple_exact_targets', candidates=[c['card_id'] for c in matches]))
                return
            destination = matches[0]['card_id'] if matches else original
            before = cards[destination]
            after = dict(zip(FIELDS, target))
            question = (f'{target[0]}를 편찬한 당시의 왕은?' if target[3] == '왕'
                        else f'{target[0]}의 대표 편찬자는?' if target[3] == '대표 편찬자'
                        else f'{target[0]}의 발표 연도는?')
            after.update(question=question)
            after['question_image'] = after['question']
            if target[0] in ('삼국사기', '발해고', '삼국유사', '유교구신론'):
                after.update(type='문화', type_sub='기록')
            result['updates'].append(dict(card_id=destination, before=before, changes=after,
                                          authority='explicit_user_instruction', feedback_ids=list(evidence_ids)))
            origin_ids = [original] if destination == original else [destination, original]
            allocation = [dict(s, original_card_id=s['card_id'], target_card_id=destination)
                          for s in sources if s['card_id'] in origin_ids]
            result['source_allocation'].extend(allocation)
            if destination != original:
                result['merges'].append(dict(original_card_id=original, target_card_id=destination,
                    before=old, preserve_original_id_as_alias=True, delete_original=False,
                    map_ids_to_preserve={i: [s['map_id'] for s in sources if s['card_id'] == i] for i in origin_ids},
                    dependent_rows={table: rows(f'SELECT * FROM {table} WHERE card_id=?', (original,))
                                    for table in ('card_answers', 'distractors', 'reviews', 'deck_rows', 'edit_events')}))

        propose('17c1a7af815b', ('해동삼국', None, '실시한 국왕', '-', '고려 인종'),
                ('삼국사기', '편찬', '해당 시대', '왕', '고려 인종'), '17297500dad7', ('17c1a7af815b',))
        propose('adcd0c8fc750', ('해동삼국', None, '주도/관련 인물', '-', '김부식'),
                ('삼국사기', '편찬', '주도/관련 인물', '대표 편찬자', '김부식'), '51053807cd78', ('adcd0c8fc750',))
        propose('ffd5853e0d37', ('남북국', None, '실시한 국왕', '-', '조선 정조'),
                ('발해고', '편찬', '해당 시대', '왕', '조선 정조'), evidence_ids=('ffd5853e0d37',))
        propose('03e1e7c9a93b', ('기이편', None, '실시한 국왕', '-', '고려 충렬왕'),
                ('삼국유사', '편찬', '해당 시대', '왕', '고려 충렬왕'))
        propose('ecdd011dac67', ('유교 3대문제', None, '실시한 국왕', '-', '대한제국 순종'),
                ('유교구신론', '발표', '해당 시대', '발표 연도', '1909년'))

        # Identification uses existing exact cards, with all their own sources intact.
        for cid in ('6ff3824dd422', '4242d9aabb6c', 'c783765ea7ff', 'cb322604f872'):
            if cid in cards:
                result['preserved'].append(dict(card_id=cid, before=cards[cid],
                    map_ids_to_preserve=[s['map_id'] for s in sources if s['card_id'] == cid]))
            else:
                result['unresolved'].append(dict(card_id=cid, reason='missing_identification_card'))

        target = dict(keyword='유교 3대문제', act=None, req='문화유산/양식', sub='기록', answer='유교구신론')
        exact = [c for c in cards.values() if all(c[k] == v for k, v in target.items())]
        if exact:
            result['preserved'].extend(dict(card_id=c['card_id'], before=c,
                map_ids_to_preserve=[s['map_id'] for s in sources if s['card_id'] == c['card_id']]) for c in exact)
        elif any(u['card_id'] == 'ecdd011dac67' for u in result['updates']):
            # Leave actual ID allocation to the integrating transaction.
            result['new_cards'].append(dict(plan_key='유교3대문제-identification', card_id=None,
                fields=dict(target, type='설명', type_sub=None, question='관련된 책·기록은?',
                            question_image='관련된 책·기록은?', date=None),
                original_card_ids=['ecdd011dac67'], source_allocation=[dict(s,
                    original_card_id=s['card_id'], target_plan_key='유교3대문제-identification',
                    allocation_kind='user_confirmed_split_lineage') for s in sources if s['card_id'] == 'ecdd011dac67']))
        result['feedback_records'] = [r for r in feedback['records'] if r['card_id'] in
                                     ('17c1a7af815b', 'adcd0c8fc750', 'ffd5853e0d37', '13fc2c75c907')]
        result['unresolved'].append(dict(card_id='13fc2c75c907', reason='기이편 note attached to unrelated 부여풍 추대; do not apply to that ID; current explicit instruction authorizes 03e1e7c9a93b'))
        result['integration_requirements'] = [
            'Compare all before rows and source snapshots in one transaction; abort on drift.',
            'Preserve original IDs and full source tuples, including side, slot and hint; never synthesize reverse links.',
            'Merges are proposals only: retain original records until aliases and all dependent rows are reconciled; do not sum aggregate metrics.',
            'Allocate a collision-checked new ID for plan_key; source lineage is not new exam evidence.',
            'Keep historical fact approval separate; do not adopt stale generic questions from feedback.']
        return result
    finally:
        if owned:
            conn.close()
