"""10-14 재생성으로 덮인 오답 선택지의 출처 딱지를 되살린다.

   2026-10-14 refresh_distractors.py 가 모든 오답 선택지의 source 를
   '현재 카드 기반 후보 · 의미 검토 필요' 한 가지로 덮었다. 그래서 실제 시험에 나온
   오답(기출)과 그날 기계가 만든 후보를 구분할 수 없게 됐다.

   되살릴 근거는 같은 DB 안에 있다 — refresh 가 남긴 edit_events 의 before 에
   원래 행이 그대로 들어 있다. 거기서 못 찾으면 10-14 직전 백업에서 찾는다.
   (카드, 보여줄 정답, 선택지) 세 쌍이 정확히 일치할 때만 되살린다. 추측하지 않는다.

   선택지 내용은 건드리지 않는다. source 딱지와, 새 후보가 하나도 없는 카드의
   pool_status 만 되돌린다.
"""
import json, sqlite3, sys, time
from pathlib import Path
from collections import Counter, defaultdict
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'canonical'))
import store as master
NEW = '자동 후보 · 의미 검토 필요'          # 10-14 에 새로 생긴 선택지
BAK = ROOT / 'canonical/proposal-backups/before-distractor-refresh-2026-10-14.sqlite3'

def sources(db):
    """(card_id, shown_answer, option) -> 원래 딱지,  card_id -> 이전 pool_status"""
    pairs, prev = {}, {}
    for cid, payload in db.execute('select card_id,payload from edit_events'):
        d = json.loads(payload)
        if d.get('operation') != 'refresh_distractor_candidates':
            continue
        prev[cid] = d.get('previous_pool_status')
        for o in d.get('before') or []:
            pairs[(o['card_id'], o['shown_answer'], o['option'])] = o['source']
    if BAK.exists():
        with sqlite3.connect(f'file:{BAK}?mode=ro', uri=True) as b:
            for r in b.execute('select card_id,shown_answer,option,source from distractors'):
                pairs.setdefault((r[0], r[1], r[2]), r[3])
    return pairs, prev

def run(apply=False):
    with master.locked(ROOT), master.connect(ROOT) as db:
        db.execute('begin immediate')
        pairs, prev = sources(db)
        rows = [dict(r) for r in db.execute('select * from distractors')]
        found = defaultdict(list)
        for r in rows:
            found[r['card_id']].append(pairs.get((r['card_id'], r['shown_answer'], r['option'])))
        lab, restored, kept = Counter(), 0, 0
        for r in rows:
            src = pairs.get((r['card_id'], r['shown_answer'], r['option'])) or NEW
            lab[src] += 1
            if src == r['source']:
                continue
            (restored := restored + 1) if src != NEW else (kept := kept + 1)
            if apply:
                db.execute('update distractors set source=? where card_id=? and shown_answer=? and rank=?',
                           (src, r['card_id'], r['shown_answer'], r['rank']))
        # 새 후보가 하나도 없는 카드는 10-14 이전과 선택지가 같다 -> 검토 상태도 되돌린다
        back = [cid for cid, v in found.items() if all(v) and cid in prev]
        if apply:
            at = time.strftime('%Y-%m-%dT%H:%M:%S')
            for cid in back:
                db.execute('update cards set pool_status=? where card_id=?', (prev[cid], cid))
            db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                       ('*', at, master.dumps(dict(operation='restore_distractor_sources', at=at,
                        labels=dict(lab), restored=restored, new_labelled=kept, pool_status_back=len(back)))))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            db.commit()
        else:
            db.rollback()
    summary = dict(options=len(rows), restored=restored, new=lab[NEW],
                   pool_status_back=len(back), labels=dict(lab))
    if apply:
        master.export_unlocked(ROOT)
        (ROOT / 'analysis/reports/DISTRACTOR_SOURCE_RESTORE_2026-10-15.json').write_text(
            json.dumps(summary, ensure_ascii=False, indent=2))
    print(('[적용] ' if apply else '[미리보기] ') + json.dumps(summary, ensure_ascii=False))

if __name__ == '__main__':
    run('--apply' in sys.argv)
