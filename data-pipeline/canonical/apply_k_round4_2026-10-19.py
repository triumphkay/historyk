# -*- coding: utf-8 -*-
"""2026-10-19 4차 묶음 — '해당 국가' 축인데 정답이 현대인 카드를 '해당 시대' 축으로 옮긴다 (K 결정).
   원문을 모두 확인했다. 아홉 장 모두 '시기' 를 묻는 문항의 오답 보기였고, 출제 의도는
   '일제강점기가 아니다' 까지만 못박는다. 어느 정부인지는 작품·기념일 자체의 연도에서 나온다 —
   메모에 근거 연도를 적어 둔다.
   대한제국이 정답인 8장은 그대로 둔다. 대한제국은 나라 이름이라 '어느 나라' 가 성립한다
   (간도관리사·대한국 국제·원수부 창설·백동화·제국신문·경인선 개통식·원각사 은세계 공연·
    메가타 화폐 정리 사업).
   '은사의 날' 은 1958년 시작설과 1963년 '은사의 날' 명명설이 갈려 한 정부로 못박을 수 없어 남긴다.
   덤으로 70회 22번에서 나온 뒤집힌 참고 카드 3장의 질문을 원문 문구대로 고친다."""
import sqlite3,re,json,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master, review_store
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
BASE=("'해당 국가' 축에 있었는데 정답이 '대한민국' 이라 '어느 나라인가?' 로 물어도 가릴 것이 없었다. "
      "'해당 시대/정부' 축으로 옮겼다. 원문({src})은 '시기' 를 묻는 문항의 오답 보기로 쓰여 "
      "'일제강점기가 아니다' 까지만 못박는다. 정부는 {why} 에서 나온다 (K 결정 2026-10-19).")
#  키워드 : (새 정답, 질문, 원문, 근거)
MOVE={
 "현인 굳세어라 금순아":("대한민국 이승만 정부","현인 굳세어라 금순아는 어느 정부 때의 노래인가?",
   "77회 40번","1953년 발표 — 6.25 전쟁 피란을 노래한 곡"),
 "이해연 단장의 미아리 고개":("대한민국 이승만 정부","이해연 단장의 미아리 고개는 어느 정부 때의 노래인가?",
   "77회 40번","1956년 발표 — 6.25 전쟁 납북을 노래한 곡"),
 "제헌절":("대한민국 이승만 정부","제헌절이 국경일로 정해진 것은 어느 정부 때인가?",
   "77회 43번","1949년 국경일에 관한 법률로 지정"),
 "김민기 아침 이슬":("대한민국 박정희 정부","김민기 아침 이슬은 어느 정부 때의 노래인가?",
   "77회 40번","1971년 발표, 1975년 금지곡 지정"),
 "향토 예비군의 날":("대한민국 박정희 정부","향토 예비군의 날이 생긴 것은 어느 정부 때인가?",
   "77회 43번","1968년 향토예비군 창설"),
 "코리아나 손에 손 잡고":("대한민국 노태우 정부","코리아나 손에 손 잡고는 어느 정부 때의 노래인가?",
   "77회 40번","1988년 서울 올림픽 공식 주제가"),
 "시화호 조성":("대한민국 김영삼 정부","시화호 조성은 어느 정부 때의 일인가?",
   "77회 12번","1994년 시화방조제 완공"),
 "이산가족의 날":("대한민국 윤석열 정부","이산가족의 날이 국가기념일로 정해진 것은 어느 정부 때인가?",
   "77회 43번","2023년 국가기념일 지정 (음력 8월 13일)"),
}
KEEPNOTE=("'해당 국가' 축에 있고 정답이 '대한민국' 이지만, 시작 시점이 1958년(강경여중고 청소년적십자 위문)과 "
  "1963년('은사의 날' 명명)로 갈려 한 정부로 못박을 수 없다. 원문 77회 43번도 '일제강점기가 아니다' "
  "까지만 말한다. 그래서 그대로 둔다 (2026-10-19).")
#  70회 22번 뒤집힌 참고 카드 — 원문 문구대로
TEMPLEQ={
 "팔상도":("팔상도가 있는 절은?",
   "원문 70회 22번 (가) 보은 법주사 — '오층 목조탑 내부에 부처의 일생을 그린 팔상도가 있다'. "
   "질문이 '팔상도와 관련된 문화유산은?' 이라 무엇을 묻는지 흐렸다. 원문 문구대로 고쳤다 (2026-10-19)."),
 "무량수전":("무량수전이 있는 절은?",
   "원문 70회 22번 (나) 영주 부석사 — '배흘림기둥에 주심포 양식으로 축조된 무량수전이 있다'. "
   "원문 문구대로 고쳤다 (2026-10-19)."),
 "극락전":("현존하는 우리나라 최고(最古)의 목조 건물인 극락전이 있는 절은?",
   "원문 70회 22번 (다) 안동 봉정사 — '현존하는 우리나라 최고(最古)의 목조 건물인 극락전이 있다'. "
   "극락전만으로는 무위사 극락전과 갈리지 않아 원문의 '최고(最古)' 를 질문에 넣었다. "
   "'최고 목조 건물 → 봉정사 극락전' 필수 카드와 묻는 방향이 반대인 참고 카드다 (2026-10-19)."),
}
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
print("── 해당 국가 → 해당 시대/정부")
plan=[]
for kw,(ans,q,s,why) in MOVE.items():
    r=c.execute("select * from cards where keyword=? and req='해당 국가' and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); v=master.values(r)
    v.update({"요구조건":"해당 시대","세부":"정부","정답":ans})
    coll=c.execute("""select card_id from cards where keyword=? and ifnull(act,'')=? and req=? and answer=?
                      and card_id<>?""",(kw,v.get('행위') or '',v['요구조건'],ans,r['card_id'])).fetchone()
    print(f"   {kw:24} {r['req']}/{r['sub'] or '-':4} → {r['answer']:8} =>  해당 시대/정부 → {ans}"
          + (f"   !! 충돌 {coll['card_id']}" if coll else ""))
    print(f"      Q: {r['question']}\n      => {q}   [{s} · {why}]")
    plan.append((r["card_id"],v,q,BASE.format(src=s,why=why)))
print("── 그대로 두는 것")
print("   은사의 날 → 대한민국 (시작 시점이 갈린다)")
for kw in ["간도관리사","대한국 국제","원수부 창설","백동화","제국신문","경인선 개통식",
           "원각사 은세계 공연","메가타 화폐 정리 사업"]:
    r=c.execute("select answer,question from cards where keyword=? and req='해당 국가' and excluded is null",(kw,)).fetchone()
    if r: print(f"   {kw:22} → {r['answer']} | {r['question']}")
print("── 70회 22번 뒤집힌 참고 카드 질문")
plan2=[]
for kw,(q,note) in TEMPLEQ.items():
    r=c.execute("select * from cards where keyword=? and req='문화유산/양식' and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); print(f"   {kw} → {r['answer']}\n      {r['question']}\n      => {q}")
    plan2.append((r["card_id"],master.values(r),q,note))
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit
for cid,v,q,note in plan+plan2:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,"status":"확인 완료","note":note,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_round4_2026-10-19",at=at,
         moved=list(MOVE),templeq=list(TEMPLEQ)))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.commit()
master.export_unlocked(W)
cc=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
cid=cc.execute("select card_id from cards where keyword='은사의 날'").fetchone()[0]; cc.close()
review_store.set_review(W,cid,"확인 완료",KEEPNOTE,master.revision(W))
print("[적용]")
