# -*- coding: utf-8 -*-
"""연도를 묻는 카드의 오답 만들기 (2026-10-20, K 지시).

   정답이 '시대(또는 왕·정부) + 날짜' 한 덩어리이므로 오답도 같은 모양이어야 한다.
   꾸며내지 않고, 이미 카드에 들어 있는 '정답 + 연월일' 짝에서만 뽑는다.
   그래서 '조선 영조 1905년' 같은 있을 수 없는 짝이 나오지 않는다.
     · 정밀도(연 / 연월 / 연월일)를 정답과 맞춘다
     · 축(왕 / 정부 / 시대)을 먼저 맞추고, 재료가 모자라면 같은 정밀도의 다른 축까지 넓힌다
     · 시기가 가까운 것들 안에서만 고른다. 동떨어진 연대는 보자마자 걸러져 변별이 안 된다
"""
import re, random, sys
from pathlib import Path
R = Path(__file__).resolve().parent
sys.path[:0] = [str(R/'canonical')]
import store

N = 8
SRC = '연도 자동'
WHEN = ('왕·연도', '정부·날짜', '시대·연도')
ERA = ('일제강점기', '미군정기', '신라 하대', '신라 중대', '조선 후기', '조선 전기', '원간섭기', '섭정기')

def prec(d): return {4: '연', 7: '연월', 10: '연월일'}.get(len((d or '').strip()))
def kdate(d):
    y, mo, da = re.fullmatch(r'0*(\d+)(?:-(\d{2})(?:-(\d{2}))?)?', d.strip()).groups()
    s = f'{y}년'
    if mo: s += f' {int(mo)}월'
    if da: s += f' {int(da)}일'
    return s
def base(ans): return re.sub(r'\s*\d.*$', '', ans).strip()
def axis(a):
    if '정부' in a or '군정' in a: return '정부'
    return '시대' if any(k in a for k in ERA) else '왕'

def main():
    random.seed(20261020)
    with store.locked(R), store.connect(R) as db:
        pool = {}
        for r in db.execute("select answer,date,req from cards "
                            "where ifnull(date,'')<>'' and req in ('해당 시대','실시한 국왕')"):
            p = prec(r['date'])
            if not p: continue
            a = base(r['answer'])
            pool.setdefault((p, axis(a)), []).append((f'{a} {kdate(r["date"])}', int(r['date'][:4])))
        targets = [dict(r) for r in db.execute(
            f"select * from cards where sub in {WHEN} and ifnull(date,'')<>''")]
        made = []
        for c in targets:
            p, a, y = prec(c['date']), axis(base(c['answer'])), int(c['date'][:4])
            cand = [x for x in pool.get((p, a), []) if x[0] != c['answer']]
            if len(cand) < N:                       # 재료가 모자라면 같은 정밀도의 다른 축까지
                for (pp, aa), v in pool.items():
                    if pp == p and aa != a: cand += [x for x in v if x[0] != c['answer']]
            seen, uniq = set(), []
            for o, yy in sorted(cand, key=lambda x: abs(x[1] - y)):
                if o in seen: continue
                seen.add(o); uniq.append(o)
            near = uniq[:22]                     # 시기가 동떨어진 보기는 공짜로 걸러지므로 쓰지 않는다
            pick = random.sample(near, min(N, len(near)))
            pick += [o for o in uniq if o not in pick][:N - len(pick)]
            random.shuffle(pick)
            db.execute('delete from distractors where card_id=?', (c['card_id'],))
            for i, o in enumerate(pick, 1):
                db.execute('insert into distractors values (?,?,?,?,?)',
                           (c['card_id'], c['answer'], i, o, SRC))
            db.execute("update cards set pool_status='자동' where card_id=?", (c['card_id'],))
            made.append((c['question'], c['answer'], pick))
        rev = db.execute("select value from master_meta where key='revision'").fetchone()[0]
        db.execute("update master_meta set value=? where key='revision'", (str(int(rev)+1),))
        db.commit()
    store.export_unlocked(R); store.check(R)
    print(f'오답을 만든 카드 {len(made)}장')
    for q, a, p in made:
        print(f'\n  {q}\n    정답 {a}\n    오답 {" / ".join(p)}')
    print('\nrevision', store.revision(R))

main()
