# -*- coding: utf-8 -*-
"""학습 대상(필수) 카드의 '요구조건' 이 정답과 맞는지 전수 검사한다.
   요구조건은 "무엇을 묻는가" 이므로 정답의 종류가 거기에 맞아야 한다.
   판정 근거 두 가지를 같이 쓴다.
     ① 그 답이 다른 카드에서 키워드로 쓰였을 때의 타입 (가장 믿을 만함)
     ② 이름 모양 (왕·나라·조약·기구 …)  — 타입을 모를 때
   결과: analysis/REQ_AUDIT.csv"""
import csv, json, os, re, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
import quiz as Q
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
rows = []
for n, deck in (("all.csv", "정답덱"), ("all_wrong.csv", "오답풀")):
    for r in csv.DictReader(open(f"{B}/sources/original/{n}", encoding="utf-8-sig")):
        r["_덱"] = deck; rows.append(r)
# 참고 카드도 검사한다 — 지금은 문제로 안 내지만 데이터 오류는 그대로 남고, 나중에 등급이 바뀔 수 있다 (2026-10-02)
ONLY = os.environ.get("REQAUDIT_SCOPE", "all") == "must"
live = [r for r in rows if not r.get("학습제외") and (not ONLY or (r.get("학습등급") or "필수") == "필수")]
_k = set(); _u = []
for r in live:                                   # 정답덱·오답풀에 같은 카드가 있으면 한 장으로
    k3 = (r["키워드"], r["요구조건"], r["정답"])
    if k3 in _k: continue
    _k.add(k3); _u.append(r)
live = _u
TOP = {}
for r in rows:
    t = r["타입"]
    if t and t != "미분류": TOP.setdefault(r["키워드"], t.split(">")[0])
SUB = {}
for r in rows:
    if r["타입"] and ">" in r["타입"]: SUB.setdefault(r["키워드"], r["타입"])
# 요구조건 -> (정답 타입 대분류 허용, 허용 세부)
EXPECT = {
 "해당 국가":      ({"시대", "단체"},        {"-"}),
 "해당 시대":      ({"시대", "단체", "개혁"}, {"선사", "시대", "왕", "정부"}),
 "실시한 국왕":    ({"시대", "인물"},        {"-"}),
 "주도/관련 인물": ({"인물"},                {"-"}),
 "촉발/관련 사건": ({"사건", "개혁"},        {"원인", "결과", "전개", "관련"}),
 "해당 제도/기구": ({"제도", "단체", "개혁", "문화"}, {"제도", "기구", "개혁", "개념"}),
 "소속 단체/부대": ({"단체"},                {"단체", "부대"}),
 "문화유산/양식":  ({"문화"},                {"유산", "기록"}),
 "체결 조약/법령": ({"제도"},                {"조약", "헌법", "법령"}),
 "관련 지역/장소": ({"장소", "문화"},        {"-"}),
 "대립 상대":      ({"단체", "시대"},        {"-"}),
 "종교/사상":      ({"문화"},                {"-"}),
 "신분/사회":      ({"단체", "문화"},        {"신분", "풍속"}),
 "문화유산 명칭":  ({"문화"},                {"-"}),
 "설명":           (None,                    {"-"}),          # 키워드가 답을 풀어 쓴 것 — 답의 종류를 안 가린다
}
# 우리 연표에 없는 바깥 세력 — 이름만으로는 '나라' 로 안 잡힌다
FOREIGN = {"여진", "몽골", "일본", "왜구", "거란", "홍건적", "명나라", "청나라", "원나라", "당나라",
           "수나라", "요나라", "금나라", "후금", "송나라", "한나라", "미국", "영국", "프랑스",
           "러시아", "독일", "네덜란드", "돌궐", "말갈", "왜", "청", "명", "원", "당", "수", "요", "금"}
# 왕이 아니라 섭정·정권이 한 일 — 요구조건은 '실시한 국왕' 이지만 답은 시기 이름이다
REGENT = re.compile(r"(섭정기|정권|정부|군정기)$")
# 이름은 '정부' 꼴이지만 실제로는 단체인 것
NOT_ERA = {"대한민국 임시 정부"}
TREATY = re.compile(r"(조약|협약|장정|늑약|협정|조규|밀약|약조|의정서)$")
LAW    = re.compile(r"(법$|령$|헌법$|개헌$|칙령$|조칙$|법전$|대전$)")
ORG    = re.compile(r"(청|감|부|원|서|창|도감|아문|국|소|관|회|단|사|처|위원회|회의)$")
# 같은 답이 다른 카드에서 주로 어떤 갈래의 답으로 쓰였나 — 타입을 몰라도 이걸로 검증된다
CAT = {"주도/관련 인물": "인물", "해당 국가": "국가", "해당 시대": "시대", "실시한 국왕": "시대",
       "촉발/관련 사건": "사건", "해당 제도/기구": "제도", "체결 조약/법령": "제도",
       "소속 단체/부대": "단체", "대립 상대": "단체", "문화유산/양식": "문화",
       "문화유산 명칭": "문화", "종교/사상": "문화", "관련 지역/장소": "장소", "신분/사회": "신분"}
ANSUSE = collections.Counter()
for r in rows: ANSUSE[Q.parts(r["정답"])[0]] += len(r["매핑 ID"].split())
ANSCAT = collections.defaultdict(collections.Counter)
for r in rows:
    c = CAT.get(r["요구조건"])
    if c: ANSCAT[Q.parts(r["정답"])[0]][c] += len(r["매핑 ID"].split())
out = []
def add(r, code, why):
    out.append({"사유코드": code, "사유": why, "덱": r["_덱"], "키워드": r["키워드"], "타입": r["타입"],
                "요구조건": r["요구조건"], "세부": r["세부"], "정답": r["정답"],
                "정답 타입": SUB.get(Q.parts(r["정답"])[0], TOP.get(Q.parts(r["정답"])[0], "")),
                "출제횟수": len(r["매핑 ID"].split()), "매핑 ID": r["매핑 ID"]})
for r in live:
    req, ans, kw = r["요구조건"], r["정답"], r["키워드"]
    exp = EXPECT.get(req)
    if not exp:
        add(r, "R0", f"모르는 요구조건 {req}"); continue
    tops, subs = exp
    # ① 세부가 그 요구조건에 없는 값
    if (r["세부"] or "-") not in subs:
        add(r, "R1", f"{req} 에 없는 세부 '{r['세부']}'")
    a0 = Q.parts(ans)[0]
    t = TOP.get(a0)
    # ② 답의 타입이 요구조건과 어긋남
    if tops and t and t not in tops:
        add(r, "R2", f"{req} 인데 정답 타입은 {t}")
        continue
    # ③-0 타입을 몰라도, 이름 모양이 다른 요구조건의 것이면 잡아낸다
    if tops and not t:
        k = Q.kind(a0)
        era_like = k in ("왕", "나라·시대", "정부", "선사")
        if r["세부"] != "개념" and req in ("주도/관련 인물", "관련 지역/장소", "소속 단체/부대", "종교/사상",
                   "문화유산/양식", "문화유산 명칭", "신분/사회", "해당 제도/기구"):
            # '조선 태종 이방원'·'고려 5품 이상 귀족' 처럼 나라·왕을 앞에 붙여 사람·신분을 가리키는 답은 정상
            labeled = len(a0.split()) >= 3 or a0 in NOT_ERA
            if era_like and not labeled and not (req == "관련 지역/장소" and len(a0.split()) == 1):
                add(r, "R6", f"{req} 인데 정답이 왕·나라·시대 이름이다 ({k})")
            elif TREATY.search(a0) or re.search(r"(개헌|헌법)$", a0):
                add(r, "R6", f"{req} 인데 정답이 조약·헌법 이름이다")
            elif req in ("주도/관련 인물", "관련 지역/장소", "종교/사상", "신분/사회") and ORG.search(a0) and len(a0) > 3 and not labeled:
                add(r, "R6", f"{req} 인데 정답이 기구·단체 이름꼴이다")
            elif req == "종교/사상" and not re.search(r"(교$|학$|설$|론$|주의$|사상$|신앙$|종$)", a0):
                add(r, "R6", "종교/사상 인데 정답이 종교·사상 이름꼴이 아니다")
    # ③ 타입을 모를 때는 이름 모양으로
    if tops and not t:
        k = Q.kind(a0)
        if req == "실시한 국왕" and k != "왕":
            if REGENT.search(a0):
                add(r, "R5", "실시한 국왕 인데 답이 왕이 아니라 섭정·정권 이름이다 — 질문 문구가 '이 일을 한 왕은?' 이 된다")
            elif Q.ruler_of(a0):
                pass                                   # 발해 대조영처럼 연표 표기와 다른 왕 이름
            else:
                add(r, "R3", f"실시한 국왕 인데 정답이 왕 이름이 아니다 ({k or '모름'})")
        elif req == "해당 국가" and k != "나라·시대" and a0 not in FOREIGN:
            add(r, "R3", f"해당 국가 인데 정답이 나라 이름이 아니다 ({k or '모름'})")
        elif req == "해당 시대" and k not in ("왕", "나라·시대", "정부", "선사"):
            add(r, "R3", f"해당 시대 인데 정답이 시기 이름이 아니다 ({k or '모름'})")
        elif req == "체결 조약/법령" and not (TREATY.search(a0) or LAW.search(a0)):
            add(r, "R3", "체결 조약/법령 인데 정답이 조약·법령 이름이 아니다")
        elif req == "대립 상대" and k not in ("나라·시대", "왕", "정부") and a0 not in FOREIGN:
            add(r, "R3", "대립 상대 인데 정답이 나라·세력이 아니다")
    # ⑥ 주제형 답 — 어디서도 키워드로 안 쓰이고, 답으로도 이 카드 한 번뿐인 일반 명사
    if r["세부"] != "개념" and req in ("해당 제도/기구", "촉발/관련 사건", "소속 단체/부대") and not t \
       and ANSUSE[a0] <= 1 and len(r["매핑 ID"].split()) == 1:
        add(r, "R8", f"'{a0}' 은 키워드로도 다른 답으로도 안 쓰인다 — 주제를 적은 막연한 답일 수 있다")
    # ⑤ 같은 답이 다른 카드에서는 다른 갈래로만 쓰였다
    cat = CAT.get(req)
    cc = ANSCAT.get(a0)
    if cat and cc and len(cc) > 1:
        top1, n1 = cc.most_common(1)[0]
        if top1 != cat and cc[cat] <= 1 and n1 >= 3:
            add(r, "R7", f"이 답은 다른 카드에서 주로 '{top1}' 을 묻는 자리의 답이다 ({top1} {n1}번 / {cat} {cc[cat]}번)")
    # ④ 반대로 왕 이름인데 '해당 시대' 세부가 왕이 아닌 경우 등
    if req == "실시한 국왕" and Q.kind(a0) not in ("왕",) and TOP.get(a0) == "인물":
        add(r, "R4", "실시한 국왕 인데 정답이 왕이 아닌 인물이다")
    if req == "해당 시대" and r["세부"] == "왕" and Q.kind(a0) != "왕":
        add(r, "R4", "세부가 '왕' 인데 정답이 왕 이름이 아니다")
seen = set(); uniq = []
for o in out:
    k = (o["키워드"], o["요구조건"], o["정답"], o["사유코드"])
    if k in seen: continue
    seen.add(k); uniq.append(o)
uniq.sort(key=lambda o: (o["사유코드"], o["요구조건"], -o["출제횟수"]))
P = f"{B}/analysis/REQ_AUDIT.csv"
with open(P, "w", encoding="utf-8-sig", newline="") as fp:
    w = csv.DictWriter(fp, fieldnames=list(uniq[0].keys())); w.writeheader(); w.writerows(uniq)
c = collections.Counter(o["사유코드"] for o in uniq)
print(f"검사 대상 {len(live)}장 / 걸린 카드 {len(uniq)}장 {dict(c)} -> analysis/REQ_AUDIT.csv")
flag = collections.Counter(o["요구조건"] for o in uniq)
tot = collections.Counter(r["요구조건"] for r in live)
known = collections.Counter(r["요구조건"] for r in live if TOP.get(Q.parts(r["정답"])[0]))
print(f"   {'요구조건':14s} {'카드':>6s} {'타입으로 확인':>10s} {'이름으로 확인':>10s} {'걸림':>5s}")
for req, n in tot.most_common():
    print(f"   {req:14s} {n:6d} {known[req]:10d} {n-known[req]:10d} {flag[req]:5d}")
