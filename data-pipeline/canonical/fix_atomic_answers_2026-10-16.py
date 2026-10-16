# -*- coding: utf-8 -*-
"""이름 안의 '·' 때문에 쪼개진 오답을 바로잡는다 (K 결정 2026-10-16).
   1) 18장: 오답이 '조' / '미 수호 통상 조약' 두 답에 나뉘어 달려 있다 -> 온전한 정답 하나에 단다.
   2) 잘린 조각이 다른 카드의 보기로도 퍼져 있다 -> 빼고, 같은 분류의 깨끗한 값으로 8개까지 채운다."""
import sqlite3,re,sys,os,time,json
from collections import Counter,defaultdict
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
sys.path.insert(0,P+"/canonical"); from answer_parts import parts, atomic
ATOM=atomic(P)
FRAG=set()
for a in ATOM:
    for x in a.split('·'):
        x=x.strip()
        if x: FRAG.add(x)
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
REAL={r[0] for r in db.execute("select distinct answer from cards")}
FRAG={f for f in FRAG if f not in REAL}          # 홀로도 진짜 이름인 것은 조각이 아니다
print("조각으로 판정한 이름:",sorted(FRAG))
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
KEEP={"기출","인접","보충","손","지정"}
clean=defaultdict(Counter)
for r in db.execute('''select c.req,c.sub,d.option,d.source from cards c join distractors d on d.card_id=c.card_id
 where c.excluded is null and d.source not like '자동 후보%' '''):
    if r["option"] not in FRAG: clean[(r["req"],r["sub"])][r["option"]]+=1
for r in db.execute("select req,sub,answer from cards where excluded is null"):
    for a in parts(r["answer"],P): clean[(r["req"],r["sub"])][a]+=0
DRY = "--apply" not in sys.argv
plan=[];stat=Counter()
for c in db.execute("select * from cards where excluded is null").fetchall():
    ans=parts(c["answer"],P)
    old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
    if not old: continue
    shown={d["shown_answer"] for d in old}
    bad=[d for d in old if d["option"] in FRAG]
    if shown==set(ans) and not bad: continue      # 멀쩡하다
    if shown!=set(ans): stat["쪼개진 카드"]+=1
    if bad: stat["조각이 보기로 든 카드"]+=1
    # 보존 순서를 지키며 중복·조각을 걸러낸다
    out=[];src=[];own={norm(a) for a in ans}
    for d in old:
        if d["option"] in FRAG or norm(d["option"]) in own: continue
        out.append(d["option"]); src.append(d["source"]); own.add(norm(d["option"]))
    if len(out)<8:
        pool=clean[(c["req"],c["sub"])]
        for o,_ in sorted(pool.items(),key=lambda x:(-x[1],x[0])):
            if len(out)>=8: break
            if norm(o) in own: continue
            out.append(o); src.append("인접"); own.add(norm(o))
    plan.append((dict(c),ans,out[:8],src[:8],len(old)))
print(dict(stat),"| 고칠 카드",len(plan))
print("고친 뒤 오답 4개 미만:",len([p for p in plan if len(p[2])<4]))
for c,a,o,s,n in plan[:5]:
    print(f"  {c['keyword'][:26]:28}-> {c['answer'][:24]:26} 행 {n} -> 보기 {len(o)}")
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
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        dbw.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                    ('*',at,master.dumps(dict(operation='fix_atomic_answers',at=at,cards=len(plan),frag=sorted(FRAG)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
