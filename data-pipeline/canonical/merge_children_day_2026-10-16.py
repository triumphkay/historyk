# -*- coding: utf-8 -*-
"""어린이날 두 장을 '선포' 한 장으로 합친다 (K 결정 2026-10-16).
   묻는 것은 어린이날이 만들어진 시점이므로 선포(1922-05-01) 쪽으로 통일한다.
   선포 카드를 필수로 올리고, 제정 카드가 쥔 정답 출처(77-43)를 그 카드로 옮긴 뒤 제정 카드를 학습제외한다."""
import sqlite3,json,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master, review_store
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
Q="어린이날 선포: 어느 시기의 일인가?"
NOTE=("어린이날 제정(1923) 카드와 합쳤다. 묻는 것은 어린이날이 만들어진 시점이므로 "
 "선포(1922-05-01 방정환·김기전의 '어린이의 날' 선포) 한 장으로 통일한다. 시기는 문화통치기(1919~1931)다. "
 "제정 카드가 쥐고 있던 정답 출처 77-43 을 이 카드로 옮겼다 (K 결정 2026-10-16).")
WHY=("어린이날 선포 → 일제강점기 문화통치기 한 장으로 합쳤다. 묻는 것이 만들어진 시점이라 선포/제정을 나누지 않는다. "
 "이 카드가 쥐고 있던 정답 출처 77-43 은 남긴 카드로 옮겼다 (K 결정 2026-10-16).")
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
keep=dict(c.execute("select * from cards where keyword='어린이날' and act='선포'").fetchone())
drop=dict(c.execute("select * from cards where keyword='어린이날' and act='제정'").fetchone())
moving=[dict(r) for r in c.execute("select * from card_sources where card_id=?",(drop['card_id'],)).fetchall()]
print(f"  남길 카드 : 선포 -> {keep['answer']} | {keep['tier']} -> 필수 | 연월일 1922")
print(f"  옮길 출처 : {[(m['session'],m['qnum'],m['side']) for m in moving]}")
print(f"  학습제외  : 제정 -> {drop['answer']} | {drop['tier']}")
c.close()
if not DRY:
    v=master.values(keep); v.update({"연월일":"1922"})
    master.save(W,{"revision":master.revision(W),"card_id":keep["card_id"],"values":v,
      "status":"확인 완료","note":NOTE,
      "settings":{"question":Q,"question_image":Q,"tier":"필수"}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
    with master.locked(W), master.connect(W) as db:
        db.execute('begin immediate')
        for m in moving:
            db.execute('update card_sources set card_id=? where map_id=? and card_id=?',
                       (keep['card_id'],m['map_id'],drop['card_id']))
        at=time.strftime('%Y-%m-%dT%H:%M:%S')
        db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                   (keep['card_id'],at,master.dumps(dict(operation='merge_children_day',at=at,
                    moved_sources=[m['map_id'] for m in moving],from_card=drop['card_id']))))
        db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
        db.commit()
    v2=master.values(drop)
    master.save(W,{"revision":master.revision(W),"card_id":drop["card_id"],"values":v2,
      "status":"확인 완료","note":WHY,
      "settings":{"question":drop['question'],"question_image":drop['question_image'],"excluded":WHY}},
      ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("[적용]" if not DRY else "[미리보기]")
