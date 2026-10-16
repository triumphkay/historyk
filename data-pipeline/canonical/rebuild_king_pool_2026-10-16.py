# -*- coding: utf-8 -*-
"""왕이 정답인 필수 카드의 오답을 왕대 순서표로 다시 채운다 (K 결정 2026-10-16).

   한 장마다 1 → 2 → 3 순서로 내려가며 8개를 채운다.
     1) 같은 왕조에서 재위 순서로 가까운 왕부터
     2) 모자라면 인접 왕조에서 재위 연도가 가까운 순
     3) 그래도 모자라면 같은 시대권에서 재위 연도가 가까운 순
   기출·인접·보충·손·지정 딱지가 붙은 기존 오답은 전부 그대로 둔다 — 실제 출제 조합을 버리지 않는다.
   새로 채운 자리는 '인접' 딱지를 단다. 뜻을 보고 고른 것이지 기계가 아무거나 집은 게 아니다."""
import sqlite3,json,re,sys,os,time
from collections import Counter
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
T=json.load(open(P+"/analysis/king_order.json",encoding="utf-8"))
def year(r):
    h=(r or "").split("~")[0].strip()
    if h.startswith("BC"): return -int(h[2:] or 0)
    try: return int(h)
    except ValueError: return 0
ORDER={};YEAR={};BY={}
for d in T["dynasties"]:
    live=[k for k in d["kings"] if not k.get("dropped")]
    BY[d["name"]]=[k["full"] for k in live]
    for i,k in enumerate(live): ORDER[k["full"]]=(d["name"],i); YEAR[k["full"]]=year(k["reign"])
NEIGH={"발해":["통일신라","신라","고구려"],"대한제국":["조선"],"조선":["대한제국","고려"],
 "후백제":["후고구려","신라","고려"],"후고구려":["후백제","신라","고려"],
 "고려":["조선","후백제","후고구려","신라"],"신라":["백제","고구려","후백제","후고구려","발해"],
 "백제":["신라","고구려"],"고구려":["백제","신라","발해"]}
AGE={"고대":["고구려","백제","신라","발해"],"후삼국·고려":["후백제","후고구려","고려"],"조선·근대":["조선","대한제국"]}
AGEOF={d:a for a,ds in AGE.items() for d in ds}
CAP=8; KEEP={"기출","인접","보충","손","지정"}
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
def toks(s): return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
    x,y=toks(a),toks(b)
    if not x or not y or len(x)==len(y): return False
    s,l=(x,y) if len(x)<len(y) else (y,x)
    return l[:len(s)]==s
def build(answers,keep):
    out=[];src=[];own={norm(a) for a in answers}
    for o,s in keep:                       # 2026-10-16: 복수 정답 카드는 정답마다 행이 있어 중복된다
        if norm(o) in own: continue        # 먼저 걸러야 보기가 두 번 나오지 않는다
        out.append(o); src.append(s); own.add(norm(o))
    def add(x):
        if len(out)>=CAP or norm(x) in own: return
        if any(chain(x,a) for a in answers): return
        out.append(x); src.append("인접"); own.add(norm(x))
    for step in (1,2,3):
        for a in answers:
            if len(out)>=CAP: break
            if a not in ORDER: continue
            dyn,i=ORDER[a]; y=YEAR[a]
            if step==1: cand=sorted((z for z in BY[dyn] if z!=a),key=lambda z:abs(ORDER[z][1]-i))
            elif step==2: cand=sorted([z for nd in NEIGH.get(dyn,[]) for z in BY.get(nd,[])],key=lambda z:abs(YEAR[z]-y))
            else: cand=sorted([z for nd in AGE.get(AGEOF.get(dyn,""),[]) for z in BY.get(nd,[]) if z!=a],key=lambda z:abs(YEAR[z]-y))
            for x in cand: add(x)
    return out,src
DRY = "--apply" not in sys.argv
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
plan=[];stat=Counter()
for c in db.execute("select * from cards where excluded is null and tier='필수'").fetchall():
    answers=[x.strip() for x in c["answer"].split("·") if x.strip()]
    if not any(a in ORDER for a in answers): continue
    old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
    keep=[]
    for d in old:
        if d["source"] in KEEP: keep.append((d["option"],d["source"]))
    out,src=build(answers,keep)
    stat["카드"]+=1; stat.update({"보존" if s!="인접" or (o,s) in keep else "새로": 1 for o,s in zip(out,src)})
    for s in src: stat["자리_"+("기존" if s!="인접" else "새")] += 0
    plan.append((dict(c),answers,out,src,len(old)))
kept=sum(1 for _,_,o,s,_ in plan for x,y in zip(o,s) if True)
print("대상 카드:",stat["카드"],"| 평균 오답", round(sum(len(o) for _,_,o,_,_ in plan)/max(1,len(plan)),2))
short=[p for p in plan if len(p[2])<4]
print("오답 4개 미만:",len(short))
dup=[p for p in plan if len(set(p[2]))!=len(p[2])]
print("보기 중복이 남은 카드:",len(dup))
for c,a,o,s,n in plan[:4]:
    print(f"  {c['keyword'][:24]:26}-> {c['answer'][:22]:24} {n}개 -> {len(o)}개")
    print("     ",[f"{x}({y[0]})" for x,y in zip(o,s)])
if not DRY:
    db.close()
    with master.locked(W), master.connect(W) as dbw:
        dbw.execute('begin immediate')
        for c,answers,out,src,_ in plan:
            dbw.execute('delete from distractors where card_id=?',(c['card_id'],))
            for a in answers:
                for rank,(o,s) in enumerate(zip(out,src),1):
                    dbw.execute('insert into distractors values(?,?,?,?,?)',(c['card_id'],a,rank,o,s))
            dbw.execute("update cards set pool_status='확인' where card_id=?",(c['card_id'],))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        dbw.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                    ('*',at,master.dumps(dict(operation='rebuild_king_pool',at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
