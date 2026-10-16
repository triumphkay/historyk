# -*- coding: utf-8 -*-
"""발해 건국 → 인물 축, 정답 대조영 (K 결정 2026-10-16).
   전에는 '어느 왕 때의 일인가? → 발해 고왕' 이었는데, 건국을 한 사람이 고왕 자신이라 말이 안 됐다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
Q="발해를 건국한 인물은?"
OPTS=["검모잠","김유신","장보고","최치원","설총","강수"]
NOTE=("전에는 '발해 건국: 어느 왕 때의 일인가? → 발해 고왕' 이었다. 건국한 사람이 고왕 자신이라 '어느 왕 때' 가 "
 "성립하지 않는다. 묻는 것은 사람이므로 인물 축으로 옮기고 본명 대조영을 답으로 둔다. "
 "출처 58-5·63-4·71-9 는 모두 연표형 문항이고 '발해 건국' 은 거기 찍힌 눈금이다. "
 "건국자가 대조영이라는 근거는 61-10 ⑤ '고구려 유민을 모아 동모산에서 나라를 세웠다' 다. "
 "같은 답을 가진 '동모산 개국' 카드와는 단서가 달라 둘 다 둔다 (K 결정 2026-10-16).")
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
r=dict(c.execute("select * from cards where keyword='발해 건국' and answer='발해 고왕'").fetchone()); c.close()
v=master.values(r); v.update({"요구조건":"주도/관련 인물","세부":"-","정답":"대조영"})
print(f"  발해 건국 | {r['req']}/{r['sub']} -> {v['요구조건']}/{v['세부']} | 발해 고왕 -> 대조영")
print(f"     Q: {r['question']}  ->  {Q}")
if not DRY:
    master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,"status":"확인 완료","note":NOTE,
      "settings":{"question":Q,"question_image":Q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
    with master.locked(W), master.connect(W) as db:
        db.execute('begin immediate')
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for rank,o in enumerate(OPTS,1):
            db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],"대조영",rank,o,'지정'))
        db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   (r['card_id'],at,master.dumps(dict(operation='balhae_founding',at=at))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
