"""Validate semantic reviewer coverage; retain separate mechanical checks and main decisions."""
import collections,hashlib,json,sqlite3
from pathlib import Path

FIELDS=('card_id','keyword','act','req','sub','answer','type','tier','excluded')

def collect(root):
    folder=root/'analysis/reports/logic-recheck-2026-10-13';expected={};records={};errors=[];hashes=set()
    for i in range(12):
        source=json.loads((folder/f'input-{i}.json').read_text());hashes.add(source['snapshot_hash'])
        subset={r['card_id']:r for r in source['cards']}
        if expected.keys()&subset.keys():errors.append(f'input overlap {i}')
        expected.update(subset)
        path=folder/f'result-{i}.json'
        if not path.exists():errors.append(f'missing result {i}');continue
        result=json.loads(path.read_text())
        if result['snapshot_hash']!=source['snapshot_hash']:errors.append(f'hash mismatch {i}')
        ids=[r['card_id'] for r in result['records']]
        if set(ids)!=set(subset) or len(ids)!=len(set(ids)):errors.append(f'coverage mismatch {i}')
        for r in result['records']:
            if r['verdict'] not in ('pass','needs_review','ambiguous') or not r.get('reason'):errors.append('invalid verdict '+r['card_id'])
            records[r['card_id']]={**r,'part':i,'snapshot':subset.get(r['card_id'])}
    with sqlite3.connect(f'file:{root/"canonical/cards.sqlite3"}?mode=ro',uri=True) as db:
        db.row_factory=sqlite3.Row;current={r['card_id']:dict(r) for r in db.execute('select * from cards')}
        if set(current)!=set(expected):errors.append('current ID mismatch')
        for cid,s in expected.items():
            if any(current[cid][k]!=v for k,v in s.items()):errors.append('snapshot drift '+cid)
        photo_corrections=[]
        for cid,r in records.items():
            c=current[cid]
            r['scope']='excluded' if c['excluded'] else 'learning' if c['tier']=='필수' else 'held'
            if r['verdict']=='needs_review' and r['issue_type']=='insufficient_hint':
                r['agent_original']={k:r[k] for k in ('verdict','reason','issue_type')}
                r.update(verdict='ambiguous',main_resolution='힌트의 식별력 부족 후보는 확정 논리 오류와 구분. 복수 정답·축약 단서를 허용하는 사용자 기준 적용.')
            # This is a relation review, not visual identification. Omitted input images
            # do not justify calling an actual registered photo absent.
            if c['keyword']=='[사진]' and r['verdict']!='pass' and ('사진' in r['reason']) and any(w in r['reason'] for w in ['없어','제공되지','snapshot','판단할 수 없다','이미지']):
                image=db.execute('select file from images where image_id=?',(c['image_id'],)).fetchone()
                if image and (root/'sources/images/unique'/image[0]).exists() and c['req'] in ('문화유산 명칭','문화유산/양식','해당 시대'):
                    r['agent_original']={k:r[k] for k in ('verdict','reason','issue_type')}
                    r.update(verdict='pass',reason='등록된 사진을 단서로 명칭·양식·시대를 묻는 연결 구조는 적절합니다. 실제 사진 식별·편년의 사실 검증은 이번 범위가 아닙니다.',issue_type='none',main_resolution='사진 미제공이라는 검토 범위 혼동 정정')
                    photo_corrections.append(cid)
    scopes={scope:dict(collections.Counter(r['verdict'] for r in records.values() if r['scope']==scope)) for scope in ('learning','held','excluded')}
    return {'format':'historyk-logic-recheck-v1','recorded_at':'2026-10-13','method':'전체 카드별 키워드·행위 → 요구조건·세부 → 정답 의미 관계 검토. 역사적 사실 전면 재검증 아님.',
            'complete':not errors and len(records)==len(expected)==len(current),'snapshot_hash':next(iter(hashes)) if len(hashes)==1 else None,
            'counts':dict(collections.Counter(r['verdict'] for r in records.values())),'scopes':scopes,'total':len(expected),'reviewed':len(records),
            'errors':errors,'photo_scope_corrections':photo_corrections,'records':list(records.values())}
