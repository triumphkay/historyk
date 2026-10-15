# -*- coding: utf-8 -*-
"""'실시한 국왕' 35장을 '해당 시대(왕)' 로 옮긴다 (K 결정 2026-10-15).

   왕이 직접 시행한 것(12목 설치·균역법)과 그 왕 때 일어난 것(임진왜란·동명왕편)이
   '실시한 국왕' 한 칸에 섞여 있었다. 10-12 검토가 이 35장을 지적했다.
   기록·시설은 행위 칸을 채우고(동명왕편 저술·만동묘 건립), 사건은 키워드가 이미 사건이라 비운다.
   질문은 '언제 일어난 일인가' 로 바꾼다. 위화부는 정답도 진평왕으로 고친다 (K 확인).
"""
import sqlite3,re,sys,os,json
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}|{"작성","간행","저술"}); _a.close()
PLAN=json.load(open(os.path.expanduser("~/hk/plan35.json")))
ANS={"위화부":"신라 진평왕"}                     # K 확인: 위화부 설치는 진평왕 (법흥왕 아님)
Q={"고국원왕 전사":"고국원왕이 전사한 평양성 공격 당시 백제의 왕은?"}
DRY = "--apply" not in sys.argv
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
n=0
for p in PLAN:
    r=dict(c.execute("select * from cards where card_id=?",(p["card_id"],)).fetchone())
    v=master.values(r)
    v["행위"]=p["act"]; v["요구조건"]="해당 시대"; v["세부"]="왕"
    v["정답"]=ANS.get(r["keyword"], v["정답"])
    q=Q.get(r["keyword"]) or (f"{r['keyword']} {p['act']}: 어느 왕 때의 일인가?" if p["act"]
                              else f"{r['keyword']}: 어느 왕 때의 일인가?")
    print(f"  {r['keyword'][:24]:26}| 행위 {p['act'] or '-':4}| {r['req']} -> 해당 시대/왕 | 정답 {v['정답']}")
    print(f"     질문 -> {q}")
    n+=1
    if DRY: continue
    master.save(W,{"revision":master.revision(W),"card_id":r["card_id"],"values":v,"status":"재검토",
      "note":"10-12 검토 지적: 이 왕이 직접 시행한 것이 아니라 그 왕 때 일어난 일이다. "
             "묻는 일은 행위 칸으로 옮기고 요구조건을 해당 시대(왕) 로 바꿔 '언제 일어난 일인가' 를 묻는다 (K 결정 2026-10-15)."
             + (" 정답도 진평왕으로 고쳤다 (K 확인)." if r["keyword"] in ANS else ""),
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print(("[적용] " if not DRY else "[미리보기] ")+f"{n}장")
