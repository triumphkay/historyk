# -*- coding: utf-8 -*-
"""문화유산 종류 묶음표 (2026-10-16). 불상 카드에 탑·궁궐이 보기로 나오면 답이 뻔하다.
   오답을 같은 종류 안에서 뽑기 위해 값을 종류별로 가른다.
   이름만으로 갈리지 않는 것은 EXACT 에 손으로 적는다."""
import sqlite3,re,json,sys,os
from collections import Counter,defaultdict
P=os.path.expanduser("~/mnt/historyk/data-pipeline")
sys.path.insert(0,P+"/canonical"); from answer_parts import parts
EXACT={
 "왕궁리 오층석탑 사리장엄구 금동여래입상":"불상","석굴암 본존불":"불상","이불병좌상":"불상",
 "진묘수":"공예·유물","무령왕릉 석수":"공예·유물","천마도":"공예·유물","칠지도":"공예·유물",
 "판갑옷":"공예·유물","농경문 청동기":"공예·유물","금동 대향로":"공예·유물","산수무늬벽돌":"공예·유물",
 "어재연 장군 깃발":"공예·유물","지산동 32호분 출토 금동관":"공예·유물","코끼리 모양 제기":"공예·유물",
 "청동은입사 포류수금문 정병":"공예·유물","나전 국화 넝쿨무늬 합":"공예·유물",
 "호우총 청동그릇":"공예·유물","호우총 청동 그릇 바닥면":"공예·유물",
 "명도전":"화폐","당백전":"화폐","백동화":"화폐","상평통보":"화폐","해동통보":"화폐",
 "갑인자":"책·기록","계미자":"책·기록","시무 28조":"책·기록","유교구신론":"책·기록",
 "무구정광대다라니경":"책·기록","직지심체요절":"책·기록","초조대장경":"책·기록","팔만대장경":"책·기록",
 "조선왕조실록":"책·기록","조선왕조의궤":"책·기록","동의보감":"책·기록","무예도보통지":"책·기록",
 "주심포":"건축·궁궐","청동기토기":"토기·도자기","상감 청자":"토기·도자기","청화 백자":"토기·도자기",
 "백자":"토기·도자기","청자":"토기·도자기","분청사기":"토기·도자기",
 "중성리 신라비":"유적·비석","암사동 유적":"유적·비석","왕궁리 유적":"유적·비석",
 "국립서울현충원":"유적·비석","절두산 순교 성지":"유적·비석","남연군 묘":"유적·비석",
 "능산리 고분군":"유적·비석","무령왕릉":"유적·비석",
 "종묘":"건축·궁궐","사직단":"건축·궁궐","환구단":"건축·궁궐","한양도성":"건축·궁궐","수원 화성":"건축·궁궐",
 "벼타작":"그림·글씨","파적도":"그림·글씨","월하정인":"그림·글씨","세한도":"그림·글씨",
 "금강내산":"그림·글씨","수월관음도":"그림·글씨",
}
RULES=[  # (정규식, 종류) — 위에서부터 먼저 맞는 것
 (r"(여래|보살|불상|마애|이불입상|미륵.*입상|삼존상|본존)","불상"),
 (r"(석탑|목탑|전탑|수마노탑|선사탑|다보탑|영광탑)$|석탑|탑$","탑"),
 # 2026-10-16: 책·기록을 건축보다 먼저 본다. 전에는 절(寺)을 잡으려던 '사$' 가
 # 고려사·삼국유사·조선상고사 의 史 까지 잡아 궁궐로 보냈다.
 # 2026-10-16: 분청사기의 "사기" 가 삼국사기 규칙에 걸려 책으로 갔다. 도자기를 먼저 본다.
 (r"(토기|자기|청자|백자|항아리|주전자|매병|연적|향로|뿔잔)","토기·도자기"),
 (r"(사기|유사|통감|강목|실록|의궤|대장경|요절|다라니경|북학의|상고사|동명왕편|고승전|운기|고려사|발해고)","책·기록"),
 (r"(궁$|궁 |궁궐|대웅전|극락전|도성|화성|법주사|봉정사|부석사|해인사|정관헌|주합루|향원정)","건축·궁궐"),
 (r"(성$|토성|산성|유적|고분군|묘$|비$|능$|성지)","유적·비석"),
 (r"(도$|도정?$|그림|화$|첩$|야연도)","그림·글씨"),
 (r"(신문|신보|순보|주보|일보|만세보)","신문"),
 (r"^(설날|정월 대보름|삼짇날|단오|유두|칠석|백중|추석|동지)$","세시풍속"),
 (r"(탈춤|탈놀이|판소리|제례악|영산재|처용무)","무형유산"),
]
db=sqlite3.connect(f"file:{P}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
G=[("문화유산 명칭","-"),("문화유산/양식","유산"),("문화유산/양식","기록"),("문화유산/양식","양식")]
vals=Counter()
for req,sub in G:
    for r in db.execute("select answer,tier from cards where req=? and sub=? and excluded is null",(req,sub)):
        for a in parts(r["answer"],P): vals[a]+=1
    for r in db.execute('''select d.option from cards c join distractors d on d.card_id=c.card_id
     where c.req=? and c.sub=? and c.excluded is null and d.source not like '자동 후보%' ''',(req,sub)):
        vals[r["option"]]+=1
def kind(v):
    if v in EXACT: return EXACT[v]
    for pat,k in RULES:
        if re.search(pat,v): return k
    return None
by=defaultdict(list); unknown=[]
for v in sorted(vals):
    k=kind(v)
    (by[k] if k else unknown).append(v)
out={"generated":"2026-10-16",
 "note":"오답을 같은 종류 안에서 뽑기 위한 묶음표. 불상 카드에 탑·궁궐이 나오면 답이 뻔하다.",
 "kinds":{k:sorted(v) for k,v in sorted(by.items())},"unknown":unknown}
json.dump(out,open(os.path.expanduser("~/hk/w27/heritage.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
for k in sorted(by):
    print(f"[{k}] {len(by[k])}개")
    print("   "+" · ".join(sorted(by[k])))
print()
print("분류 못 한 것:",len(unknown))
print("  "+" · ".join(unknown))
