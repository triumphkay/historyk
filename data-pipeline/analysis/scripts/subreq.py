# -*- coding: utf-8 -*-
"""요구조건 아래에 '세부' 칸을 붙인다. 기존 '표준 요구조건' 은 손대지 않는다.
   (세부를 무시하면 언제든 12종 체계로 돌아간다)

   해당 시대/국가 > 선사 · 나라 · 시대 · 왕 · 정부     정답의 모양으로
                  -> 마지막에 '해당 국가'(나라) 와 '해당 시대'(선사·시대·왕·정부) 로 가른다
   촉발/관련 사건 > 원인 · 결과 · 전개 · 관련        정답이 키워드에 대해 갖는 관계
                     원인=정답이 키워드의 원인 · 결과=정답이 키워드의 결과
                     전개=정답이 키워드를 품는 상위 사건 · 관련=그 밖
   해당 제도/기구 > 제도 · 기구 · 개혁 · 개념        정답의 모양으로
                     개념 = 제도도 기구도 아닌 주제·개념을 가리키는 답 (천문·군사 무기 …). req_hand.json 으로만 준다
   문화유산/양식  > 유산 · 기록                      정답의 타입·모양으로
   체결 조약/법령 > 조약 · 헌법 · 법령               정답의 모양으로 (헌법 = 제헌 헌법과 1~9차 개헌)
   소속 단체/부대 > 단체 · 부대                      정답의 모양으로
   신분/사회      > 신분 · 풍속                      정답의 모양으로
   나머지 다섯은 쪼개지 않는다.
   사람이 정한 세부는 analysis/req_hand.json (키워드|요구조건|정답 -> 세부) 에 두고 최우선으로 쓴다."""
import csv, json, os, re, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import STATES, SPAN
B = os.path.expanduser("~/hk"); S = list(range(57, 78))
D = os.path.expanduser("~/mnt/historyk/data-pipeline")
HP = f"{D}/analysis/req_hand.json"
HAND = json.load(open(HP, encoding="utf-8")) if os.path.exists(HP) else {}

# 원문: 매핑 ID -> 그 힌트가 나온 문장 (선택지 또는 지문 전체)
TXT = {}
for s in S:
    for q in json.load(open(f"{D}/sources/original/{s}.json", encoding="utf-8")):
        TXT[(s, q["number"], 0)] = " ".join(q.get("passage-origin") or []) + " " + q.get("question", "")
        for i, o in enumerate(q.get("options") or [], 1): TXT[(s, q["number"], i)] = o

PREHIST = {"구석기", "신석기", "청동기", "철기"}
def first(a):
    xs = a.split("·")
    return xs[0] if len(xs) > 1 and all(len(x) >= 2 for x in xs) else a
def is_ruler(a):
    t = a.split()
    if not t or t[0] not in STATES: return False
    return any((t[0], " ".join(t[i:])) in SPAN for i in range(1, len(t)))

def era(a):
    a = first(a)
    if a in PREHIST: return "선사"
    if re.search(r"(정부|군정기|내각)$", a): return "정부"
    if a.split()[0] in ("일제강점기",): return "시대"
    if is_ruler(a): return "왕"
    if a in STATES or re.search(r"가야$", a): return "나라"
    if a.split()[0] in STATES: return "시대"
    return ""
def inst(a):
    a = first(a)
    if re.search(r"(개혁|개화 정책|경장|유신)$", a): return "개혁"
    if re.search(r"(청|감|부|원|서|창|도감|아문|국|소|관|사|성|대|각|청사|회의|위원회|기무처)$", a): return "기구"
    return "제도"
# 이름 모양으로 기록·유산을 가른다 — 타입을 모를 때만 쓴다.
#   '수덕사 대웅전'(殿)·'당백전'(錢) 처럼 '전' 으로 끝나는 건물·화폐가 기록으로 잡히던 문제를
#   건물·물건 꼬리를 먼저 보게 해서 막는다.
RELIC = re.compile(r"(전$|당$|각$|루$|정$|궁$|문$|탑$|비$|상$|총$|릉$|분$|성$|대$|단$|사$|암$|관$|원$"
                   r"|토기|청자|백자|자기|항아리|병$|호$|그릇|검$|거울|관$|불$|종$|경판|활자|"
                   r"유적|고분|도성|산성|석수|깃발|화$|도$|첩$)")
BOOK  = re.compile(r"(사기|유사|사략|통감|실록|의궤|보감|요람|사$|고$|지$|집$|론$|서$|기$|경$|편$"
                   r"|요절|대장경|다라니경|신문|주보|일보|록$|도설|방$|법$)")
def heritage(a, top):
    if top == "문화>기록": return "기록"
    if top == "문화>유산": return "유산"
    if top == "문화>풍속": return "유산"            # 춤·놀이는 쪼개지 않는다 (타입이 풍속으로 남는다)
    a0 = first(a)
    if BOOK.search(a0) and not RELIC.search(a0): return "기록"
    if RELIC.search(a0): return "유산"
    if BOOK.search(a0): return "기록"
    return "유산"
def law(a):
    a = first(a)
    if re.search(r"(조약|협약|장정|늑약|협정|조규|밀약|약조|합의서|성명|선언)$", a): return "조약"
    if re.search(r"(개헌|헌법)$", a): return "헌법"
    if re.search(r"(법|령|법전|대전|조칙|칙령)$", a): return "법령"
    return ""
def troop(a):
    a = first(a)
    if re.search(r"(군|군단|의병|부대|정서|별초|반|대|사단|창의군)$", a) and not re.search(r"(회|단|당|협회)$", a):
        return "부대"
    return "단체"
def status(a):
    if re.search(r"(날|석|절|동지|단오|한식|추석|설|삼짇날|유두|백중|대보름|풍속|놀이)$", first(a)): return "풍속"
    return "신분"
CAUSE_KW  = re.compile(r"(배경|원인|계기|발단)$")
RESULT_KW = re.compile(r"결과$")
CAUSE_TX  = re.compile(r"(계기|배경|원인|발단|구실|빌미)(가|이)\s*되|결과를 (가져왔|낳았|초래)|초래하였|이어졌|원인을 제공")
RESULT_TX = re.compile(r"(을|를) 배경으로|의 결과(로|,)|의 영향으로|이후 |에 따라 ")
def cause(kw, ids):
    if CAUSE_KW.search(kw): return "원인"
    if RESULT_KW.search(kw): return "결과"
    return "관련"      # 선택지 문장으로 방향을 판정하면 자주 뒤집힌다 — 사람이 정한 것(req_hand.json)만 믿는다
    c = collections.Counter()
    for m in ids:
        t = TXT.get((int(m[:2]), int(m[2:4]), int(m[4])), "")
        if int(m[4]) == 0: continue                     # 지문 전체는 방향을 알 수 없다
        if CAUSE_TX.search(t): c["원인"] += 1
        elif RESULT_TX.search(t): c["결과"] += 1
    return c.most_common(1)[0][0] if c else "관련"

files = {(s, w): list(csv.DictReader(open(f"{B}/{s}{w}.csv", encoding="utf-8-sig"))) for s in S for w in ("", "_오답")}
allr = [r for v in files.values() for r in v]
TOPT = {r["고유 키워드"]: r["키워드 타입"] for r in allr}
# 답으로만 쓰이는 이름(고려사·독립신문처럼 키워드가 아닌 것)은 위 표에 없다.
# types_hand.json 은 손으로 정한 타입표이므로 이름 그대로 가져와 보탠다 — 이름 규칙보다 먼저 쓴다.
_tj = os.path.expanduser("~/mnt/historyk/data-pipeline/analysis/types_hand.json")
if os.path.exists(_tj):
    import re as _re
    for _k, _v in json.load(open(_tj, encoding="utf-8")).items():
        TOPT.setdefault(_k, _re.sub(r"\s*>\s*", ">", _v.strip()))
def decide(r):
    req, ans, kw = r["표준 요구조건"], r["정답"], r["고유 키워드"]
    h = HAND.get(f"{kw}|{req}|{ans}")
    if not h and req == "해당 시대/국가":          # 손수정 파일은 가른 뒤 이름으로 적혀 있다
        h = HAND.get(f"{kw}|해당 국가|{ans}") or HAND.get(f"{kw}|해당 시대|{ans}")
        if h == "-": h = "나라"
    if h: return h
    if req == "해당 시대/국가": return era(ans)
    if req == "촉발/관련 사건": return cause(kw, [r["매핑 ID"]])
    if req == "해당 제도/기구": return inst(ans)
    if req == "문화유산/양식": return heritage(ans, TOPT.get(ans) or TOPT.get(first(ans), ""))
    if req == "체결 조약/법령": return law(ans)
    if req == "소속 단체/부대": return troop(ans)
    if req == "신분/사회": return status(ans)
    return "-"                                          # 쪼개지 않는 요구조건
# 파이프라인 안에서는 '해당 시대/국가' 한 이름으로 다루다가, 세부를 정한 뒤 여기서 둘로 가른다.
#   해당 국가 — 나라를 묻는 것 (세부 없음)        "어느 나라의 일인가?"
#   해당 시대 — 시기를 묻는 것 (시대·왕·정부·선사) "어느 시기/어느 왕 때/어느 정부 때/어느 시대의 모습인가?"
# 묻는 것이 '어디' 와 '언제' 로 다르고, 오답 보기도 서로 섞이면 안 된다 (K 결정 2026-09-23)
def split(req, sub):
    if req != "해당 시대/국가": return req, sub
    return ("해당 국가", "-") if sub == "나라" else ("해당 시대", sub)
cnt = collections.defaultdict(collections.Counter)
for r in allr:
    r["세부"] = decide(r)
    r["표준 요구조건"], r["세부"] = split(r["표준 요구조건"], r["세부"])
    cnt[r["표준 요구조건"]][r["세부"] or "(미정)"] += 1
for (s, w), rs in files.items():
    fn = [k for k in rs[0].keys() if k != "세부"]
    fn.insert(fn.index("표준 요구조건") + 1, "세부")
    with open(f"{B}/{s}{w}.csv", "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=fn); wr.writeheader(); [wr.writerow(r) for r in rs]
print("세부 요구조건")
for req, c in sorted(cnt.items(), key=lambda x: -sum(x[1].values())):
    if list(c) == ["-"]: continue
    print(f"   {req:12s} " + " · ".join(f"{k} {v}" for k, v in c.most_common()))
