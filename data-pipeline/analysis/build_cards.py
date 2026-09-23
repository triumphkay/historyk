#!/usr/bin/env python3
"""analysis.db 의 facts 에서 학습 카드를 만든다.

카드 = 힌트 + 칸이름(=기출이 물어본 분류) -> 그 칸의 값
카드 ID = (힌트, 칸이름).  값이 둘 이상이면 카드가 아니라 '보류'.
"""
import sqlite3, os, collections, json, csv, re

H = os.path.expanduser
DB  = os.environ.get("ANALYSIS_DB") or H("~/hk/analysis.db")
OUT = os.environ.get("CARD_DIR")   or os.path.dirname(os.path.abspath(__file__))

# 칸별로 답의 어느 조각을 쓸지
def value_of(qtype, r):
    st, ru, pe, tg = r['t_state'], r['t_ruler'], r['t_period'], r['target']
    if qtype in ('국가', '선사시대', '상대ية국가'): pass
    if qtype in ('국가', '선사시대', '상대국가'):
        return st or tg
    if qtype == '왕':
        return ru or tg
    if qtype == '정부':
        return (f"{st} {pe}".strip() if (st and pe) else (pe or tg))
    if qtype == '시기':
        core = " ".join(x for x in (st, ru) if x)
        return core or tg
    return tg

def main():
    db = sqlite3.connect(DB); db.row_factory = sqlite3.Row
    rows = list(db.execute("""select clue,qtype,qid,session,number,score,surface,
                                     target,t_state,t_period,t_ruler,t_year
                              from facts where qtype is not null"""))
    cell = collections.defaultdict(lambda: {'vals': collections.Counter(),
                                            'src': set(), 'score': 0, 'surf': collections.Counter()})
    for r in rows:
        v = value_of(r['qtype'], r)
        if not v: continue
        c = cell[(r['clue'], r['qtype'])]
        c['vals'][v] += 1
        c['src'].add(f"{r['session']}회 {r['number']}번")
        c['score'] += r['score'] or 0
        if r['surface']: c['surf'][r['surface']] += 1

    cards, hold = [], []
    for (clue, qt), c in cell.items():
        vals = c['vals']
        top = vals.most_common(1)[0][0]
        rec = dict(card_id=f"{clue}#{qt}", 힌트=clue, 칸=qt, 답=top,
                   값개수=len(vals), 출현=len(c['src']), 배점합=c['score'],
                   출처=", ".join(sorted(c['src'])[:6]),
                   후보=" | ".join(f"{k}({n})" for k, n in vals.most_common()))
        if len(vals) > 1:
            rec['사유'] = '답이 갈림'; hold.append(rec); continue
        # 답 노출 검사
        a, k = top.replace(" ", ""), clue.replace(" ", "")
        if a and (a in k or (len(a) >= 2 and k in a)):
            rec['사유'] = '답이 힌트에 노출'; hold.append(rec); continue
        cards.append(rec)

    cards.sort(key=lambda r: (-r['출현'], -r['배점합'], r['힌트']))
    hold.sort(key=lambda r: -r['출현'])

    def dump(name, data, fields):
        p = os.path.join(OUT, name)
        with open(p, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader()
            for d in data: w.writerow(d)
        return p

    f1 = ['card_id','힌트','칸','답','출현','배점합','출처']
    f2 = ['card_id','힌트','칸','사유','후보','출현','배점합','출처']
    p1 = dump("cards.csv", cards, f1)
    p2 = dump("cards_hold.csv", hold, f2)

    un = list(db.execute("select session,number,qtype,origin,idx,raw,reason from unanalyzed"))
    p3 = os.path.join(OUT, "cards_todo.csv")
    with open(p3, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(['회차','번호','분류','위치','순번','원문','사유'])
        for r in un: w.writerow(list(r))

    print(f"카드(검토됨)  {len(cards):5d}장")
    print(f"보류         {len(hold):5d}장")
    for k, n in collections.Counter(h['사유'] for h in hold).most_common():
        print(f"    {k}: {n}")
    print(f"미분석 원본    {len(un):5d}건")
    print()
    print("칸별 카드 수:")
    for q, n in collections.Counter(c['칸'] for c in cards).most_common():
        print(f"    {q:8s} {n:5d}")
    print()
    print("출현 상위 12:")
    for c in cards[:12]:
        print(f"    {c['출현']:2d}회  {c['힌트']:16s} / {c['칸']:6s} → {c['답']}")
    return p1, p2, p3

if __name__ == "__main__":
    for p in main(): print("->", p)
