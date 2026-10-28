# -*- coding: utf-8 -*-
"""77·78·79 신규 키워드 중 기존 키워드로 흡수할 수 있는 것을 뽑는다 (2026-10-22).

   73~76회는 신규 키워드가 8~20% 만 기존과 겹치는데 77·78·79 는 33~41% 다.
   같은 내용을 다르게 적어 새 키워드가 된 것이 두 배 넘게 나온다 (K 결정: 세 회차 한 번에).

   판정은 K 가 한다. 이 스크립트는 후보를 짝지어 보여주기만 한다.
     흡수  = 신규 키워드를 버리고 기존 키워드를 쓴다
     유지  = 신규 키워드가 맞다 (다른 사실을 가리킨다)
     기존수정 = 기존 키워드가 단어 조각이라 그쪽을 고쳐야 한다
"""
import sqlite3, csv, re, difflib, collections
from pathlib import Path
R = Path(__file__).resolve().parents[2]

def n(x): return re.sub(r'[\s·,.()\[\]]', '', x or '')

def main():
    db = sqlite3.connect(R/'canonical/cards.sqlite3'); db.row_factory = sqlite3.Row
    # 기존 = 57~76회에 등장한 키워드 (77 은 검토 대상이라 기준에서 뺀다)
    base = collections.defaultdict(list)
    for r in db.execute('''select distinct c.keyword, c.act, c.req, c.answer
                           from cards c join card_sources v using(card_id) where v.session<77'''):
        base[r['keyword']].append(r)
    bn = {n(k): k for k in base}

    # 검토 대상 줄 모으기
    tgt = []
    for r in db.execute('''select distinct c.keyword, c.act, c.req, c.answer, v.session, v.qnum, v.slot
                           from cards c join card_sources v using(card_id) where v.session=77'''):
        tgt.append(('77', r['qnum'], r['slot'], r['keyword'], r['act'] or '', r['req'], r['answer']))
    for S in ('78', '79'):
        for f in (f'{S}.csv', f'{S}_오답.csv'):
            p = R/'sources/original'/f
            if not p.exists(): continue
            for r in csv.DictReader(p.open(encoding='utf-8-sig')):
                m = r['매핑 ID']
                tgt.append((S, int(m[2:4]), int(m[4]), r['고유 키워드'],
                            r['행위'] or '', r['표준 요구조건'], r['정답']))

    def kind(new, old, req, ans, b):
        nn, no = n(new), n(old)
        same = (b['req'] == req) + (b['answer'] == ans)
        # 기존 키워드가 '제사'·'동맹'·'도사' 처럼 단어 조각이면 흡수 후보가 아니다.
        # 짧은 데다 요구조건·정답이 둘 다 달라 우연히 글자만 겹친 것이다.
        # 기존 키워드가 낱말 경계에 걸치지 않고 글자만 겹친 것은 흡수 후보가 아니다.
        # (병마절도사 안의 '도사', 조선 농민 총동맹 안의 '동맹', 삭제 사건 안의 '제사')
        toks = [t for t in re.split(r'[\s·,.()]+', new) if t]
        if no and no in nn and same == 0 and not any(
                t.startswith(old) or old.startswith(t) for t in toks):
            return '조각 오매칭'
        if no and no in nn: return '덧붙임'      # 기존 + 설명
        if nn and nn in no: return '기존이 더 김'
        return '비슷한 말'

    rows, seen = [], set()
    for S, q, slot, k, act, req, ans in sorted(tgt):
        if k in base or (S, k) in seen: continue
        seen.add((S, k))
        nk = n(k)
        cands = [v for key, v in bn.items() if nk and (nk in key or key in nk)]
        if not cands:
            m = difflib.get_close_matches(nk, bn.keys(), 2, 0.8)
            cands = [bn[x] for x in m]
        if not cands: continue
        # 같은 요구조건·정답을 가진 후보를 앞으로
        best = None
        for c in cands:
            for b in base[c]:
                score = (b['req'] == req) + (b['answer'] == ans)
                if best is None or score > best[0]: best = (score, c, b)
        _, cand, b = best
        rows.append({'회차': S, '문항': q, '자리': slot, '유형': kind(k, cand, req, ans, b),
                     '신규 키워드': k, '행위': act, '요구조건': req, '정답': ans,
                     '기존 키워드 후보': cand, '후보 요구조건': b['req'], '후보 정답': b['answer'],
                     '요구조건 같음': 'O' if b['req'] == req else '',
                     '정답 같음': 'O' if b['answer'] == ans else '',
                     '판정': ''})

    out = R/'analysis/keyword_absorb_77_79.csv'
    with out.open('w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f'{out.relative_to(R)}  {len(rows)}건')
    c = collections.Counter((r['회차'], r['유형']) for r in rows)
    for k in sorted(c): print('  ', k, c[k])
    frag = [r for r in rows if r['유형'] == '조각 오매칭']
    if frag:
        print(f'\n조각 오매칭 {len(frag)}건 — 흡수 후보가 아니라 기존 키워드 쪽 문제다')
        for r in frag: print(f"   {r['회차']}-{r['문항']} {r['신규 키워드']}  ←잘못 걸림→  {r['기존 키워드 후보']}")
    print('\n요구조건·정답 모두 같은 것 (거의 확실히 흡수):',
          sum(1 for r in rows if r['요구조건 같음'] and r['정답 같음']))
    print('정답만 같은 것:', sum(1 for r in rows if r['정답 같음'] and not r['요구조건 같음']))
    print('둘 다 다른 것 (사실이 다를 수 있음):',
          sum(1 for r in rows if not r['요구조건 같음'] and not r['정답 같음']))

main()
