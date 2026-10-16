# -*- coding: utf-8 -*-
"""'어느 나라의 일인가?' 가 문화유산·풍속·제도에도 붙는 문제를 고친다 (K 결정 2026-10-16).
   질문 틀이 (요구조건, 세부) 로만 정해져 카드 타입을 안 본다. 해당 국가 축만 손댄다.

   ㄴ(해당 시대 × 단체>기관)·ㄷ(선사 × 문화>유산) 은 건드리지 않는다 —
   실물을 열어 보니 ㄴ 은 키워드가 기관이 아니라 사건·정책이고(도끼 상소·남북 협상·3당 합당),
   ㄷ 은 유물과 생활상이 섞여 있어 '모습' 이 맞다. 처음 제안을 철회한다."""
import sqlite3,re,sys,os,time
from collections import Counter
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
#  타입 : 질문   (분류가 흔들리는 기관/제도 계열은 한 문구로 묶는다 — 문적원은 기관, 도병마사는 제도인데 둘 다 고려 관청이다)
Q={"문화>유산":"어느 나라의 문화유산인가?",
   "문화>풍속":"어느 나라의 풍속인가?",
   "단체>신분":"어느 나라의 신분·관직인가?",
   "장소>지역":"어느 나라의 지역인가?",
   "단체>기관":"어느 나라의 제도·기구인가?",
   "제도":"어느 나라의 제도·기구인가?",
   "제도>정책":"어느 나라의 제도·기구인가?",
   "제도>기구":"어느 나라의 제도·기구인가?",
   "제도>법령":"어느 나라의 제도·기구인가?"}
DRY = "--apply" not in sys.argv
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
tmpl={(r["req"],r["sub"]):r["question"] for r in db.execute("select * from requirements")}
BASE=tmpl[("해당 국가","-")]
plan=[];stat=Counter();left=Counter()
for c in db.execute("select * from cards where req='해당 국가' and excluded is null order by keyword").fetchall():
    if (c["question"] or "").strip()!=BASE.strip(): stat["손으로 쓴 질문 — 그대로"]+=1; continue
    ty=(c["type"] or "-")+(">"+c["type_sub"] if c["type_sub"] else "")
    q=Q.get(ty)
    if not q: left[ty]+=1; continue
    plan.append((dict(c),q,ty)); stat[ty]+=1
print("바꿀 카드",len(plan),"장")
for k,v in stat.most_common(): print(f"   {k:16} {v}")
print("그대로 두는 타입:",dict(left))
print()
for ty in Q:
    xs=[(c,q) for c,q,t in plan if t==ty]
    if not xs: continue
    print(f"-- {ty} ({len(xs)}장) → {Q[ty]}")
    for c,q in xs[:4]: print(f"      {c['keyword'][:28]:30}-> {c['answer']}")
if not DRY:
    db.close()
    src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
    for n in ("ACTS","REQUIREMENTS","TYPES"):
        ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
    _a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
    ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
    NOTE=("질문이 '어느 나라의 일인가?' 였다. 문화유산·풍속·신분·지역·제도에 '일' 은 맞지 않아 "
          "타입에 맞게 다시 썼다. 기관과 제도는 분류가 흔들려(문적원=기관 / 도병마사=제도, 둘 다 고려 관청) "
          "한 문구로 묶었다. 카드 내용은 그대로다 (K 결정 2026-10-16).")
    for c,q,ty in plan:
        master.save(W,{"revision":master.revision(W),"card_id":c["card_id"],"values":master.values(c),
          "status":"확인 완료" if c["tier"]=="참고" else "재검토","note":NOTE,
          "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("[적용]" if not DRY else "[미리보기]")
