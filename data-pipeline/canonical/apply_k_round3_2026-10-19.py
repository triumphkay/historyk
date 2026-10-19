# -*- coding: utf-8 -*-
"""2026-10-19 3차 묶음 (K 결정).
   1) 유산 이름에서 꼭 필요하지 않은 지역명을 뺀다 — '안동 봉정사 극락전' → '봉정사 극락전'.
      전수 조사 결과 지역명이 앞에 붙은 유산 이름은 이 하나뿐이었다.
      (구황동 금제여래입상·하사창동 철조석가여래좌상처럼 동·리 이름은 지정 명칭의 일부라 남긴다)
   2) 해동성국 — 발해의 별칭이다. 타입을 설명으로 내리고 질문을 손으로 쓴다.
   3) 서시·남시 — 신라의 시장이다. 타입을 설명으로 내리고 '어느 나라의 시장인가?' 로 쓴다.
   4) 황제국 표방·외왕내제 — 고려에 대한 설명이다. 타입을 설명으로 내린다.
   5) 원수부 창설 → 대한제국 보기에서 '일제강점기' 를 뺀다 — 나라가 아니다."""
import sqlite3,re,json,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master, review_store
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
K19="(K 결정 2026-10-19)"
OLD,NEW="안동 봉정사 극락전","봉정사 극락전"
TEMPLE=["봉정사 극락전","부석사 무량수전","수덕사 대웅전","법주사 팔상전","화엄사 각황전",
        "금산사 미륵전","송광사 국사전","무위사 극락전","부석사 조사당"]
RENOTE=("유산 이름에서 꼭 필요하지 않은 지역명을 뺀다는 규칙에 따라 '안동 봉정사 극락전' 을 "
        "'봉정사 극락전' 으로 바꿨다. 보기 쪽 4곳도 같이 바꿨다. "+K19)
#  키워드 : (바꿀 타입, 새 질문 or None, 메모)
FIX={
 "해동성국":(("설명",None),"해동성국이라 불린 나라는?",
   "타입이 단체>기관 이라 질문이 '어느 나라의 제도·기구인가?' 로 나왔다. 해동성국은 발해의 별칭이므로 "
   "타입을 설명으로 내리고 질문을 손으로 썼다. "+K19),
 "서시·남시":(("설명",None),"서시·남시는 어느 나라의 시장인가?",
   "타입이 단체>기관 이라 질문이 '어느 나라의 제도·기구인가?' 로 나왔다. 서시·남시는 시장이므로 "
   "타입을 설명으로 내리고 '어느 나라의 시장인가?' 로 썼다. "+K19),
 "황제국 표방·외왕내제":(("설명",None),"황제국 표방·외왕내제는 어느 나라의 일인가?",
   "타입이 문화>사상 이었으나 사상이 아니라 고려에 대한 설명이다. 타입을 설명으로 내렸다. "+K19),
}
DROP=[("원수부 창설","대한제국",["일제강점기"],
   "보기에 '일제강점기' 가 있었다. 질문이 '어느 나라의 일인가?' 인데 일제강점기는 나라가 아니다. 뺐다. "+K19)]

c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
print("── 1. 지역명 빼기")
ans=c.execute("select card_id,keyword,question from cards where answer=?",(OLD,)).fetchall()
opt=c.execute("""select d.card_id,c.keyword,c.answer from distractors d join cards c using(card_id)
                 where d.option=?""",(OLD,)).fetchall()
print(f"   정답으로 쓰인 카드 {len(ans)}장, 보기로 쓰인 자리 {len(opt)}곳")
for r in ans: print(f"      정답: {r['keyword']} | {r['question']}")
for r in opt: print(f"      보기: {r['keyword'][:22]} → {r['answer']}")
print("── 2~4. 타입·질문")
plan=[]
for kw,(ty,q,note) in FIX.items():
    r=c.execute("select * from cards where keyword=? and req='해당 국가' and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); v=master.values(r); v["타입"]=ty[0]; v["세부"]=ty[1] or "-"
    print(f"   {kw:20} {r['type']}>{r['type_sub'] or '-':4} -> {ty[0]}")
    print(f"      {r['question']}\n   => {q}")
    plan.append((r["card_id"],v,q,note))
print("── 5. 보기 빼기")
for kw,a,drop,note in DROP:
    r=c.execute("select card_id from cards where keyword=? and answer=?",(kw,a)).fetchone()
    cur=[x[0] for x in c.execute("select option from distractors where card_id=? order by rank",(r['card_id'],))]
    print(f"   {kw} → {a}\n      {cur}\n   => {[o for o in cur if o not in drop]}")
# 지역명 바꾼 뒤의 보기
r0=ans[0]; print("── 1-추가. 보기 다시 깔기:",[t for t in TEMPLE if t!=NEW][:8])
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit

# 정답 바꾸기 (오답은 store 가 지우므로 뒤에서 다시 깐다)
cr=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3"); cr.row_factory=sqlite3.Row
rr=dict(cr.execute("select * from cards where answer=?",(OLD,)).fetchone()); cr.close()
v=master.values(rr); v["정답"]=NEW
master.save(W,{"revision":master.revision(W),"card_id":rr["card_id"],"values":v,
  "status":"확인 완료","note":RENOTE,
  "settings":{"question":rr["question"],"question_image":rr["question"]}},
  ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
for cid,v2,q,note in plan:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v2,"status":"확인 완료","note":note,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    db.execute("update distractors set option=? where option=?",(NEW,OLD))
    # 정답이 바뀐 카드의 보기 다시 깔기
    db.execute("delete from distractors where card_id=?",(rr["card_id"],))
    for rank,o in enumerate([t for t in TEMPLE if t!=NEW][:8],1):
        db.execute("insert into distractors values(?,?,?,?,?)",(rr["card_id"],NEW,rank,o,"지정"))
    db.execute("update cards set pool_status='확인' where card_id=?",(rr["card_id"],))
    # 수덕사 카드 보기도 새 이름으로
    db.execute("delete from distractors where card_id='16f5bc16f03d'")
    for rank,o in enumerate([t for t in TEMPLE if t!="수덕사 대웅전"][:8],1):
        db.execute("insert into distractors values(?,?,?,?,?)",("16f5bc16f03d","수덕사 대웅전",rank,o,"지정"))
    for kw,a,drop,note in DROP:
        cid=db.execute("select card_id from cards where keyword=? and answer=?",(kw,a)).fetchone()[0]
        rows=[(x["option"],x["source"]) for x in db.execute(
            "select option,source from distractors where card_id=? order by rank",(cid,)) if x["option"] not in drop]
        db.execute("delete from distractors where card_id=?",(cid,))
        for rank,(o,s) in enumerate(rows,1):
            db.execute("insert into distractors values(?,?,?,?,?)",(cid,a,rank,o,s))
        db.execute("update cards set pool_status='확인' where card_id=?",(cid,))
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_round3_2026-10-19",at=at,rename=[OLD,NEW]))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute("insert or replace into meta values(?,?)",
        ('count_distractors',str(db.execute("select count(*) from distractors").fetchone()[0])))
    db.commit()
master.export_unlocked(W)
review_store.set_review(W,"16f5bc16f03d","확인 완료",RENOTE,master.revision(W))
for kw,a,drop,note in DROP:
    import sqlite3 as s3
    cc=s3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
    cid=cc.execute("select card_id from cards where keyword=? and answer=?",(kw,a)).fetchone()[0]; cc.close()
    review_store.set_review(W,cid,"확인 완료",note,master.revision(W))
print("[적용]")
