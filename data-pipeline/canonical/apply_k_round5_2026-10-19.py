# -*- coding: utf-8 -*-
"""2026-10-19 5차 묶음 — 대한제국·대한민국이 정답인 카드도 '해당 시대' 축으로 옮긴다 (K 결정).
   원문 9건 모두 '시기' 를 묻는 문항이었다. 대한제국은 나라 이름이기도 하지만 한능검에서
   정답으로 쓰일 때는 1897~1910 의 '시기' 를 뜻한다. 연표표에도 대한제국이 시대(1897)로 들어 있다.
   '은사의 날' 은 정부까지 못박을 수 없지만, 원문 77회 43번이 묻는 것은 '일제강점기인가 광복 이후인가'
   이므로 시대 축의 '대한민국' 이면 출제 의도와 맞는다. 연표표에 대한민국(1948) 눈금을 넣는다."""
import sqlite3,re,json,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
NOTE=("'해당 국가' 축에 있었는데 원문({src})이 묻는 것은 나라가 아니라 시기였다. "
      "대한제국은 나라 이름이기도 하지만 정답으로 쓰일 때는 1897~1910 의 시기를 뜻한다. "
      "'해당 시대/시대' 축으로 옮기고 질문을 다시 썼다 (K 결정 2026-10-19).")
NOTE2=("'해당 국가' 축에 있었는데 원문 77회 43번이 묻는 것은 '일제강점기 기념일인가' 다. "
       "어느 정부 때 생겼는지는 1958년설·1963년설로 갈려 못박을 수 없지만, 시대 축의 '대한민국' 이면 "
       "출제 의도와 맞는다. 연표표에 대한민국(1948) 눈금을 넣었다 (K 결정 2026-10-19).")
#  키워드 : (질문, 원문)
MOVE={
 "간도관리사":("간도관리사는 어느 시기의 관직인가?","60회 32번"),
 "대한국 국제":("대한국 국제는 어느 시기의 제도인가?","60회 32번"),
 "원수부 창설":("원수부 창설은 어느 시기의 일인가?","60회 32번·65회 38번·71회 32번·77회 37번"),
 "백동화":("백동화는 어느 시기의 화폐인가?","57회 13번"),
 "제국신문":("제국신문은 어느 시기의 신문인가?","75회 42번"),
 "경인선 개통식":("경인선 개통식은 어느 시기의 일인가?","77회 37번"),
 "원각사 은세계 공연":("원각사 은세계 공연은 어느 시기의 일인가?","77회 44번"),
 "메가타 화폐 정리 사업":("메가타 화폐 정리 사업은 어느 시기의 일인가?","77회 39번"),
 "은사의 날":("은사의 날은 어느 시기의 기념일인가?",None),
}
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
plan=[]
for kw,(q,s) in MOVE.items():
    r=c.execute("select * from cards where keyword=? and req='해당 국가' and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); v=master.values(r); v.update({"요구조건":"해당 시대","세부":"시대"})
    coll=c.execute("""select card_id from cards where keyword=? and ifnull(act,'')=? and req=? and answer=?
                      and card_id<>?""",(kw,v.get('행위') or '',v['요구조건'],v['정답'],r['card_id'])).fetchone()
    nopt=c.execute("select count(*) from distractors where card_id=?",(r['card_id'],)).fetchone()[0]
    print(f"   {r['tier']} {kw:22} 해당 국가/{r['sub'] or '-':4} → {r['answer']:6} => 해당 시대/시대 (보기 {nopt})"
          + (f"  !! 충돌 {coll['card_id']}" if coll else ""))
    print(f"      {r['question']}\n   => {q}")
    plan.append((r["card_id"],v,q,(NOTE2 if s is None else NOTE.format(src=s))))
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit
for cid,v,q,note in plan:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,"status":"확인 완료","note":note,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
with master.locked(W), master.connect(W) as db:
    db.execute("begin immediate"); at=time.strftime("%Y-%m-%dT%H:%M:%S")
    db.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
        ("*",at,master.dumps(dict(operation="k_round5_2026-10-19",at=at,moved=list(MOVE)))))
    db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
    db.commit()
master.export_unlocked(W)
print("[적용]")
