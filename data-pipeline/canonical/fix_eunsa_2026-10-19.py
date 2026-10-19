# -*- coding: utf-8 -*-
"""은사의 날 → 대한민국 박정희 정부 (1963, K 확인 2026-10-19).
   시대 축의 '대한민국' 으로 두었던 것을 정부까지 못박는다.
   이로써 시대 축에 '대한민국' 을 쓰는 카드가 없어지므로 연표표의 대한민국(1948) 눈금도 뺀다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
Q="은사의 날이 생긴 것은 어느 정부 때인가?"
NOTE=("1963년 '은사의 날' 로 이름이 붙었다 — 대한민국 박정희 정부 (K 확인 2026-10-19). "
      "원문 77회 43번은 '일제강점기 기념일인가' 까지만 묻지만, 정부가 확정되었으므로 "
      "시대 축의 '대한민국' 에서 '대한민국 박정희 정부' 로 못박고 세부도 시대 → 정부 로 맞췄다.")
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
r=dict(c.execute("select * from cards where keyword='은사의 날' and excluded is null").fetchone()); c.close()
v=master.values(r); v.update({"세부":"정부","정답":"대한민국 박정희 정부"})
print(f"{r['keyword']} | {r['req']}/{r['sub']} → {r['answer']}\n   {r['question']}")
print(f"=> {v['요구조건']}/{v['세부']} → {v['정답']}\n   {Q}")
if DRY: print("[미리보기]"); raise SystemExit
master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,
  "status":"확인 완료","note":NOTE,"settings":{"question":Q,"question_image":Q}},
  ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("[적용]")
