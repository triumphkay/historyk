# -*- coding: utf-8 -*-
"""행위가 있는 카드의 질문을 서술형으로 바꾼다 (K 결정 2026-10-16).
   전에는 '이 일을 한 왕은?' 이라 무슨 일인지 카드에 안 나왔다 (과거제 도입/폐지가 같은 질문이었다).
   손으로 쓴 질문이 틀보다 나은 34장은 건드리지 않는다."""
import sqlite3,re,sys,os,time
from collections import Counter
W=os.path.expanduser(sys.argv[1]); P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,W+"/canonical"); import store as master
ACT_T={"설치","제정","시행","설립","편찬","체결","폐지","창설","실시","주조","도입","구성","창간",
       "개편","창립","처음 설치","파견","정비","지원","완성·반포","반포","축조","편성","지급",
       "발표","저술","조직","재실시","집필","전개","선포","저격","비준","결성","혁파","반포"}
ACT_I={"출범","해소"}          # 자동사 — '~이/가 …한'
ASK={("실시한 국왕","-"):"왕은?",("해당 시대","왕"):"왕은?",("해당 시대","정부"):"정부는?",
     ("해당 시대","시대"):"시기는?",("해당 시대","왕·연도"):"왕과 연도는?",
     ("해당 시대","정부·날짜"):"정부와 날짜는?",("주도/관련 인물","-"):"인물은?",
     ("해당 제도/기구","기구"):"기구는?",("관련 지역/장소","-"):"지역·장소는?",
     ("촉발/관련 사건","전개"):"사건은?",("촉발/관련 사건","원인"):"일은?",
     ("소속 단체/부대","단체"):"단체는?",("소속 단체/부대","부대"):"부대·군대는?",
     ("해당 제도/기구","개혁"):"개혁은?"}
# 틀로 만들면 어색해서 손으로 적는 것 (K 확인 2026-10-16)
HAND={("22담로","왕족 파견"):"22담로에 왕족을 파견한 왕은?",
      ("노벨 평화상","수상"):"노벨 평화상 수상은 어느 정부 때인가?",
      ("제사","폐지"):"신주를 불사르고 제사를 폐지하여 일어난 사건은?",
      ("남경","승격"):"남경으로 승격한 왕은?",
      ("독립 협회","결성"):"독립 협회 결성의 계기가 된 일은?"}
def josa(w,a,b):
    """받침이 있으면 a, 없으면 b. 영문·숫자로 끝나면 받침 없음으로 본다 (FTA → 를)."""
    if not w: return a
    ch=w[-1]
    if not ('가'<=ch<='힣'): return b
    return a if (ord(ch)-0xAC00)%28 else b
def make(kw,act,req,sub):
    if (kw,act) in HAND: return HAND[(kw,act)]
    tail=ASK.get((req,sub))
    if not tail: return None
    if act in ACT_T: return f"{kw}{josa(kw,'을','를')} {act}한 {tail}"
    if act in ACT_I: return f"{kw}{josa(kw,'이','가')} {act}한 {tail}"
    return None
DRY = "--apply" not in sys.argv
db=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
tmpl={(r["req"],r["sub"]):r["question"] for r in db.execute("select * from requirements")}
plan=[];skip=0;nomake=Counter()
for c in db.execute("select * from cards where excluded is null and act is not null and act<>'' order by req,sub,keyword").fetchall():
    t=tmpl.get((c["req"],c["sub"]))
    if not (t and (c["question"] or "").strip()==t.strip()): skip+=1; continue
    q=make(c["keyword"],c["act"],c["req"],c["sub"])
    if not q: nomake[(c["req"],c["sub"],c["act"])]+=1; continue
    plan.append((dict(c),q))
print(f"바꿀 카드 {len(plan)}장 | 손으로 쓴 질문이라 그대로 두는 것 {skip}장 | 문구를 못 만든 것 {sum(nomake.values())} {dict(nomake) if nomake else ''}")
print()
for c,q in plan:
    print(f"   [{c['tier']}] {c['keyword'][:22]:24}+{c['act']:8} → {q}")
if not DRY:
    db.close()
    src=open(P+"/review-web/server.py",encoding="utf-8").read(); ns={}
    for n in ("ACTS","REQUIREMENTS","TYPES"):
        ns[n]=eval(re.search(rf"^{n}\s*=\s*(\[.*?\])\s*(?:#.*)?$",src,re.S|re.M).group(1))
    _a=sqlite3.connect(f"file:{W}/canonical/cards.sqlite3?mode=ro",uri=True)
    ns["ACTS"]=sorted(set(ns["ACTS"])|{x[0] for x in _a.execute("select distinct coalesce(act,'') from cards")}); _a.close()
    NOTE=("질문이 요구조건 틀 그대로라 행위가 사라져 있었다 ('이 일을 한 왕은?'). "
          "무슨 일인지 질문에 드러나게 서술형으로 바꿨다. 카드 내용은 그대로다 (K 결정 2026-10-16).")
    for c,q in plan:
        v=master.values(c)
        master.save(W,{"revision":master.revision(W),"card_id":c["card_id"],"values":v,
          "status":"확인 완료" if c["tier"]=="참고" else "재검토","note":NOTE,
          "settings":{"question":q,"question_image":q}},ns["REQUIREMENTS"],ns["TYPES"],ns["ACTS"])
print("[적용]" if DRY is False else "[미리보기]")
