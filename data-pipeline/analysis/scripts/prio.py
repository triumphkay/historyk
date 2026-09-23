import sqlite3,os,collections,re
H=os.path.expanduser
db=sqlite3.connect(H("~/hk/analysis.db")); db.row_factory=sqlite3.Row
def norm(r):
    if r['t_state'] or r['t_ruler']: return " ".join(x for x in (r['t_state'],r['t_ruler']) if x)
    return r['target']
NEG=re.compile(r'옳지 않은|적절하지 않은|해당하지 않는|아닌 것')
Q={r['qid']:dict(r) for r in db.execute("select * from questions")}
P=collections.defaultdict(dict); O=collections.defaultdict(lambda: collections.defaultdict(dict))
app=collections.defaultdict(lambda: {'p':0,'c':0,'w':0})   # 힌트별 등장 가중 집계
for r in db.execute("select qid,origin,opt_idx,clue,is_answer,target,t_state,t_ruler from facts"):
    t=norm(r); sc=Q[r['qid']]['score'] or 0
    if r['origin']=='passage': P[r['qid']][r['clue']]=t; app[r['clue']]['p']+=sc
    else:
        O[r['qid']][r['opt_idx']][r['clue']]=t
        app[r['clue']]['c' if r['is_answer'] else 'w']+=sc
items=[]; neg=0
for qid,q in Q.items():
    a=q['answer']; n=q['n_options'] or 5
    if not a: continue
    isneg=bool(NEG.search(q['question'] or '')); neg+=isneg
    pt={t for t in P[qid].values()}; at={t for t in O[qid].get(a,{}).values()}
    ismatch = (not bool(pt&at)) if isneg else bool(pt&at)
    items.append(dict(s=q['session'],sc=q['score'],a=a,n=n,p=P[qid],neg=isneg,
        o={i:O[qid].get(i,{}) for i in range(1,n+1)},ismatch=ismatch))
NS=len({i['s'] for i in items})
print(f"문항 {len(items)} / 부정형 {neg} / 매칭으로 풀리는 문항 {sum(1 for i in items if i['ismatch'])}")
def ev(it,K):
    sc,n,a,neg=it['sc'],it['n'],it['a'],it['neg']
    if it['ismatch']:
        kp=[t for c,t in it['p'].items() if c in K]
        if not kp: return sc/n
        T=set(kp); cand=[]
        for i in range(1,n+1):
            kt=[t for c,t in it['o'][i].items() if c in K]
            if not kt: cand.append(i)
            elif (not (set(kt)&T)) if neg else bool(set(kt)&T): cand.append(i)
        return 0.0 if a not in cand else sc/len(cand)
    okp=(not it['p']) or any(c in K for c in it['p'])
    oka=(not it['o'][a]) or any(c in K for c in it['o'][a])
    return sc if (okp and oka) else sc/n
T=lambda K: sum(ev(it,K) for it in items)/NS
allc=set(app)
print(f"찍기 {T(set()):.1f}점 / 전부({len(allc)}개) {T(allc):.1f}점\n")
def curve(order,label):
    K=set(); out={}; marks={}
    for i,c in enumerate(order,1):
        K.add(c)
        if i%25==0 or i==len(order):
            a=T(K); out[i]=a
            for t in (50,60,70,80,90,95):
                if t not in marks and a>=t: marks[t]=i
    print(f"--- {label}")
    print("   도달:",{f"{k}점":f"{v}개" for k,v in sorted(marks.items())})
    return out,marks
for wp,wc,ww,lab in ((1,1,0,"지문1 정답1 오답0"),(2,3,1,"지문2 정답3 오답1"),
                     (1,2,0.3,"지문1 정답2 오답0.3"),(3,3,1,"지문3 정답3 오답1")):
    sc={c:wp*v['p']+wc*v['c']+ww*v['w'] for c,v in app.items()}
    order=sorted(sc,key=lambda c:-sc[c])
    curve(order,lab)
