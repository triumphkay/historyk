# -*- coding: utf-8 -*-
"""질문에 키워드를 반드시 넣는다 (K 결정 2026-10-16).
   앱에서 키워드 줄을 따로 두지 않아도 되게, 질문만 읽어도 말이 되게 만든다.

   틀 단위로 가른다.
     문장형 — 키워드가 주어('{키워드}은/는 …')이거나 관형어('{키워드}와/과 관련된 …')인 틀.
              키워드가 무엇이든 문법이 맞는다.
     콜론형 — 키워드를 동사의 목적어로 받는 틀('이 활동을 한', '맞서 싸운', '이 일로 일어난',
              '이 일의 원인'). 키워드가 행동이 아니면 깨지므로 '{키워드}: {기존 질문}' 으로 둔다 (K 제안).
   [사진] 카드는 그림이 문제라 건드리지 않는다.
   질문은 배포 CSV 에 없고 cards·card_answers 에만 있으므로 한 트랜잭션으로 바로 고친다
   (카드마다 store.save 를 부르면 2,100번이라 2분을 넘긴다)."""
import sqlite3,sys,os,time
from collections import Counter
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
SENT={
 "어느 왕 때의 일인가?":("S","어느 왕 때의 일인가?"),
 "어느 왕 때의 것인가?":("S","어느 왕 때의 것인가?"),
 "어느 왕 때의 인물인가?":("S","어느 왕 때의 인물인가?"),
 "어느 시기의 일인가?":("S","어느 시기의 일인가?"),
 "어느 정부 때의 일인가?":("S","어느 정부 때의 일인가?"),
 "어떤 사건 중에 있었던 일인가?":("S","어떤 사건 중에 있었던 일인가?"),
 "어느 나라의 일인가?":("S","어느 나라의 일인가?"),
 "어느 나라의 제도·기구인가?":("S","어느 나라의 제도·기구인가?"),
 "어느 나라의 문화유산인가?":("S","어느 나라의 문화유산인가?"),
 "어느 나라의 풍속인가?":("S","어느 나라의 풍속인가?"),
 "어느 나라의 신분·관직인가?":("S","어느 나라의 신분·관직인가?"),
 "어느 나라의 지역인가?":("S","어느 나라의 지역인가?"),
 "어느 개혁의 내용인가?":("S","어느 개혁의 내용인가?"),
 "어느 시대의 모습인가?":("S","어느 시대의 모습인가?"),
 "관련된 인물은?":("G","관련된 인물은?"),
 "관련된 지역·장소는?":("G","관련된 지역·장소는?"),
 "관련된 문화유산은?":("G","관련된 문화유산은?"),
 "관련된 기구는?":("G","관련된 기구는?"),
 "관련된 제도·정책은?":("G","관련된 제도·정책은?"),
 "관련된 책·기록은?":("G","관련된 책·기록은?"),
 "관련된 조약은?":("G","관련된 조약은?"),
 "관련된 종교·사상은?":("G","관련된 종교·사상은?"),
 "관련된 헌법·개헌은?":("G","관련된 헌법·개헌은?"),
 "관련된 법령·헌법은?":("G","관련된 법령·헌법은?"),
 "관련된 신분·계층은?":("G","관련된 신분·계층은?"),
 "관련된 풍속은?":("G","관련된 풍속은?"),
 "이와 관련된 사건은?":("G","관련된 사건은?"),
}
COLON={"이 일의 원인·계기가 된 것은?","이 활동을 한 단체는?","이 활동을 한 부대·군대는?",
       "맞서 싸운 나라·세력은?","이 일로 일어난 것은?","이 약조를 맺은 상대 나라는?",
       "이 운동이 처음 시작된 지역은?"}
def josa(w,a,b):
    if not w: return a
    ch=w[-1]
    if not ('가'<=ch<='힣'): return b
    return a if (ord(ch)-0xAC00)%28 else b
def make(kw,q):
    if q in COLON: return f"{kw}: {q}"
    f=SENT.get(q)
    if not f: return None
    k,tail=f
    if k=="S": return f"{kw}{josa(kw,'은','는')} {tail}"
    return f"{kw}{josa(kw,'과','와')} {tail}"
DRY = "--apply" not in sys.argv
NOTE=("질문만 읽어도 말이 되도록 키워드를 넣었다. 앱에서 키워드 줄을 따로 두지 않기 위해서다. "
      "키워드를 목적어로 받으면 깨지는 틀은 '키워드: 질문' 으로 뒀다 (K 결정 2026-10-16).")
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
plan=[];stat=Counter();left=Counter()
for c in db.execute("select * from cards where excluded is null").fetchall():
    q=(c["question"] or "").strip(); kw=c["keyword"]
    if kw=="[사진]": stat["[사진] — 그대로"]+=1; continue
    if kw in q: stat["이미 키워드 있음 — 그대로"]+=1; continue
    nq=make(kw,q)
    if not nq: left[q]+=1; continue
    stat["콜론형" if q in COLON else "문장형"]+=1
    plan.append((c["card_id"],c["tier"],nq,c["question_image"]))
db.close()
print("바꿀 카드",len(plan),"|",dict(stat))
print("손으로 쓴 질문이라 그대로:",sum(left.values()),"장")
if not DRY:
    import json
    with master.locked(W), master.connect(W) as dbw:
        dbw.execute("begin immediate")
        at=time.strftime("%Y-%m-%dT%H:%M:%S")
        for cid,tier,nq,qi in plan:
            dbw.execute("update cards set question=?,question_image=? where card_id=?",(nq,qi or nq,cid))
            dbw.execute("update card_answers set question=? where card_id=?",(nq,cid))
            row=dbw.execute("select payload from reviews where card_id=?",(cid,)).fetchone()
            e=json.loads(row["payload"])
            e.setdefault("history",[]).append({"at":at,"status":e.get("status"),"note":NOTE,
                "previous_status":e.get("status"),"previous_note":e.get("note"),"operation":"keyword_questions"})
            e.update(status=("확인 완료" if tier=="참고" else "재검토"),note=NOTE)
            dbw.execute("update reviews set payload=? where card_id=?",(master.dumps(e),cid))
        dbw.execute("insert into edit_events(card_id,at,payload) values(?,?,?)",
                    ("*",at,master.dumps(dict(operation="keyword_questions",at=at,cards=len(plan)))))
        dbw.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        dbw.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
