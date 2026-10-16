# -*- coding: utf-8 -*-
"""문화유산 카드의 오답을 같은 종류 안에서 뽑는다 (K 결정 2026-10-16).
   불상 카드에 탑·궁궐이 보기로 나오면 답이 뻔하다.
   다만 '기출' 은 종류가 달라도 남긴다 — 한능검 사진 문항은 국가만 묻고 종류를 안 가리는 경우가 있다
   (종류가 다른 기출 36자리). 바꾸는 것은 풀·자동 후보·보충 363자리다."""
import sqlite3,json,re,sys,os,time
from collections import Counter,defaultdict
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
from answer_parts import parts
H=json.load(open(P+"/analysis/heritage_kinds.json",encoding="utf-8"))
KIND={v:k for k,vs in H["kinds"].items() for v in vs}
GROUPS=[("문화유산 명칭","-"),("문화유산/양식","유산"),("문화유산/양식","기록"),("문화유산/양식","양식")]
CAP=8
def norm(s): return re.sub(r'[\s·.,()\-]','',s or '')
def toks(s): return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
    x,y=toks(a),toks(b)
    if not x or not y or len(x)==len(y): return False
    s,l=(x,y) if len(x)<len(y) else (y,x)
    return l[:len(s)]==s or set(s)<=set(l)
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
# 자주 쓰이는 값부터 — 흔한 문화유산이 더 그럴듯한 보기다
pop=Counter()
for r in db.execute("select answer from cards where excluded is null"):
    for a in parts(r["answer"],P): pop[a]+=2
for r in db.execute("select option from distractors d join cards c on c.card_id=d.card_id where c.excluded is null"):
    pop[r["option"]]+=1
BYKIND=defaultdict(list)
for k,vs in H["kinds"].items():
    BYKIND[k]=sorted(vs,key=lambda v:(-pop[v],v))
DRY = "--apply" not in sys.argv
plan=[];stat=Counter()
for g in GROUPS:
    for c in db.execute("select * from cards where req=? and sub=? and tier='필수' and excluded is null",g).fetchall():
        ans=parts(c["answer"],P); ks=[KIND.get(a) for a in ans]
        if None in ks: stat["종류 모름"]+=1; continue
        ks=set(ks)
        old=[dict(d) for d in db.execute("select * from distractors where card_id=? order by rank",(c["card_id"],))]
        uniq={}
        for d in old: uniq.setdefault(d["option"],d["source"])
        out=[];src=[];own={norm(a) for a in ans}
        def add(o,s):
            if len(out)>=CAP or norm(o) in own: return
            if any(chain(o,a) for a in ans): return
            out.append(o); src.append(s); own.add(norm(o))
        for d in old:                        # 원래 순서를 지킨다
            s=uniq.get(d["option"])
            if s is None: continue
            if s=="기출" or KIND.get(d["option"]) in ks:
                # 같은 종류임을 확인했으므로 '자동 후보'(기계가 뜻을 안 보고 채움) 딱지는 더 맞지 않는다
                if s.startswith("자동 후보") and KIND.get(d["option"]) in ks: s="인접"
                add(d["option"],s); uniq.pop(d["option"],None)
        # 2026-10-16: 인기순으로만 채우면 같은 종류 카드가 전부 같은 8개를 받는다
        # (책 37장이 같은 보기였다). 카드마다 시작점을 돌려 서로 다른 조각을 쓰되,
        # 같은 종류 안이라 그럴듯함은 그대로다. card_id 로 정하므로 돌릴 때마다 같다.
        for k in sorted(ks):
            lst=BYKIND[k]
            off=int(c["card_id"][:8],16)%max(1,len(lst))
            for i in range(len(lst)): add(lst[(off+i)%len(lst)],"인접")
        stat[g[0]+"/"+g[1]]+=1
        plan.append((dict(c),ans,out,src,len(set(d["option"] for d in old))))
print(dict(stat),"| 합계",len(plan))
print("오답 4개 미만:",len([p for p in plan if len(p[2])<4]))
cross=sum(1 for c,a,o,s,_ in plan for x,y in zip(o,s) if KIND.get(x) not in {KIND.get(z) for z in a})
print("고친 뒤에도 종류가 다른 자리:",cross,"(전부 기출이어야 한다)")
badk=[(c['keyword'],x,y) for c,a,o,s,_ in plan for x,y in zip(o,s) if KIND.get(x) not in {KIND.get(z) for z in a} and y!='기출']
print("  그중 기출이 아닌 것:",len(badk),badk[:5])
gb={}
for c,a,o,s,n in plan:
    k=KIND.get(a[0]); gb.setdefault(k,[]).append(frozenset(o))
print()
print("종류별 — 카드 수 / 서로 다른 보기 묶음 / 그 종류의 값 수")
for k in sorted(gb): print(f"   {k:12} {len(gb[k]):4} {len(set(gb[k])):4} {len(BYKIND[k]):4}")
print()
for c,a,o,s,n in plan[:3]+plan[-3:]:
    print(f"  {c['keyword'][:14]:16}-> {c['answer'][:24]:26}[{KIND.get(a[0])}] {n} -> {len(o)}")
    print("     ",[f"{x}({y[0]}{'*' if KIND.get(x) not in {KIND.get(z) for z in a} else ''})" for x,y in zip(o,s)])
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
                    ('*',at,master.dumps(dict(operation='rebuild_heritage_pool',at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.execute('insert or replace into meta values(?,?)',('count_distractors',str(dbw.execute('select count(*) from distractors').fetchone()[0])))
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
