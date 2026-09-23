import sqlite3, json, collections
import os
DB=os.path.expanduser("~/mnt/historyk/data-pipeline/database/korean-history.db")
c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from sessions")]
J=lambda s: json.loads(s or '[]')

# 회차별 배점 합
by_sess=collections.defaultdict(int)
nq=collections.Counter()
for r in rows:
    by_sess[r['session']]+=(r['score'] or 0); nq[r['session']]+=1
print("회차 수:",len(by_sess))
tot=sorted(by_sess.items())
print("회차별 (문항수, 총점) 샘플:", [(s,nq[s],by_sess[s]) for s,_ in tot[:5]])
print("총점 분포:",collections.Counter(by_sess.values()))
print("배점 분포:",collections.Counter(r['score'] for r in rows))
print()

# 문항별 clue 집합
items=[]
skip=0
for r in rows:
    pa,pr=J(r['passage_analyze']),J(r['passage_result'])
    oa,orr=J(r['option_analyze']),J(r['option_result'])
    ans=r['answer']
    if not ans or len(oa)!=len(orr) or ans>len(oa): skip+=1; continue
    p_clues={x.strip() for x in pa if x and x.strip()}
    correct=oa[ans-1].strip() if oa[ans-1] else None
    wrong={oa[i].strip() for i in range(len(oa)) if i!=ans-1 and oa[i] and oa[i].strip()}
    items.append(dict(sess=r['session'],score=r['score'] or 0,type=r['type'],
                      p=p_clues,c=correct,w=wrong))
print("분석 가능 문항:",len(items),"/ 제외:",skip)
print("지문 clue 없는 문항:",sum(1 for it in items if not it['p']))
print("정답 clue 없는 문항:",sum(1 for it in items if not it['c']))
print()

# clue 전체 빈도(가중치=배점)
val=collections.Counter()
for it in items:
    for x in it['p']|({it['c']} if it['c'] else set()): val[x]+=it['score']
print("고유 clue 수:",len(val))
