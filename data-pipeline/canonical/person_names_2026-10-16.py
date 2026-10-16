# -*- coding: utf-8 -*-
"""왕조 접두어가 붙은 인물 이름 3건을 인물 축의 맨 이름으로 바꾼다 (K 결정 2026-10-16).
   '관련된 인물은?' 을 묻는 카드의 답은 왕 칭호가 아니라 사람 이름이어야 한다.
   왕 축의 같은 사건은 그대로 둔다 — 발해 건국 → 발해 고왕 은 남는다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
#  (키워드, 지금 정답) : (바꿀 값, 질문, 오답, 메모)
PLAN=[
 ("동모산 개국","발해 대조영",{"요구조건":"주도/관련 인물","세부":"-","정답":"대조영"},
  "고구려 유민을 모아 동모산에서 발해를 건국한 인물은?",
  ["검모잠","김유신","장보고","최치원","설총","강수"],
  "질문이 '건국한 인물은?' 인데 답이 왕 칭호(발해 고왕)였다. 묻는 것이 사람이므로 인물 축으로 옮기고 "
  "이름을 답으로 둔다. 왕 축의 '발해 건국 → 발해 고왕' 카드는 그대로 남는다 (K 결정 2026-10-16)."),
 ("경주 사심관에 임명된 인물","신라 경순왕 김부",{"정답":"김부"},
  "경주의 사심관으로 임명된 인물은?",
  ["신숭겸","김유신","장보고","최치원","설총","강수"],
  "요구조건이 이미 주도/관련 인물인데 답에만 왕 칭호가 붙어 있었다. 같은 축의 다른 답(김종서·최충·최우)처럼 "
  "이름만 쓴다. 출처 72-9·73-10 은 각각 견훤·궁예 문항의 '경주의 사심관으로 임명되었다' 오답 보기다 (K 결정 2026-10-16)."),
 ("왕자의 난","조선 태종 이방원",{"정답":"이방원"},
  "관련된 인물은?",
  ["정도전","김종서","신숙주","권근","김종직","정몽주"],
  "요구조건이 주도/관련 인물인데 답에만 왕 칭호가 붙어 있었다. 이름만 쓴다. "
  "왕 축의 '민무구·민무질 제거 → 조선 태종' 같은 카드는 그대로다 (K 결정 2026-10-16)."),
 ("제2차 왕자의 난","조선 태종 이방원",{"정답":"이방원"},
  "관련된 인물은?",
  ["정도전","김종서","신숙주","권근","김종직","정몽주"],
  "요구조건이 주도/관련 인물인데 답에만 왕 칭호가 붙어 있었다. 이름만 쓴다 (K 결정 2026-10-16)."),
]
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
rows=[]
for kw,ans,ch,q,opts,note in PLAN:
    r=c.execute("select * from cards where keyword=? and answer=?",(kw,ans)).fetchone()
    if not r: print("   ! 없음",kw,ans); continue
    r=dict(r); v=master.values(r); v.update(ch); rows.append((r,v,q,opts,note))
    print(f"  {kw[:28]:30}|{v['요구조건']}/{v['세부']:4}| {ans[:18]:20}-> {v['정답']}")
c.close()
if not DRY:
    for r,v,q,opts,note in rows:
        master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,
          "status":"확인 완료","note":note,"settings":{"question":q,"question_image":q}},
          ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
    with master.locked(W), master.connect(W) as db:
        db.execute('begin immediate')
        for r,v,q,opts,note in rows:
            db.execute('delete from distractors where card_id=?',(r['card_id'],))
            for rank,o in enumerate(opts,1):
                db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],v['정답'],rank,o,'지정'))
            db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   ('*',at,master.dumps(dict(operation='person_names',at=at,
                    cards=[(r['keyword'],v['정답']) for r,v,_,_,_ in rows]))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
        db.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
