# -*- coding: utf-8 -*-
"""학습 순서를 정한다 — '지금 외우면 새로 풀리는 문항 점수' 가 큰 카드부터.

   자주 나온 순(importance)으로 외우면 이미 풀 수 있게 된 문항을 또 덮는다.
   한 장 고를 때마다 남은 카드의 값어치를 다시 계산해 가장 많이 버는 카드를 고른다(그리디 집합 덮기).

   문항이 '풀린다' 고 보는 기준 (기본: 현실 모형)
     지문 카드가 있으면 그중 한 장 이상 알아야 한다 (주제 식별)
     정답 선택지 카드가 있으면 전부 알아야 한다   (정답 지목)
     --easy 를 주면 그 문항 카드 아무거나 한 장으로 친다 (낙관 모형)

   버는 점수 = 문항 배점 x 최근성(77회 1.0, 20회 전이면 0.5) — 최근 회차를 우대한다.
   같은 값이면 importance 가 큰 카드부터.

   결과: DB cards.study_order (1 부터, 학습 대상만. 나머지는 NULL)
   python3 order.py            순서 매기고 DB 에 쓴다
   python3 order.py --dry      쓰지 않고 곡선만 본다"""
import sqlite3, os, sys, collections
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
DB = f"{B}/output/historyk.db"
EASY = "--easy" in sys.argv
HALF, LATEST = 20, 77
rec = lambda s: 0.5 ** ((LATEST - s) / HALF)
# 마운트된 폴더에서는 sqlite 가 쓰기를 못 한다 — 로컬로 복사해 고치고 되돌린다 (build_db.py 와 같은 이유)
WORK = os.path.expanduser("~/hk/historyk.db.order")
import shutil
shutil.copyfile(DB, WORK)
db = sqlite3.connect(WORK)
live = {cid: imp for cid, imp in db.execute(
    "select card_id, importance from cards where tier='필수' and excluded is null")}
SC = {(s, q): sc for s, q, sc in db.execute("select session,qnum,score from exam_questions")}
VAL = {k: SC[k] * rec(k[0]) for k in SC}                  # 문항이 주는 점수
pas = collections.defaultdict(set); need = collections.defaultdict(set); anyc = collections.defaultdict(set)
for cid, s, q, slot, side in db.execute("select card_id,session,qnum,slot,side from card_sources"):
    if cid not in live: continue
    k = (s, q); anyc[k].add(cid)
    if slot == 0: pas[k].add(cid)
    elif side == "정답": need[k].add(cid)
def prog(k, known):
    """그 문항을 얼마나 풀 수 있게 됐나 (0~1). 두 조건을 한꺼번에 채워야 하면
       한 장씩 고르는 그리디가 멈춰 버리므로, 반쯤 채운 것도 점수로 쳐 준다."""
    if EASY: return 1.0 if (anyc[k] & known) else 0.0
    part = []
    if pas[k]: part.append(1.0 if (pas[k] & known) else 0.0)
    if need[k]: part.append(len(need[k] & known) / len(need[k]))
    if not part: return 1.0 if (anyc[k] & known) else 0.0
    return sum(part) / len(part)
solved = lambda k, known: prog(k, known) >= 1.0
# 카드 -> 그 카드가 관여하는 문항
at = collections.defaultdict(set)
for k, cs in anyc.items():
    for c in cs: at[c].add(k)
known = set(); left = set(k for k in SC if anyc[k]); order = []; curve = []
base = {k: 0.0 for k in SC}
pts = 0.0; TOT = sum(VAL[k] for k in SC)
rest = set(live)
while rest:
    best, gain = None, 0.0
    for c in rest:
        g = 0.0
        for k in at[c]:
            if k in left: g += VAL[k] * (prog(k, known | {c}) - base[k])
        if g > gain + 1e-9 or (abs(g - gain) <= 1e-9 and g > 0 and (best is None or live[c] > live[best])):
            best, gain = c, g
    if best is None: break                                # 더 얻을 게 없다 — 남은 건 중요도 순
    known.add(best); order.append(best); rest.discard(best)
    for k in at[best]:
        if k in left: base[k] = prog(k, known)
    done = {k for k in left if base[k] >= 1.0}
    left -= done; pts += sum(VAL[k] for k in done)
    curve.append((len(order), pts / TOT))
order += sorted(rest, key=lambda c: -live[c])
mark = {}
for n, p in curve:
    for m in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
        if m not in mark and p >= m: mark[m] = n
print(f"기준: {'낙관(카드 1장)' if EASY else '현실(지문 1장 + 정답 선택지 전부)'}")
print(f"학습 대상 {len(live)}장 / 기출 {len(SC)}문항 / 가중 총점 {TOT:.0f}")
for m in (0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
    print(f"   {int(m*100)}% 도달 : {mark.get(m,'-')}장")
print(f"   끝까지 덮은 점수 : {pts/TOT*100:.1f}% ({len(order)}장 중 {len(curve)}장이 점수를 늘린다)")
if "--dry" not in sys.argv:
    try: db.execute("alter table cards add column study_order INTEGER")
    except sqlite3.OperationalError: pass
    db.execute("update cards set study_order=NULL")
    db.executemany("update cards set study_order=? where card_id=?", [(i, c) for i, c in enumerate(order, 1)])
    db.execute("create index if not exists idx_cards_order on cards(study_order)")
    db.commit()
    db.close()
    shutil.move(WORK, DB)
    print("-> cards.study_order 에 기록")
else:
    db.close(); os.remove(WORK)
