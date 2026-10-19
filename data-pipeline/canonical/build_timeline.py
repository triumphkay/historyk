# -*- coding: utf-8 -*-
"""시대·국가 연표표를 만든다 (2026-10-16). 왕대 순서표의 시대·국가판이다.
   오답을 '연표에서 가까운 시기'로 뽑는 데 쓴다. 연도는 시작 시점 기준이고 정확한 사료 연대가 아니라
   가까운 순서를 정하기 위한 눈금이다."""
import json,sqlite3,os,sys
from collections import Counter
P=os.path.expanduser("~/mnt/historyk/data-pipeline")
ERAS=[("신라 상대",-57),("신라 중대",654),("통일신라",676),("발해",698),("신라 하대",780),("후백제",900),
 ("고려 전기",918),("고려 무신집권기",1170),("고려 원간섭기",1270),("고려 후기",1270),("고려 말",1351),
 ("조선 전기",1392),("조선 후기",1592),("조선 세도정치기",1800),("조선 흥선대원군 섭정기",1863),
 ("조선 개항기",1876),("대한제국",1897),("일제강점기",1910),("일제강점기 무단통치기",1910),
 ("일제강점기 문화통치기",1919),("일제강점기 민족말살기",1931),("미군정기",1945),("대한민국",1948),
 ("대한민국 이승만 정부",1948),("대한민국 허정 과도 정부",1960),("대한민국 장면 내각 정부",1960),
 ("대한민국 제2공화국",1960),("대한민국 박정희 군정 정부",1961),("대한민국 박정희 정부",1963),
 ("대한민국 최규하 정부",1979),("대한민국 전두환 정부",1980),("대한민국 노태우 정부",1988),
 ("대한민국 김영삼 정부",1993),("대한민국 김대중 정부",1998),("대한민국 노무현 정부",2003),
 ("대한민국 이명박 정부",2008),("대한민국 박근혜 정부",2013),("대한민국 문재인 정부",2017),("대한민국 윤석열 정부",2022)]
STATES=[("고조선",-2333),("부여",-200),("삼한",-100),("옥저",-50),("동예",-50),("신라",-57),("고구려",-37),
 ("백제",-18),("가야",42),("금관가야",42),("대가야",400),("당나라",618),("통일신라",676),("발해",698),
 ("후백제",900),("고려",918),("조선",1392),("청나라",1636),("대한제국",1897),("일제강점기",1910),("대한민국",1948)]
# 같은 것을 가리키는 짝 — 서로 오답이 되면 안 된다
SAME=[("대한민국 장면 내각 정부","대한민국 제2공화국"),("고려 원간섭기","고려 후기")]
db=sqlite3.connect(f"file:{P}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
use=Counter(); must=Counter()
for r in db.execute("select answer,tier from cards where excluded is null"):
    for a in r["answer"].split("·"):
        use[a.strip()]+=1
        if r["tier"]=="필수": must[a.strip()]+=1
def rows(pairs):
    return [{"label":l,"year":y,"cards":use.get(l,0),"must":must.get(l,0)} for l,y in pairs]
out={"generated":"2026-10-16",
 "note":"오답을 연표에서 가까운 시기로 뽑는 데 쓴다. 연도는 가까운 순서를 정하기 위한 눈금이다.",
 "eras":rows(ERAS),"states":rows(STATES),
 "same":[{"a":a,"b":b} for a,b in SAME],"unmatched":{"eras":[],"states":[]}}
# 데이터에 있는데 표에 없는 라벨 — 빠뜨린 게 있으면 여기 뜬다
for key,sub,pairs in (("eras",("시대","정부","정부·날짜"),ERAS),("states",("-",),STATES)):
    req="해당 시대" if key=="eras" else "해당 국가"
    seen={l for l,_ in pairs}; miss=Counter()
    q=("select c.answer,d.option from cards c left join distractors d on d.card_id=c.card_id "
       "where c.req=? and c.sub in (%s) and c.excluded is null")%(",".join("?"*len(sub)))
    for r in db.execute(q,(req,)+sub):
        for v in [x.strip() for x in (r["answer"] or "").split("·")]+([r["option"]] if r["option"] else []):
            if v and v not in seen: miss[v]+=1
    out["unmatched"][key]=[{"label":k,"n":v} for k,v in miss.most_common()]
print(json.dumps(out,ensure_ascii=False,indent=1))
