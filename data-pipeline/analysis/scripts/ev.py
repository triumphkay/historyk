import sqlite3,os,collections
H=os.path.expanduser
db=sqlite3.connect(H("~/hk/analysis.db")); db.row_factory=sqlite3.Row
def norm(r):
    if r['t_state'] or r['t_ruler']: return " ".join(x for x in (r['t_state'],r['t_ruler']) if x)
    return r['target']
Q={r['qid']:dict(r) for r in db.execute("select * from questions")}
P=collections.defaultdict(dict)          # qid -> clue -> target
O=collections.defaultdict(lambda: collections.defaultdict(dict))  # qid -> opt -> clue -> target
for r in db.execute("select qid,origin,opt_idx,clue,target,t_state,t_ruler from facts"):
    t=norm(r)
    if r['origin']=='passage': P[r['qid']][r['clue']]=t
    elif r['opt_idx']: O[r['qid']][r['opt_idx']][r['clue']]=t
items=[]
match=0
for qid,q in Q.items():
    a=q['answer']; n=q['n_options'] or 5
    if not a: continue
    pt={t for t in P[qid].values()}
    at={t for t in O[qid].get(a,{}).values()}
    ismatch = bool(pt & at)
    if ismatch: match+=1
    items.append(dict(qid=qid,s=q['session'],sc=q['score'],a=a,n=n,
                      p=P[qid],o={i:O[qid].get(i,{}) for i in range(1,n+1)},
                      ismatch=ismatch,qtype=q['qtype']))
NS=len({i['s'] for i in items})
print(f"문항 {len(items)} / '지문 답 = 정답 선택지 답' 유형 {match} ({match/len(items)*100:.0f}%)")
print(f"그 외(이후·순서·부정형 등) {len(items)-match}\n")

def ev(it,K):
    sc=it['sc']; n=it['n']; a=it['a']
    if it['ismatch']:
        known_p=[t for c,t in it['p'].items() if c in K]
        if not known_p: return sc/n
        T=set(known_p)
        cand=[]
        for i in range(1,n+1):
            kt=[t for c,t in it['o'][i].items() if c in K]
            if not kt: cand.append(i)               # 모르는 선택지 = 후보로 남음
            elif set(kt)&T: cand.append(i)          # 알고 일치 = 후보
        if a not in cand: return 0.0                # 정답을 잘못 소거
        return sc/len(cand)
    else:
        okp = (not it['p']) or any(c in K for c in it['p'])
        oka = (not it['o'][a]) or any(c in K for c in it['o'][a])
        return sc if (okp and oka) else sc/n
def total(K): return sum(ev(it,K) for it in items)/NS
print(f"아무것도 모를 때(찍기): {total(set()):.1f}점")
allc={c for it in items for c in list(it['p'])+[x for i in it['o'].values() for x in i]}
print(f"전부 알 때: {total(allc):.1f}점 / 고유 힌트 {len(allc)}\n")
idx=collections.defaultdict(set)
for k,it in enumerate(items):
    for c in it['p']: idx[c].add(k)
    for i in it['o'].values():
        for c in i: idx[c].add(k)
K=set(); cur={k:ev(it,K) for k,it in enumerate(items)}
base=sum(cur.values())/NS; curve=[]; marks={}
cands=set(idx)
import sys
STEP=set(list(range(0,1400,25)))
while cands and len(K)<1000:
    best=None; bg=1e-12
    for c in cands:
        g=0.0
        Kc=K|{c}
        for k in idx[c]:
            g+=ev(items[k],Kc)-cur[k]
        if g>bg: bg=g; best=c
    if best is None: break
    K.add(best); cands.discard(best)
    for k in idx[best]: cur[k]=ev(items[k],K)
    a=sum(cur.values())/NS
    curve.append((len(K),a))
    for t in (30,40,50,60,70,80,90,95):
        if t not in marks and a>=t: marks[t]=len(K)
print("도달:",{f"{k}점":f"{v}개" for k,v in sorted(marks.items())})
print("\n곡선 (학습 힌트 수 → 기대 점수):")
for n,a in curve:
    if n%50==0: print(f"   {n:5d}개 → {a:5.1f}점")
