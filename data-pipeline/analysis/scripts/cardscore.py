import sqlite3,os,collections,csv,re
H=os.path.expanduser
DB=H("~/hk/analysis.db")
db=sqlite3.connect(DB); db.row_factory=sqlite3.Row
NEG=re.compile(r'옳지 않은|적절하지 않은|해당하지 않는|아닌 것')
def value_of(qt,r):
    st,ru,pe,tg=r['t_state'],r['t_ruler'],r['t_period'],r['target']
    if qt in ('국가','선사시대','상대국가'): return st or tg
    if qt=='왕': return ru or tg
    if qt=='정부': return (f"{st} {pe}".strip() if (st and pe) else (pe or tg))
    if qt=='시기':
        core=" ".join(x for x in (st,ru) if x); return core or tg
    return tg
# 카드셋 로드
def load(p):
    d={}
    for r in csv.DictReader(open(p,encoding='utf-8-sig')):
        d[(r['힌트'],r['칸'])]=r['답']
    return d
cards=load(H("~/hk/cards.csv"))
# 입도차이 39장 자동채택본
hold=list(csv.DictReader(open(H("~/hk/cards_hold.csv"),encoding='utf-8-sig')))
def parse(s): return [(re.sub(r'\(\d+\)$','',p.strip()), int(re.search(r'\((\d+)\)$',p.strip()).group(1))) for p in s.split('|')]
gran={}
for x in hold:
    if x['사유']!='답이 갈림': continue
    vs=[v for v,_ in parse(x['후보'])]
    if any(a!=b and (b.startswith(a+' ') or a.startswith(b+' ')) for a in vs for b in vs) and len({v.split()[0] for v in vs})==1:
        gran[(x['힌트'],x['칸'])]=max(vs,key=len)
allhold={}
for x in hold:
    vs=parse(x['후보']); allhold[(x['힌트'],x['칸'])]=max(vs,key=lambda t:t[1])[0]

Q={r['qid']:dict(r) for r in db.execute("select * from questions")}
P=collections.defaultdict(list); O=collections.defaultdict(lambda: collections.defaultdict(list))
for r in db.execute("select qid,origin,opt_idx,clue,qtype,target,t_state,t_period,t_ruler from facts"):
    qt=r['qtype']
    if not qt: continue
    v=value_of(qt,r)
    if r['origin']=='passage': P[r['qid']].append((r['clue'],qt,v))
    elif r['opt_idx']: O[r['qid']][r['opt_idx']].append((r['clue'],qt,v))
items=[]
for qid,q in Q.items():
    a=q['answer']; n=q['n_options'] or 5
    if not a: continue
    items.append(dict(s=q['session'],sc=q['score'],a=a,n=n,qt=q['qtype'],
        neg=bool(NEG.search(q['question'] or '')),p=P[qid],
        o={i:O[qid].get(i,[]) for i in range(1,n+1)}))
NS=len({i['s'] for i in items})
def run(K,label):
    tot=0.0; full=0
    for it in items:
        sc,n,a,neg=it['sc'],it['n'],it['a'],it['neg']
        PT={K[(c,q)] for c,q,_ in it['p'] if (c,q) in K}
        if not PT: tot+=sc/n; continue
        # 지문답이 정답 선택지 답과 일치하는 유형인지: 학습자는 문제 유형(부정형)만 안다
        cand=[]
        for i in range(1,n+1):
            kv={K[(c,q)] for c,q,_ in it['o'][i] if (c,q) in K}
            if not kv: cand.append(i)
            elif (not (kv&PT)) if neg else bool(kv&PT): cand.append(i)
        if a in cand:
            tot+=sc/len(cand)
            if len(cand)==1: full+=1
        # 정답이 후보에서 빠지면 0점
    return tot/NS, full
for K,lab in ((cards,f"검토됨 카드만 ({len(cards)}장)"),
              ({**cards,**gran},f"+ 입도차이 자동채택 ({len(cards)+len(gran)}장)"),
              ({**cards,**allhold},f"+ 보류 전량 다수결 ({len(cards)+len(allhold)}장)")):
    a,f=run(K,lab)
    print(f"{lab:36s} 평균 {a:5.1f}점 / 확실히 푸는 문항 {f/NS:4.1f}개")
print(f"\n(참고) 아무것도 모르고 찍으면 20.0점")
