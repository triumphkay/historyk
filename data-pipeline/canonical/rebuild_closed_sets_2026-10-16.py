# -*- coding: utf-8 -*-
"""후보가 몇 개 안 되는 닫힌 분류의 오답을 전부 채운다 (K 결정 2026-10-16).
   종교·조약·헌법·신분·상대 국가처럼 고를 값이 8~16개뿐인 축이다.
   '가까운 순서' 같은 게 없고 그냥 그 분류의 값이 전부 그럴듯한 보기다.
   기존 기출·지정은 앞에 그대로 두고 나머지를 채운 뒤 '인접' 딱지를 단다."""
import sqlite3,re,sys,os,time
from collections import Counter,defaultdict
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
from answer_parts import parts
GROUPS=[("종교/사상","-"),("체결 조약/법령","조약"),("체결 조약/법령","헌법"),
        ("신분/사회","신분"),("상대 국가","국가"),("체결 조약/법령","법령")]
CAP=8; KEEP={"기출","인접","보충","손","지정"}
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
def toks(s): return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
    x,y=toks(a),toks(b)
    if not x or not y or len(x)==len(y): return False
    s,l=(x,y) if len(x)<len(y) else (y,x)
    if l[:len(s)]==s: return True
    # 2026-10-16: 한쪽 낱말이 다른 쪽에 모두 들어 있으면 포함 관계다 (불교 / 선종 불교).
    # 그러면 둘 다 답이 되어 오답으로 못 쓴다. 교종 불교 / 선종 불교 는 서로 걸리지 않는다.
    return set(s) <= set(l)
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
pool=defaultdict(Counter)
for r in db.execute("select req,sub,answer from cards where excluded is null"):
    for a in parts(r["answer"],P): pool[(r["req"],r["sub"])][a]+=1
for r in db.execute('''select c.req,c.sub,d.option from cards c join distractors d on d.card_id=c.card_id
 where c.excluded is null and d.source not like '자동 후보%' '''):
    pool[(r["req"],r["sub"])][r["option"]]+=1
DRY = "--apply" not in sys.argv
plan=[];stat=Counter()
for g in GROUPS:
    vals=pool[g]
    for c in db.execute("select * from cards where req=? and sub=? and tier='필수' and excluded is null",g).fetchall():
        ans=parts(c["answer"],P)
        old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
        out=[];src=[];own={norm(a) for a in ans}
        def add(o,s):
            if len(out)>=CAP or norm(o) in own: return
            if any(chain(o,a) for a in ans): return
            out.append(o); src.append(s); own.add(norm(o))
        for d in old:
            if d["source"] in KEEP: add(d["option"],d["source"])
        for o,_ in sorted(vals.items(),key=lambda x:(-x[1],x[0])): add(o,"인접")
        stat[g[0]+"/"+g[1]]+=1
        plan.append((dict(c),ans,out,src,len(set(d["option"] for d in old))))
print(dict(stat),"| 합계",len(plan))
short=[p for p in plan if len(p[2])<4]
print("오답 4개 미만:",len(short))
for c,a,o,s,n in short: print("   ",c["keyword"][:26],"|",c["answer"],"->",o)
print()
for c,a,o,s,n in plan[:2]+plan[22:24]+plan[-3:]:
    print(f"  {c['keyword'][:24]:26}-> {c['answer'][:20]:22} {n} -> {len(o)}")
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
                    ('*',at,master.dumps(dict(operation='rebuild_closed_sets',at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
