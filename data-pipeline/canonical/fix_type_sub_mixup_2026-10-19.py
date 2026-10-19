# -*- coding: utf-8 -*-
"""내가 2·3차 묶음에서 낸 버그를 고친다 (2026-10-19).

   store.values() 의 '타입' 은 '문화>유산' 처럼 한 문자열이고, '세부' 는 **요구조건**의 세부다.
   2·3차 스크립트에서 v["타입"]=ty[0]; v["세부"]=ty[1] 로 써서
     · 타입의 세부가 날아가고 ('문화>유산' → '문화')
     · 요구조건의 세부가 타입 세부로 덮였다 ('해당 국가/-' → '해당 국가/유산')
   카드 12장이 그렇게 됐다. 질문은 카드마다 따로 저장돼 있어 겉으로는 안 보였지만,
   요구조건 조합이 requirements 표에 없는 값이라 다음 일괄 생성에서 분류 이름이 질문에
   끼어들게 된다 (2026-10-15 에 고친 바로 그 증상).
   새로 만든 analysis/scripts/check_axis.py 가 이걸 잡아냈다.

   '최시형 교주 승계 → 조선 철종' 도 같이 고친다 — 정답이 왕 이름인데 세부가 '시대' 였다."""
import sqlite3,re,sys,os,time
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
DRY = "--apply" not in sys.argv
src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
for n in ("ACTS","REQUIREMENTS","TYPES"):
    ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
_a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
NOTE=("2·3차 묶음 스크립트가 '타입' 과 요구조건의 '세부' 를 섞어 써서 타입의 세부가 날아가고 "
      "요구조건의 세부가 타입 세부로 덮여 있었다. 둘 다 제자리로 돌렸다. 질문·정답·보기는 그대로다 "
      "(2026-10-19, check_axis.py 가 잡아냈다).")
NOTE2=("정답이 왕 이름(조선 철종)인데 세부가 '시대' 여서 질문이 '어느 시기의 일인가?' 로 나왔다. "
       "세부를 '왕' 으로 맞추고 질문도 '어느 왕 때의 일인가?' 로 고쳤다 "
       "(2026-10-19, check_axis.py 가 잡아냈다).")
#  키워드 : (타입, 세부, 질문 바꿀 것 or None, 메모)
FIX={
 "도끼 상소":            ("사건",   "왕",  None,NOTE),
 "남북 협상":            ("사건",   "정부",None,NOTE),
 "3당 합당":             ("사건",   "정부",None,NOTE),
 "강제 동원":            ("사건",   "시대",None,NOTE),
 "천마총 금관":           ("문화>유산","-", None,NOTE),
 "천군":                ("단체>신분","-", None,NOTE),
 "상·대부·장군":          ("단체>신분","-", None,NOTE),
 "특수 행정 구역 소":       ("제도>정책","-", None,NOTE),
 "정효 공주 묘지(墓誌)":    ("문화>유산","-", None,NOTE),
 "부석사 무량수전":        ("문화>유산","-", None,NOTE),
 "해동성국":             ("설명",   "-", None,NOTE),
 "서시·남시":            ("설명",   "-", None,NOTE),
 "황제국 표방·외왕내제":     ("설명",   "-", None,NOTE),
 "최시형 교주 승계":       (None,    "왕", "최시형 교주 승계는 어느 왕 때의 일인가?",NOTE2),
}
c=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); c.row_factory=sqlite3.Row
plan=[]
for kw,(ty,sub,nq,note) in FIX.items():
    r=c.execute("select * from cards where keyword=? and excluded is null",(kw,)).fetchone()
    if not r: print("   ! 없음",kw); continue
    r=dict(r); v=master.values(r); before=f"{v['타입']} | {v['요구조건']}/{v['세부']}"
    if ty: v["타입"]=ty
    v["세부"]=sub
    q=nq or r["question"]
    print(f"   {kw[:22]:24} {before:34} => {v['타입']} | {v['요구조건']}/{v['세부']}")
    if nq: print(f"{'':26} Q: {r['question']}\n{'':26} => {q}")
    plan.append((r["card_id"],v,q,note))
c.close()
if DRY: print("\n[미리보기]"); raise SystemExit
for cid,v,q,note in plan:
    master.save(W,{"revision":master.revision(W),"card_id":cid,"values":v,"status":"확인 완료","note":note,
      "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("[적용]")
