# -*- coding: utf-8 -*-
"""requirements 표에 없던 조합 2종 때문에 질문 칸에 분류 이름이 그대로 들어간 20장을 고친다 (K 결정 2026-10-16).
   체결 조약/법령 + 헌법 19장: 조합을 등록하고 질문을 다시 쓴다.
   설명 + '-' 1장: 형제 카드와 같은 해당 제도/기구(제도) 로 옮긴다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
Q헌법="관련된 헌법·개헌은?"
Q제도="관련된 제도·정책은?"
DRY = "--apply" not in sys.argv
# 1) requirements 등록
if not DRY:
    with master.locked(W), master.connect(W) as db:
        db.execute('begin immediate')
        db.execute("insert or replace into requirements(req,sub,question) values(?,?,?)",
                   ('체결 조약/법령','헌법',Q헌법))
        db.commit()
    print("requirements 등록: 체결 조약/법령 / 헌법 ->",Q헌법)
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
def save(r,ch,q,note,status="확인 완료"):
    r=dict(r); v=master.values(r); v.update(ch)
    print(f"  {v['키워드'][:30]:32}|{v['요구조건']}/{v['세부']:6}|{v['정답'][:16]:18}| {q}")
    if DRY: return
    master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,"status":status,"note":note,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"]+[{"req":"체결 조약/법령","sub":"헌법"}],
      ns["TYPES"],ns["ACTS"])
print("## 체결 조약/법령 + 헌법 19장")
NOTE헌법=("요구조건 조합이 requirements 표에 없어 질문 칸에 분류 이름('체결 조약/법령')이 그대로 들어가 있었다. "
 "조합을 등록하고 질문을 '"+Q헌법+"' 로 다시 썼다. 카드 내용은 그대로다 (K 결정 2026-10-16).")
for r in c.execute("select * from cards where req='체결 조약/법령' and sub='헌법' order by keyword").fetchall():
    save(r,{},Q헌법,NOTE헌법)
print("## 설명 + '-' 1장")
for r in c.execute("select * from cards where req='설명' and sub='-' and excluded is null").fetchall():
    save(r,{"요구조건":"해당 제도/기구","세부":"제도","정답":"과거제"},Q제도,
     "질문 칸에 '설명' 이라는 분류 이름만 들어가 있었다. 형제 카드(식년시·알성시·증광시, 제술과·명경과·잡과·승과)가 "
     "모두 해당 제도/기구(제도) → 과거제 라 같은 칸으로 옮기고 정답도 과거제 로 맞췄다. "
     "'조선 과거제' 는 이 한 장만 쓰던 표기였다 (K 결정 2026-10-16).")
print("[적용]" if not DRY else "[미리보기]")
