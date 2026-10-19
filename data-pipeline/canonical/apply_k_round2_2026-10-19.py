# -*- coding: utf-8 -*-
"""2026-10-19 두 번째 묶음.
   1) 절 건물 카드 두 장의 보기를 모두 사찰 건물로 깐다 (K 결정 2026-10-19).
   2) 팔도지리지는 조선 성종으로 확정한다 (동문선 카드가 없다).
   3) '해당 국가' 축에서 질문 틀이 없어 '어느 나라의 일인가?' 로 떨어진 17장을 타입에 맞게 다시 쓴다.
      apply_type_questions_2026-10-16.py 가 문화>기록·인물·설명>연호·문화>사상·제도>조약·문화(세부없음)를
      안 다뤘다. 내 빠뜨림이다.
   4) 타입이 잘못 박힌 카드를 고친다."""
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
TEMPLE=["안동 봉정사 극락전","부석사 무량수전","수덕사 대웅전","법주사 팔상전","화엄사 각황전",
        "금산사 미륵전","송광사 국사전","무위사 극락전","부석사 조사당"]
POOLS=[("4c38433509aa","안동 봉정사 극락전"),("16f5bc16f03d","수덕사 대웅전")]
PNOTE=("보기를 모두 사찰 건물로 깔았다. 궁궐(덕수궁 정관헌·창덕궁 주합루)과 제단(사직단), 양식 이름(주심포)은 "
       "답과 같은 갈래가 아니어서 뺐다. "+K19)
PALDO=("동문선이 들어간 카드가 한 장도 없어 학습제외 조건이 성립하지 않는다. 팔도지리지는 조선 성종 편찬으로 "
       "확정한다. "+K19)
#  card_id : (새 질문, 바꿀 타입 or None, 메모)
QFIX={
 # 문화>기록 — 한 묶음인데 책·신문·노래·그림·신화가 섞여 있다. 카드마다 맞는 말로 쓴다
 "직지심체요절":("{kw}은 어느 나라의 책·기록인가?",None),
 "동국지도":("{kw}는 어느 나라의 책·기록인가?",None),
 "임원경제지":("{kw}는 어느 나라의 책·기록인가?",None),
 "정효 공주 묘지(墓誌)":("{kw}는 어느 나라의 문화유산인가?",("문화","유산")),
 "파적도":("{kw}는 어느 나라의 그림인가?",None),
 "김알지 신화":("{kw}는 어느 나라의 건국 신화인가?",None),
 "제국신문":("{kw}은 어느 나라의 신문인가?",None),
 "김민기 아침 이슬":("{kw}은 어느 나라의 노래인가?",None),
 "코리아나 손에 손 잡고":("{kw}는 어느 나라의 노래인가?",None),
 "현인 굳세어라 금순아":("{kw}는 어느 나라의 노래인가?",None),
 "이해연 단장의 미아리 고개":("{kw}는 어느 나라의 노래인가?",None),
 # 인물
 "단군 왕검":("{kw}은 어느 나라의 인물인가?",None),
 "수로왕":("{kw}은 어느 나라의 인물인가?",None),
 # 설명>연호
 "인안·대흥":("{kw}은 어느 나라의 연호인가?",None),
 "준풍":("{kw}은 어느 나라의 연호인가?",None),
 # 문화>사상
 "해동 천태종":("{kw}은 어느 나라의 종교·사상인가?",None),
 # 문화 (세부 없음)
 "부석사 무량수전":("{kw}은 어느 나라의 문화유산인가?",("문화","유산")),
 # 제도>조약
 "기유약조":("{kw}는 어느 나라가 맺은 조약인가?",None),
}
QNOTE=("'해당 국가' 축의 질문 틀에 이 타입이 없어서 '어느 나라의 일인가?' 로 떨어져 있었다 "
       "(2026-10-16 일괄 작업에서 내가 빠뜨린 타입이다). 타입에 맞게 다시 썼다. 카드 내용은 그대로다. "+K19)
#  타입만 고치는 것 (질문은 그대로 맞다)
TFIX=[("도끼 상소",("사건",None),None),("남북 협상",("사건",None),None),("3당 합당",("사건",None),None),
      ("강제 동원",("사건",None),None),
      ("천마총 금관",("문화","유산"),"천마총 금관은 어느 나라의 문화유산인가?"),
      ("천군",("단체","신분"),"천군은 어느 나라의 신분·관직인가?"),
      ("상·대부·장군",("단체","신분"),"상·대부·장군은 어느 나라의 신분·관직인가?"),
      ("특수 행정 구역 소",("제도","정책"),None)]
TNOTE=("타입이 잘못 박혀 있었다. 지금은 질문이 요구조건에서 나오고 보기는 정답 축에서 나와 눈에 안 띄지만, "
       "'해당 국가' 축처럼 타입으로 질문을 만드는 자리에서는 틀린 문구가 나온다. "+K19)

c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
print("── 1. 사찰 보기")
for cid,ans in POOLS:
    r=c.execute("select keyword,answer from cards where card_id=?",(cid,)).fetchone()
    opts=[t for t in TEMPLE if t!=ans][:8]
    cur=[x[0] for x in c.execute("select option from distractors where card_id=? order by rank",(cid,))]
    print(f"   {r['keyword']} → {r['answer']}\n      {cur}\n   => {opts}")
print("── 2. 팔도지리지 → 확인 완료 (조선 성종 유지)")
print("── 3. 질문 틀")
plan3=[]
for kw,(tmpl,ty) in QFIX.items():
    r=c.execute("select * from cards where keyword=? and req='해당 국가' and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); v=master.values(r); q=tmpl.format(kw=kw)
    if ty: v["타입"],v["세부"]=ty[0],(ty[1] or "-")
    print(f"   {r['type']}>{r['type_sub'] or '-'}" + (f" -> {ty[0]}>{ty[1]}" if ty else "") + f" | {r['question']}\n   => {q}")
    plan3.append((r["card_id"],v,q))
print("── 4. 타입만")
plan4=[]
for kw,ty,nq in TFIX:
    rs=c.execute("select * from cards where keyword=? and excluded is null",(kw,)).fetchall()
    if not rs: print("   ! 없음",kw); continue
    for r in rs:
        r=dict(r); v=master.values(r); v["타입"]=ty[0]; v["세부"]=ty[1] or "-"
        q=nq or r["question"]
        print(f"   {kw:18} {r['type']}>{r['type_sub'] or '-':4} -> {ty[0]}>{ty[1] or '-'} | {r['req']}/{r['sub'] or '-'} → {r['answer']}")
        if nq: print(f"      Q: {r['question']}\n      => {q}")
        plan4.append((r["card_id"],v,q))
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit

for cid,v,q in plan3:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,"status":"확인 완료","note":QNOTE,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
for cid,v,q in plan4:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,"status":"확인 완료","note":TNOTE,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    for cid,ans in POOLS:
        db.execute("delete from distractors where card_id=?",(cid,))
        for rank,o in enumerate([t for t in TEMPLE if t!=ans][:8],1):
            db.execute("insert into distractors values(?,?,?,?,?)",(cid,ans,rank,o,"지정"))
        db.execute("update cards set pool_status='확인' where card_id=?",(cid,))
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_round2_2026-10-19",at=at,
         pools=[x[0] for x in POOLS],qfix=[x[0] for x in plan3],tfix=[x[0] for x in plan4]))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.execute("insert or replace into meta values(?,?)",
        ('count_distractors',str(db.execute("select count(*) from distractors").fetchone()[0])))
    db.commit()
master.export_unlocked(W)
for cid,ans in POOLS: review_store.set_review(W,cid,"확인 완료",PNOTE,master.revision(W))
review_store.set_review(W,"11e0fbc94f46","확인 완료",PALDO,master.revision(W))
print("[적용]")
