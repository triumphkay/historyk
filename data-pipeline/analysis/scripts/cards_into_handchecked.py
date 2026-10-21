# -*- coding: utf-8 -*-
"""추출한 카드를 handchecked JSON 에 적어 넣는다 (2026-10-21, K 요청).

   사람이 쓴 passage-analyze·analyze 는 건드리지 않고, 문항마다 'cards' 키를 더한다.
   한 줄이 카드 한 장이고, 앞머리는 그 카드가 나온 자리다 (지문 / ①~⑤).
   카드가 안 나온 선택지는 '(카드 없음)' 으로 남겨 빠진 자리가 보이게 한다.
"""
import csv, json, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]
MARK = ['지문', '①', '②', '③', '④', '⑤']

def line(r):
    kw = r['고유 키워드']
    act = f" ({r['행위']})" if (r['행위'] or '').strip() else ''
    sub = (r['세부'] or '-').strip() or '-'
    date = f" · {r['연월일']}" if (r['연월일'] or '').strip() else ''
    return f"{kw}{act} | {r['키워드 타입']} | {r['표준 요구조건']}/{sub} → {r['정답']}{date}"

def main():
    for s in ('78', '79'):
        rows = collections.defaultdict(list)
        for deck, f in [('정답', f'{s}.csv'), ('오답', f'{s}_오답.csv')]:
            for r in csv.DictReader((R / 'sources/original' / f).open(encoding='utf-8-sig')):
                m = r['매핑 ID']; r['_deck'] = deck
                rows[(int(m[2:4]), int(m[4]))].append(r)
        p = R / 'sources/handchecked' / f'{s}.json'
        data = json.loads(p.read_text(encoding='utf-8'))
        for q in data:
            n = q['number']; out = []
            for slot in range(0, 6):
                got = sorted(rows.get((n, slot), []), key=lambda x: x['매핑 ID'])
                if got:
                    for r in got: out.append(f"{MARK[slot]} {line(r)}")
                elif slot > 0:
                    out.append(f"{MARK[slot]} (카드 없음)")
            new = {}
            for k, v in q.items():
                if k == 'cards': continue        # 지난 번에 넣은 것은 버리고 새로 쓴다
                new[k] = v
                if k == 'analyze': new['cards'] = out
            if 'cards' not in new: new['cards'] = out
            q.clear(); q.update(new)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'{s}회 {len(data)}문항에 cards 추가')

main()
