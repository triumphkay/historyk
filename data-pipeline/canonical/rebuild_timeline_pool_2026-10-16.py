# -*- coding: utf-8 -*-
"""시대·국가 카드의 오답을 연표표로 다시 채운다 (K 결정 2026-10-16).
   왕 카드와 같은 생각이다 — 연표에서 가까운 시기부터 뽑는다.
   시대를 묻는 카드에 왕 이름이 들어간 자리 290개는 전부 '풀' 딱지였다. 기출·인접은 하나도 없어 전부 바꾼다."""
import sqlite3,json,re,sys,os,time
from collections import Counter
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
T=json.load(open(P+"/analysis/timeline.json",encoding="utf-8"))
GROUP={"eras":{e["label"]:e["year"] for e in T["eras"]},
       "states":{s["label"]:s["year"] for s in T["states"]}}
SAME={}
for p in T["same"]:
    SAME.setdefault(p["a"],set()).add(p["b"]); SAME.setdefault(p["b"],set()).add(p["a"])
CAP=8; KEEP={"기출","인접","보충","손","지정"}
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
def toks(s): return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
    x,y=toks(a),toks(b)
    if not x or not y or len(x)==len(y): return False
    s,l=(x,y) if len(x)<len(y) else (y,x)
    return l[:len(s)]==s
def build(answers,keep,tbl):
    out=[];src=[];own={norm(a) for a in answers}
    for a in answers: own|={norm(x) for x in SAME.get(a,())}
    for o,s in keep:
        if norm(o) in own or o not in tbl: continue   # 축이 다른 값(왕 이름)은 보존하지 않는다
        out.append(o); src.append(s); own.add(norm(o))
    def add(x):
        if len(out)>=CAP or norm(x) in own: return
        if any(chain(x,a) for a in answers): return
        out.append(x); src.append("인접"); own.add(norm(x))
    for a in answers:
        if a not in tbl: continue
        y=tbl[a]
        for x in sorted((z for z in tbl if z!=a),key=lambda z:(abs(tbl[z]-y),z)): add(x)
    return out,src
DRY = "--apply" not in sys.argv
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
plan=[];dropped=Counter();stat=Counter()
for c in db.execute("select * from cards where excluded is null and tier='필수'").fetchall():
    if c["req"]=="해당 시대" and c["sub"] in ("시대","정부","정부·날짜"): tbl=GROUP["eras"];g="시대"
    elif c["req"]=="해당 국가": tbl=GROUP["states"];g="국가"
    else: continue
    answers=[x.strip() for x in c["answer"].split("·") if x.strip()]
    if not all(a in tbl for a in answers): continue     # 정답이 왕인 카드는 건드리지 않는다
    old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
    keep=[(d["option"],d["source"]) for d in old if d["source"] in KEEP]
    out,src=build(answers,keep,tbl)
    for d in old:
        if d["option"] not in out: dropped[(d["option"],d["source"])]+=1
    stat[g]+=1
    plan.append((dict(c),answers,out,src,len(set(d["option"] for d in old))))
print("대상:",dict(stat),"| 합계",len(plan))
print("오답 4개 미만:",len([p for p in plan if len(p[2])<4]))
for p in [p for p in plan if len(p[2])<4][:8]:
    print("   ",p[0]["keyword"][:26],"|",p[0]["answer"],"->",p[2])
print()
print("버려지는 값 상위 15 (딱지별):")
for (o,s),n in dropped.most_common(15): print(f"   {o:22} {s:22} {n}")
print()
print("== 표본")
for c,a,o,s,n in plan[:3]+plan[-3:]:
    print(f"  {c['keyword'][:24]:26}-> {c['answer'][:20]:22} {n}개 -> {len(o)}개")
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
                    ('*',at,master.dumps(dict(operation='rebuild_timeline_pool',at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
