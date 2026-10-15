"""검토 상태·메모만 저장한다. 2026-10-15

   카드 내용은 건드리지 않으므로 CSV·앱 DB 내보내기를 하지 않는다 —
   상태와 메모는 배포 대상이 아니다. store.save 는 카드 수정용이라 매번 export 를 돌린다.
   이력은 store.save 와 같은 자리(reviews.payload.history · edit_events)에 남긴다.
"""
import json, sqlite3, time
from pathlib import Path
import store as master

def set_review(root, card_id, status, note, revision):
    root = Path(root)
    if status not in master.STATUSES: raise ValueError('검토 상태가 올바르지 않습니다.')
    if not isinstance(note, str) or len(note) > 5000: raise ValueError('메모가 너무 깁니다.')
    with master.locked(root), master.connect(root) as db:
        db.execute('begin immediate')
        rev = db.execute("select value from master_meta where key='revision'").fetchone()[0]
        if str(revision) != rev:
            raise ValueError('다른 화면에서 데이터가 바뀌었습니다. 새로고침 후 다시 저장해 주세요.')
        row = db.execute('select payload from reviews where card_id=?', (card_id,)).fetchone()
        if not row: raise ValueError('카드를 찾을 수 없습니다.')
        e = json.loads(row['payload'])
        at = time.strftime('%Y-%m-%dT%H:%M:%S')
        event = {'at': at, 'status': status, 'note': note, 'previous_status': e.get('status'),
                 'previous_note': e.get('note'), 'operation': 'set_review'}
        e.setdefault('history', []).append(event)
        e.update(status=status, note=note)
        db.execute('update reviews set payload=? where card_id=?', (master.dumps(e), card_id))
        db.execute('insert into edit_events(card_id,at,payload) values (?,?,?)', (card_id, at, master.dumps(event)))
        db.execute("update master_meta set value=? where key='revision'", (str(int(rev) + 1),))
        db.commit()
    return {'card_id': card_id, 'status': status, 'revision': str(int(rev) + 1),
            'message': '검토 상태를 저장했습니다.'}
