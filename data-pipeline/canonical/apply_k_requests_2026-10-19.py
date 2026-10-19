# -*- coding: utf-8 -*-
"""2026-10-16 메모 복구로 되살아난 K 요청을 적용한다 (2026-10-19).
   질문 문구 · 키워드 · 요구조건·정답 · 오답 네 갈래로 나눠 한 트랜잭션씩 처리한다."""
import sqlite3,re,json,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master, review_store
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
K="(K 요청 2026-10-16, 2026-10-19 적용)"

# ─── 1. 질문 문구만 바꾸는 것 ───────────────────────────────
QONLY=[
 ("c830176d83f4","곽우록을 저술한 사람은?",
  "'관련된 인물은?' 이 아니라 누가 썼는지를 물어야 한다는 요청대로 '저술한 사람은?' 으로 바꿨다. "+K),
 ("654be27a69f8","대흥은 어느 왕의 연호인가?",
  "연호 카드라 '어느 왕 때의 것인가?' 대신 '어느 왕의 연호인가?' 로 바꿨다. "+K),
 ("beaa52b74fa6","최현배와 관련된 사건은?",
  "키워드가 인물이라 '어떤 사건 중에 있었던 일인가?' 가 맞지 않아 '관련된 사건은?' 으로 바꿨다. "+K),
]
# ─── 2. 키워드를 바꾸는 것 (질문도 같이) ─────────────────────
KWCH=[
 ("117e2effe406",{"키워드":"송나라·아라비아 상인 교역"},"송나라·아라비아 상인 교역은 어느 나라의 일인가?",None,
  "키워드가 사람 집단이라 '어느 나라의 일인가?' 와 맞지 않았다. 요청대로 '송나라·아라비아 상인 교역' 으로 바꿨다. "+K),
 ("7990f75bca9b",{"키워드":"청 상인이 조선 내에 개점"},"청 상인이 조선 내에 개점: 관련된 조약은?",None,
  "요청대로 키워드를 '청 상인이 조선 내에 개점' 으로 줄였다. 키워드가 문장이라 콜론형 질문으로 뒀다. "+K),
 ("f7879ab715df",{"키워드":"준왕에게 망명","요구조건":"해당 주체","세부":"인물","정답":"위만"},
  "준왕에게 망명한 인물은?",["우거왕","단군왕검","주몽","온조","박혁거세","김수로"],
  "(가) 항목이 묻는 것은 왕이 아니라 망명한 인물이라는 요청대로 키워드·요구조건·정답을 모두 옮겼다. "
  "정답이 바뀌어 오답을 고조선·초기 국가 인물로 새로 깔았다. "+K),
]
# ─── 3. 학습제외 ───────────────────────────────────────
EXCL=[
 ("96154e84bbb7","키워드가 정답의 자기참조('위만 조선 건국' → '고조선 위만')라 학습에서 제외한다. "+K),
]
# ─── 4. 박승환 자결 → 이미 있는 '대한제국 군대 해산' 카드로 합친다 ───
MERGE=("dd96cb0b7d17","392e8a3a5529",
 "키워드를 '대한제국 군대 해산' 으로 바꾸라는 요청인데 그 키워드·요구조건·정답(원인 → 정미 7조약) 카드가 "
 "참고 등급으로 이미 있었다. 같은 카드가 두 장 되므로 참고 카드를 필수로 올리고 출처를 그쪽으로 옮긴 뒤 "
 "'박승환 자결' 카드를 학습제외로 돌렸다. "+K)
# ─── 5. 오답만 바꾸는 것 ────────────────────────────────
#   (card_id, 뺄 것, 바꿀 것 {전:후}, 넣을 것, 메모)
DIST=[
 ("b32b8248ef3b",["중앙아시아","함경도"],{},["충남 공주"],
  "요청대로 중앙아시아·함경도를 빼고 충남 공주를 넣었다. "+K),
 ("846da35cfcd9",["동사강목","발해고","무예도보통지","북학의","유교구신론","삼국유사","동국통감"],{},
  ["목판 활자","경자자","을해자"],
  "요청대로 보기를 갑인자·목판 활자·경자자·을해자 네 개로 바꿨다. 활자가 아닌 책 이름은 모두 뺐다. "+K),
 ("4c38433509aa",["덕수궁","경운궁","주심포"],{"법주사":"법주사 팔상전","부석사":"부석사 무량수전"},[],
  "요청대로 덕수궁·경운궁·주심포를 빼고 절 이름을 건물 이름으로 바꿨다. "+K),
 ("16f5bc16f03d",["사직단","주심포","봉정사"],{"법주사":"법주사 팔상전","부석사":"부석사 무량수전"},["화엄사 각황전"],
  "요청대로 사직단·주심포를 빼고 절 이름을 건물 이름으로 바꿨으며 화엄사 각황전을 넣었다. "
  "'봉정사 → 봉정사 극락전' 은 보기에 이미 '안동 봉정사 극락전' 이 있어 같은 건물이 두 번 나오므로 "
  "봉정사 쪽을 뺐다. "+K),
 ("e1212cf41a1b",[],{},["2차 왕자의 난"],
  "요청대로 '2차 왕자의 난' 을 보기에 넣었다. "+K),
]

c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
def card(cid):
    r=c.execute("select * from cards where card_id=?",(cid,)).fetchone()
    if not r: raise SystemExit("없는 카드 "+cid)
    return dict(r)
print("── 1. 질문 문구")
for cid,q,_ in QONLY:
    r=card(cid); print(f"   {r['keyword']} → {r['answer']}\n      {r['question']}\n   => {q}")
print("── 2. 키워드")
plan2=[]
for cid,ch,q,opts,note in KWCH:
    r=card(cid); v=master.values(r); before=dict(v); v.update(ch)
    coll=c.execute("""select card_id from cards where keyword=? and ifnull(act,'')=? and req=? and answer=?
                      and card_id<>?""",(v['키워드'],v.get('행위') or '',v['요구조건'],v['정답'],cid)).fetchone()
    print(f"   {before['키워드']} / {before['요구조건']}/{before.get('세부')} → {before['정답']}")
    print(f"=> {v['키워드']} / {v['요구조건']}/{v.get('세부')} → {v['정답']}   {'!! 충돌 '+coll['card_id'] if coll else ''}")
    print(f"      Q: {q}")
    plan2.append((r,v,q,opts,note))
print("── 3. 학습제외")
for cid,why in EXCL:
    r=card(cid); print(f"   {r['keyword']} / {r['req']} → {r['answer']} | {r['tier']}")
print("── 4. 합치기")
a=card(MERGE[0]); b=card(MERGE[1])
na=c.execute("select count(*) from card_sources where card_id=?",(a['card_id'],)).fetchone()[0]
nb=c.execute("select count(*) from card_sources where card_id=?",(b['card_id'],)).fetchone()[0]
print(f"   버릴 쪽 {a['keyword']} → {a['answer']} ({a['tier']}, 출처 {na})")
print(f"   남길 쪽 {b['keyword']} → {b['answer']} ({b['tier']}, 출처 {nb}) → 필수")
print("── 5. 오답")
for cid,drop,ren,add,note in DIST:
    r=card(cid)
    cur=[x['option'] for x in c.execute("select option from distractors where card_id=? order by rank",(cid,))]
    new=[ren.get(o,o) for o in cur if o not in drop]
    for o in add:
        if o not in new: new.append(o)
    seen=[];[seen.append(o) for o in new if o not in seen]
    print(f"   {r['keyword']} → {r['answer']}\n      {cur}\n   => {seen}")
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit

# ── 적용 ──────────────────────────────────────────────
for cid,q,note in QONLY:
    r=card(cid) if False else None
rows=[]
cr=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); cr.row_factory=sqlite3.Row
for cid,q,note in QONLY:
    r=dict(cr.execute("select * from cards where card_id=?",(cid,)).fetchone())
    rows.append((cid,master.values(r),q,None,note))
for r,v,q,opts,note in plan2: rows.append((r['card_id'],v,q,opts,note))
cr.close()
for cid,v,q,opts,note in rows:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,
      "status":"확인 완료","note":note,"settings":{"question":q,"question_image":q}},
      ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    # 지정 오답 (정답이 바뀐 카드)
    for cid,v,q,opts,note in rows:
        if not opts: continue
        db.execute("delete from distractors where card_id=?",(cid,))
        for rank,o in enumerate(opts,1):
            db.execute("insert into distractors values(?,?,?,?,?)",(cid,v['정답'],rank,o,'지정'))
    # 학습제외
    for cid,why in EXCL:
        db.execute("update cards set excluded=?,study_order=null where card_id=?",(why,cid))
        db.execute("delete from distractors where card_id=?",(cid,))
        for d in db.execute("select deck,position,row_json from deck_rows where card_id=?",(cid,)).fetchall():
            it=json.loads(d['row_json']); it['학습제외']=why
            db.execute("update deck_rows set row_json=? where deck=? and position=?",(master.dumps(it),d['deck'],d['position']))
    # 합치기
    dead,keep,why=MERGE
    db.execute("update card_sources set card_id=? where card_id=?",(keep,dead))
    db.execute("update cards set tier='필수' where card_id=?",(keep,))
    db.execute("update cards set excluded=?,study_order=null where card_id=?",(why,dead))
    db.execute("delete from distractors where card_id=?",(dead,))
    for d in db.execute("select deck,position,row_json from deck_rows where card_id=?",(dead,)).fetchall():
        it=json.loads(d['row_json']); it['학습제외']=why
        db.execute("update deck_rows set row_json=? where deck=? and position=?",(master.dumps(it),d['deck'],d['position']))
    # 오답 손질
    for cid,drop,ren,add,note in DIST:
        cur=[(x['shown_answer'],x['option'],x['source']) for x in
             db.execute("select shown_answer,option,source from distractors where card_id=? order by rank",(cid,))]
        sa=cur[0][0] if cur else db.execute("select answer from cards where card_id=?",(cid,)).fetchone()[0]
        new=[];seen=set()
        for _,o,s in cur:
            if o in drop: continue
            o2=ren.get(o,o)
            if o2 in seen: continue
            seen.add(o2); new.append((o2,'지정' if o2!=o else s))
        for o in add:
            if o not in seen: seen.add(o); new.append((o,'지정'))
        db.execute("delete from distractors where card_id=?",(cid,))
        for rank,(o,s) in enumerate(new,1):
            db.execute("insert into distractors values(?,?,?,?,?)",(cid,sa,rank,o,s))
        db.execute("update cards set pool_status='확인' where card_id=?",(cid,))
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_requests_2026-10-19",at=at,
         qonly=[x[0] for x in QONLY],kw=[x[0] for x in KWCH],excl=[x[0] for x in EXCL],
         merge=MERGE[:2],dist=[x[0] for x in DIST]))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute("insert or replace into meta values(?,?)",
        ('count_distractors',str(db.execute("select count(*) from distractors").fetchone()[0])))
    db.commit()
master.export_unlocked(W)
for cid,why in EXCL: review_store.set_review(W,cid,'확인 완료',why,master.revision(W))
review_store.set_review(W,MERGE[0],'확인 완료',MERGE[2],master.revision(W))
review_store.set_review(W,MERGE[1],'확인 완료',MERGE[2],master.revision(W))
for cid,drop,ren,add,note in DIST: review_store.set_review(W,cid,'확인 완료',note,master.revision(W))
print("[적용]")
