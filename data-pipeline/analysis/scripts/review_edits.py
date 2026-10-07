"""Apply durable review corrections after card generation, before quiz/DB builds."""
import csv
import json
import os
from pathlib import Path

FIELDS = ('키워드', '행위', '타입', '요구조건', '세부', '정답', '연월일')
# 타입은 types_hand.json(+ktype.py), 세부는 req_hand.json(+subreq.py), 행위는 act_hand.json(+act.py) 이
# 유일한 기준이다. 검토 웹 기록에 남은 옛 값이 파이프라인이 새로 정한 값을 되씌우면 규칙을 고쳐도
# 반영되지 않으므로 이 셋은 여기서 쓰지 않는다. 웹에서 사람이 바꾼 값은 review_edits_sync.py 가 hand 파일로 옮긴다.
APPLY = tuple(f for f in FIELDS if f not in ('타입', '세부', '행위'))

def identity(row):
    # 카드 신원 — 행위도 열쇠다 (청해진 설치 / 청해진 폐지는 서로 다른 카드)
    return tuple(row.get(k, '') or '' for k in ('키워드', '행위', '요구조건', '정답'))

def key_str(row):
    """card_id 를 만드는 글자. 행위가 비면 예전 '키워드|요구조건|정답' 과 같다."""
    return '|'.join(x for x in identity(row) if x)

REQ_HAND = {}
def apply_edits(root, entries):
    global REQ_HAND
    from card_consolidation import consolidate
    consolidate(root)
    _rp = Path(root) / 'analysis/req_hand.json'
    REQ_HAND = json.loads(_rp.read_text(encoding='utf-8')) if _rp.exists() else {}
    """Match source positions AND original identity; never edit unrelated hints.

    A photo and text card can share a mapping ID, so matching only the ID is unsafe.
    Corrections are cumulative from the original snapshot, making replay idempotent.
    """
    missing = []
    files = []
    matched = set()
    for name in ('all.csv', 'all_wrong.csv'):
        path = Path(root) / 'sources/original' / name
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields = reader.fieldnames
            rows = list(reader)
        for row in rows:
            maps = set(row['매핑 ID'].split())
            candidates = []
            for key, edit in entries.items():
                # 손으로 더한 카드(extra_cards)는 매핑 ID 가 없다 — 그때는 신원만으로 짝을 짓는다
                if ((maps & set(edit['maps']) or not edit['maps']) and
                    identity(row) in (identity(edit['before']), identity(edit['after']))):
                    candidates.append((key, edit))
            if len(candidates) > 1:
                raise ValueError('서로 겹치는 수정 기록이 있습니다. 병합 전에 확인이 필요합니다.')
            if candidates:
                key, edit = candidates[0]
                if maps - set(edit['maps']):
                    raise ValueError('새로운 출처가 합쳐진 카드가 있습니다. 수정 범위를 다시 확인해 주세요.')
                row.update({k: edit['after'][k] for k in APPLY})
                # 요구조건·정답이 바뀌면 세부도 따라가야 한다 — 기준은 req_hand.json
                rk = f"{row['키워드']}|{row['요구조건']}|{row['정답']}"
                if rk in REQ_HAND: row['세부'] = REQ_HAND[rk]
                matched.add(key)
        # Avoid silently combining unrelated reviewed cards or inconsistent subtypes.
        seen = set()
        for row in rows:
            k = identity(row)
            if k in seen:
                raise ValueError('수정 결과가 기존 카드와 중복됩니다. 자동 병합하지 않았습니다.')
            seen.add(k)
        files.append((path, fields, rows))
    for key, edit in entries.items():
        if key not in matched:
            missing.append(edit['before']['키워드'])
    if missing:
        raise ValueError('원본에서 찾지 못한 수정 카드: ' + ', '.join(missing[:8]))
    for path, fields, rows in files:
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

if __name__ == '__main__':
    root = Path(os.environ.get('HISTORYK_PIPELINE', os.path.expanduser('~/mnt/historyk/data-pipeline')))
    store = root / 'analysis/review_edits.json'
    if store.exists():
        apply_edits(root, json.loads(store.read_text())['entries'])
        print('검토 웹 수정 적용 완료')
