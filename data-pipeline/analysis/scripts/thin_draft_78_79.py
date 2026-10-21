# -*- coding: utf-8 -*-
"""과다추출 묶음에서 새 키워드를 걷어낸다 (2026-10-21, K 지시).

   한 문항에서 같은 '요구조건 + 정답' 카드가 둘 이상 나오는 묶음은 그대로 두되(기준 가),
   그 묶음 안에서는 **이미 있는 키워드만** 남긴다. 새 키워드는 뺀다.
   묶음 전부가 새 키워드면 그 사실이 통째로 사라지므로 맨 앞 한 장만 남긴다.
   뺀 줄은 지우지 않고 <회차>_제외.csv 로 옮겨 둔다.
"""
import csv, sqlite3, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]

def main():
    db = sqlite3.connect(f'file:{R}/canonical/cards.sqlite3?mode=ro', uri=True)
    old_kw = {r[0] for r in db.execute('select keyword from cards')}
    rows, cols = [], None
    for s in ('78', '79'):
        for f in (f'{s}.csv', f'{s}_오답.csv'):
            p = R / 'sources/original' / f
            with p.open(encoding='utf-8-sig') as fp:
                rd = csv.DictReader(fp); cols = rd.fieldnames
                for r in rd:
                    m = r['매핑 ID']; r['_f'] = f; r['_s'] = s
                    r['_q'] = int(m[2:4]); rows.append(r)
    g = collections.defaultdict(list)
    for r in rows: g[(r['_s'], r['_q'], r['표준 요구조건'], r['정답'])].append(r)
    cut, fallback = set(), []
    for k, v in g.items():
        if len({x['고유 키워드'] for x in v}) < 2: continue
        has = [x for x in v if x['고유 키워드'] in old_kw]
        if has:
            for x in v:
                if x['고유 키워드'] not in old_kw: cut.add(x['매핑 ID'])
        else:
            v2 = sorted(v, key=lambda x: x['매핑 ID'])
            for x in v2[1:]: cut.add(x['매핑 ID'])
            fallback.append((k, v2[0]['고유 키워드'], [x['고유 키워드'] for x in v2[1:]]))
    for s in ('78', '79'):
        out = []
        for f in (f'{s}.csv', f'{s}_오답.csv'):
            p = R / 'sources/original' / f
            keep = [r for r in rows if r['_f'] == f and r['매핑 ID'] not in cut]
            out += [r for r in rows if r['_f'] == f and r['매핑 ID'] in cut]
            with p.open('w', encoding='utf-8-sig', newline='') as fp:
                w = csv.DictWriter(fp, fieldnames=cols); w.writeheader()
                w.writerows({c: r[c] for c in cols} for r in keep)
        p = R / 'sources/original' / f'{s}_제외.csv'
        with p.open('w', encoding='utf-8-sig', newline='') as fp:
            w = csv.DictWriter(fp, fieldnames=cols); w.writeheader()
            w.writerows({c: r[c] for c in sorted(cols, key=cols.index)} for r in sorted(out, key=lambda x: x['매핑 ID']))
        print(f'{s}회 — 뺀 줄 {len(out)}개 → sources/original/{s}_제외.csv')
    print(f'\n총 {len(cut)}장을 뺐다.')
    print(f'\n묶음 전체가 새 키워드라 맨 앞만 남긴 곳 {len(fallback)}개 — 확인 필요')
    for k, keep1, dropped in sorted(fallback):
        print(f"  {k[0]}회 {k[1]:>2}번 {k[2]} → {k[3]}")
        print(f"      남김: {keep1}")
        print(f"      뺌  : {' · '.join(dropped)}")

main()
