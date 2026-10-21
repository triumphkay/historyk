# -*- coding: utf-8 -*-
"""78·79 초안을 기존 카드에 맞춰 붙인다 (2026-10-21, K 지시).

   키워드가 이미 있는데 축·행위·정답 표기가 달라 새 카드가 되던 것들을 기존 카드로 모은다.
     1) 행위만 달라 겹침        → 기존 카드의 행위로
     2) 정답에 날짜가 붙어 안 맞음 → 기존의 세부·정답·행위로 (2026-10-20 연도 카드 정비 때문)
     3) 복합 정답 순서만 다름     → 기존 순서로
     4) 같은 축인데 정답이 다름   → 아래 WANT 표대로 기존 정답으로 (K 판단)
   세부가 서로 달라 질문 자체가 다른 것은 건드리지 않는다 (별개 카드다).
"""
import csv, re, sqlite3, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]
FILES = ['78.csv', '79.csv', '78_오답.csv', '79_오답.csv']
WANT = {'진번·임둔 복속': '고조선', '대야성 전투': '백제 의자왕·신라 선덕여왕',
        '비담·염종의 난': '신라 선덕여왕', '고창 전투': '신라 경순왕', '불국사 삼층석탑': '신라',
        '인조반정': '조선 광해군', '병인양요': '조선 흥선대원군 섭정기 1866년',
        '망이·망소이의 난': '고려 무신집권기', '헤이그 특사': '이준', '삼대목': '각간 위홍·대구화상',
        '공산 전투 전사': '신숭겸', '고종 즉위': '조선 흥선대원군 섭정기',
        '신미양요': '조선 흥선대원군 섭정기', '경성 제국 대학': '일제강점기 문화통치기',
        '원각사 은세계 공연': '대한제국', '국문 연구소': '대한제국 순종',
        '신문지법': '대한제국 순종 1907년', '희생자 명예 회복 특별법': '4.3 사건'}

def sd(x): return re.sub(r'\s*\d{3,4}년.*$', '', x).strip()
def pt(x): return tuple(sorted(y.strip() for y in x.split('·')))

def main():
    db = sqlite3.connect(f'file:{R}/canonical/cards.sqlite3?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    by_kw = collections.defaultdict(list)
    for r in db.execute('select * from cards'): by_kw[r['keyword']].append(dict(r))
    log = collections.defaultdict(list)
    for name in FILES:
        p = R / 'sources/original' / name
        with p.open(encoding='utf-8-sig') as f:
            rd = csv.DictReader(f); rows = list(rd); cols = rd.fieldnames
        for r in rows:
            kw, req, ans = r['고유 키워드'], r['표준 요구조건'], r['정답']
            cands = by_kw.get(kw, [])
            hit = why = None
            for o in [c for c in cands if c['req'] == req]:
                if o['answer'] == ans and (o['act'] or '') != (r['행위'] or ''): hit, why = o, '행위만 달라 겹침'; break
                if o['answer'] != ans and sd(o['answer']) == ans:              hit, why = o, '정답에 날짜'; break
                if o['answer'] != ans and pt(o['answer']) == pt(ans):          hit, why = o, '복합 정답 순서'; break
            if not hit and kw in WANT and ans != WANT[kw]:
                m = [c for c in cands if c['answer'] == WANT[kw]]
                if m: hit, why = m[0], '정답이 다름'
            if not hit: continue
            before = f"{r['행위'] or '-'} {req}/{r['세부']} → {ans}"
            r['행위'] = hit['act'] or ''
            r['표준 요구조건'] = hit['req']; r['세부'] = hit['sub'] or '-'; r['정답'] = hit['answer']
            log[why].append((r['매핑 ID'], kw, before,
                             f"{r['행위'] or '-'} {r['표준 요구조건']}/{r['세부']} → {r['정답']}"))
        with p.open('w', encoding='utf-8-sig', newline='') as f:
            w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    for k, v in log.items():
        print(f'\n=== {k}: {len(v)}건')
        for mid, kw, b, a in v: print(f'   {mid} {kw:<24} {b}\n{"":>13}  ⇒ {a}')

main()
