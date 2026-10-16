# -*- coding: utf-8 -*-
"""후백제 견훤 → 견훤 (인물 축 한 장만). K 결정 2026-10-16: 본명이 있으면 이름, 없으면 왕호.
   견훤은 그 자체가 본명이다. 백제 성왕·고구려 광개토대왕은 시호뿐이라 왕조를 붙인 채로 둔다.
   실시한 국왕 축의 견훤 카드 6장은 왕을 묻는 것이라 '후백제 견훤' 그대로다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
OPTS=["김부","신숭겸","장보고","최치원","김유신","설총"]
NOTE=("견훤은 왕호가 아니라 본명이라 인물 축에서는 이름만 쓴다. 같은 기준으로 백제 성왕·고구려 광개토대왕은 "
 "시호뿐이어서 왕조를 붙인 채로 둔다. 실시한 국왕 축의 견훤 카드 6장(완산주 도읍·공산 전투 승리 등)은 "
 "왕을 묻는 것이라 '후백제 견훤' 그대로다 (K 결정 2026-10-16).")
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
r=dict(c.execute("select * from cards where keyword='금산사 유폐 고려 귀부' and answer='후백제 견훤'").fetchone()); c.close()
v=master.values(r); v["정답"]="견훤"
print(f"  {r['keyword']} |{v['요구조건']}/{v['세부']}| 후백제 견훤 -> 견훤 | 오답 {OPTS}")
if not DRY:
    master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,"status":"확인 완료","note":NOTE,
      "settings":{"question":r["question"],"question_image":r["question"]}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
    with master.locked(W), master.connect(W) as db:
        db.execute('begin immediate')
        db.execute('delete from distractors where card_id=?',(r['card_id'],))
        for rank,o in enumerate(OPTS,1):
            db.execute('insert into distractors values(?,?,?,?,?)',(r['card_id'],"견훤",rank,o,'지정'))
        db.execute("update cards set pool_status='확인' where card_id=?",(r['card_id'],))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   (r['card_id'],at,master.dumps(dict(operation='gyeonhwon',at=at))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.commit()
    master.export_unlocked(W)
print("[적용]" if not DRY else "[미리보기]")
