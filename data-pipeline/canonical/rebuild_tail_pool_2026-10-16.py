# -*- coding: utf-8 -*-
"""꼬리 축의 오답을 손으로 묶은 집단 안에서 뽑는다 (K 결정 2026-10-16).
   부대·단체·기구·제도는 표로 뽑을 순서가 없어 analysis/tail_groups.json 에 묶음을 적었다.
   사건 축은 연표에서 연도를 끌어와 가까운 순으로 뽑는다 (카드 그래프 기반, 값의 64~74%를 안다).
   '기출' 은 묶음이 달라도 남긴다."""
import sqlite3,json,re,sys,os,time
from collections import Counter,defaultdict
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
from answer_parts import parts
TG=json.load(open(P+"/analysis/tail_groups.json",encoding="utf-8"))
T=json.load(open(P+"/analysis/timeline.json",encoding="utf-8"))
K=json.load(open(P+"/analysis/king_order.json",encoding="utf-8"))
YEAR={e["label"]:e["year"] for e in T["eras"]}|{s["label"]:s["year"] for s in T["states"]}
def yv(r):
    h=(r or "").split("~")[0].strip()
    if h.startswith("BC"): return -int(h[2:] or 0)
    try: return int(h)
    except ValueError: return None
for d in K["dynasties"]:
    for k in d["kings"]: YEAR.setdefault(k["full"],yv(k["reign"]))
CAP=8; KEEP={"기출","인접","보충","손","지정"}
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
def toks(s): return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
    x,y=toks(a),toks(b)
    if not x or not y or len(x)==len(y): return False
    s,l=(x,y) if len(x)<len(y) else (y,x)
    return l[:len(s)]==s or set(s)<=set(l)
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
# 값 -> 연도 (카드 그래프)
dt=defaultdict(list)
for c in db.execute("select keyword,answer,date from cards where excluded is null"):
    yr=None
    if c["date"]:
        m=re.match(r"(-?\d{3,4})",c["date"])
        if m: yr=int(m.group(1))
    if yr is not None:
        dt[c["keyword"]].append(yr)
        for a in parts(c["answer"],P): dt[a].append(yr)
    for a in parts(c["answer"],P):
        if YEAR.get(a) is not None: dt[c["keyword"]].append(YEAR[a])
VY={k:sorted(v)[len(v)//2] for k,v in dt.items() if v}
GROUP={}; POOL=defaultdict(list)
for key,gs in TG.items():
    if key in ("generated","note"): continue
    req,sub=key.split("|")
    for g,vs in gs.items():
        for v in vs:
            GROUP[(req,sub,v)]=g; GROUP.setdefault((req,"*",v),g)   # 세부가 달라도 찾게
        POOL[(req,sub,g)]=list(vs); POOL[(req,"*",g)]=list(vs)
EVENT=[("촉발/관련 사건",s) for s in ("전개","원인","관련","결과")]
DRY = "--apply" not in sys.argv
plan=[];stat=Counter();nogroup=Counter()
def card_pool(req,sub):
    vals=Counter()
    for r in db.execute("select answer from cards where req=? and sub=? and excluded is null",(req,sub)):
        for a in parts(r["answer"],P): vals[a]+=2
    for r in db.execute('''select d.option from cards c join distractors d on d.card_id=c.card_id
     where c.req=? and c.sub=? and c.excluded is null and d.source not like '자동 후보%' ''',(req,sub)):
        vals[r["option"]]+=1
    return vals
for key in list(TG)+[f"{a}|{b}" for a,b in EVENT]:
    if key in ("generated","note"): continue
    req,sub=key.split("|")
    allv=card_pool(req,sub)
    for c in db.execute("select * from cards where req=? and sub=? and tier='필수' and excluded is null",(req,sub)).fetchall():
        ans=parts(c["answer"],P)
        old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
        uniq={}
        for d in old: uniq.setdefault(d["option"],d["source"])
        out=[];src=[];own={norm(a) for a in ans}|{norm(c["keyword"])}
        def add(o,s):
            if len(out)>=CAP or norm(o) in own: return
            if any(chain(o,a) for a in ans): return
            out.append(o); src.append(s); own.add(norm(o))
        if (req,sub) in EVENT:
            ys=[VY[a] for a in ans if a in VY]
            if not ys: stat["연도 모름(사건)"]+=1; continue
            y0=sum(ys)//len(ys)
            for d in old:
                s=uniq[d["option"]]
                if s=="기출" or d["option"] in VY and abs(VY[d["option"]]-y0)<=400: add(d["option"],s if not s.startswith("자동") else "인접")
            for o in sorted((v for v in allv if v in VY),key=lambda v:(abs(VY[v]-y0),-allv[v],v)): add(o,"인접")
            for o,_ in sorted(allv.items(),key=lambda x:(-x[1],x[0])): add(o,"인접")
        else:
            gs={GROUP.get((req,sub,a)) or GROUP.get((req,"*",a)) for a in ans}
            if None in gs: nogroup[c["answer"]]+=1; continue
            for d in old:
                s=uniq[d["option"]]
                if s=="기출" or (GROUP.get((req,sub,d["option"])) or GROUP.get((req,"*",d["option"]))) in gs: add(d["option"],s if not s.startswith("자동") else "인접")
            for g in sorted(gs):
                lst=POOL.get((req,sub,g)) or POOL.get((req,"*",g)) or []
                off=int(c["card_id"][:8],16)%max(1,len(lst))
                for i in range(len(lst)): add(lst[(off+i)%len(lst)],"인접")
            if len(out)<4:   # 묶음이 작으면 같은 요구조건의 이웃 묶음으로 넓힌다
                for (r2,s2,g2),lst in POOL.items():
                    if r2!=req or g2 in gs: continue
                    for v in lst: add(v,"인접")
        stat[key]+=1
        plan.append((dict(c),ans,out,src,len(set(d["option"] for d in old))))
print(dict(stat))
print("묶음을 못 정한 정답:",dict(nogroup) or "없음")
print("합계",len(plan),"| 오답 4개 미만:",len([p for p in plan if len(p[2])<4]))
for p in [p for p in plan if len(p[2])<4]: print("   ",p[0]["keyword"][:24],"|",p[0]["answer"],"->",p[2])
print()
for c,a,o,s,n in plan[:6]:
    print(f"  {c['keyword'][:26]:28}-> {c['answer'][:20]:22} {n} -> {len(o)}")
    print("     ",[f"{x}({y[0]})" for x,y in zip(o,s)])
if not DRY:
    db.close()
    with master.locked(W), master.connect(W) as dbw:
        dbw.execute('begin immediate')
        for c,ans,out,src,_ in plan:
            dbw.execute('delete from distractors where card_id=?',(c['card_id'],))
            for a in ans:
                for rank,(o,s) in enumerate(zip(out,src),1):
                    dbw.execute('insert into distractors values(?,?,?,?,?)',(c['card_id'],a,rank,o,s))
            dbw.execute("update cards set pool_status='확인' where card_id=?",(c['card_id'],))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        dbw.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                    ('*',at,master.dumps(dict(operation='rebuild_tail_pool',at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
