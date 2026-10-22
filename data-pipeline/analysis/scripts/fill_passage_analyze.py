# -*- coding: utf-8 -*-
"""handchecked 의 passage-analyze 를 지문 키워드에 맞춰 채운다 (2026-10-21, K 지시).

   - 지문에서 뽑힌 키워드마다 한 줄이 되게 한다. 빠진 줄은 보태고, 정답이 어긋나면 맞춘다.
   - 사람이 쓴 줄은 글을 그대로 두고 정답 부분만 고친다.
   - 새로 보태는 줄은 지문이 항목으로 나뉘어 있으면 그 항목을 인용해 '항목[키워드] - 정답',
     아니면 '키워드 - 정답' 으로 쓴다.
   - 카드 관리용으로 넣었던 cards 키는 뺀다 (handchecked 는 키워드만 다룬다).
"""
import csv, json, re, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]

def norm(s): return re.sub(r'[\s·,.\[\]()]', '', s or '')
def kw_of(line):
    m = re.search(r'\[([^\[\]]+)\]\s*-', line)
    if m: return m.group(1).strip()
    return line.rsplit(' - ', 1)[0].strip() if ' - ' in line else line.strip()

def main():
    report = collections.defaultdict(list)
    for s in ('78', '79'):
        cards = collections.defaultdict(list)
        for f in (f'{s}.csv', f'{s}_오답.csv'):
            for r in csv.DictReader((R / 'sources/original' / f).open(encoding='utf-8-sig')):
                m = r['매핑 ID']
                if int(m[4]) == 0: cards[int(m[2:4])].append(r)
        for v in cards.values(): v.sort(key=lambda x: x['매핑 ID'])
        p = R / 'sources/handchecked' / f'{s}.json'
        data = json.loads(p.read_text(encoding='utf-8'))
        for q in data:
            n = q['number']
            old = list(q.get('passage-analyze') or [])
            by_kw = {norm(kw_of(l)): l for l in old}
            lines, used = [], set()
            for c in cards.get(n, []):
                kw, ans = c['고유 키워드'], c['정답']
                hit = by_kw.get(norm(kw))
                if hit is None:
                    for k2, l2 in by_kw.items():
                        if k2 and (k2 in norm(kw) or norm(kw) in k2): hit = l2; break
                if hit is not None:
                    used.add(hit)
                    head, _, tail = hit.rpartition(' - ')
                    if head and tail.strip() != ans:
                        report['정답 고침'].append((s, n, hit, ans)); hit = f'{head} - {ans}'
                    lines.append(hit)
                else:
                    src = next((x for x in (q.get('passage-origin') or [])
                                if len(x) <= 70 and sum(1 for t in re.split(r'[\s·]+', kw) if t and norm(t) in norm(x)) >= 1), None)
                    line = f'{src}[{kw}] - {ans}' if (src and norm(kw) not in norm(src)) else f'{kw} - {ans}'
                    lines.append(line); report['줄 보탬'].append((s, n, line))
            for l in old:
                if l not in used and l not in lines:
                    lines.append(l); report['카드 없는 줄 남김'].append((s, n, l))
            q['passage-analyze'] = lines
            q.pop('cards', None)
        p.write_text(json.dumps(data, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print(f'{s}회 passage-analyze 정리, cards 키 제거')
    for k, v in report.items():
        print(f'\n=== {k}: {len(v)}건')
        for x in v[:40]:
            print('   ' + (f'{x[0]}회 {x[1]:>2}번  {x[2]}' + (f'\n{"":>13}→ 정답 {x[3]}' if len(x) > 3 else '')))

main()
