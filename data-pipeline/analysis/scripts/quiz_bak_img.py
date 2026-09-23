# -*- coding: utf-8 -*-
"""카드 한 장에 오답 보기 4개를 붙여 5지선다 문항을 만든다.
   보기 출처(우선순위)
     ① 기출 보기   — 그 카드가 나온 문항의 다른 선택지 답 (출제자가 고른 오답)
     ② 가까운 시대 — 왕·정부 답이면 같은 나라의 앞뒤 재위자
     ③ 같은 요구조건 — 같은 요구조건에서 답으로 나온 것들
   빼는 것
     - 정답과 같은 것, 정답의 일부이거나 정답을 품는 것 (고려 ↔ 고려 전기 예종)
     - 병기(·)된 정답의 한 부분
     - 같은 키워드·요구조건에서 정답으로 인정된 다른 답"""
import csv, json, os, re, random, collections, sys
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import normalize, SPAN, STATES
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
def yr(v):
    m = re.match(r"-?\d+", str(v or ""))
    return int(m.group()) if m else None
nm = lambda s: re.sub(r"[^가-힣A-Za-z0-9]", "", s or "")
def parts(a):
    xs = a.split("·")
    return xs if len(xs) > 1 and all(len(x) >= 2 for x in xs) else [a]
def clash(a, b):
    """두 답이 사실상 겹치는가"""
    A = [nm(x) for x in parts(a)]; Bs = [nm(x) for x in parts(b)]
    return any(x and y and (x in y or y in x) for x in A for y in Bs)

cards = list(csv.DictReader(open(f"{B}/sources/original/all.csv", encoding="utf-8-sig")))
wrong = list(csv.DictReader(open(f"{B}/sources/original/all_wrong.csv", encoding="utf-8-sig")))
# 요구조건별 답 풀 (정답덱+오답풀), 출현 횟수
pool = collections.defaultdict(collections.Counter)
for r in cards + wrong: pool[r["요구조건"]][r["정답"]] += len(r["매핑 ID"].split())
# 답 문자열의 연도 기준점 — 그 이름이 키워드로 쓰인 카드의 연월일/시대에서 가져온다
ANCHOR = {}
_tmp = collections.defaultdict(list)
for r in cards + wrong:
    y = yr(r["연월일"].split("/")[0]) if r["연월일"] else None
    if y is not None: _tmp[r["키워드"]].append(y)
for k, ys in _tmp.items(): ANCHOR[k] = sorted(ys)[len(ys)//2]
# 이름 -> 타입 대분류 (그 이름이 키워드로 쓰였을 때 붙은 타입)
TOP = {}
for r in cards + wrong:
    t = r.get("타입", "")
    if t and t != "미분류": TOP.setdefault(r["키워드"], t.split(">")[0])
# 같은 키워드·요구조건에서 정답이었던 것 (보기로 쓰면 안 됨)
ok_ans = collections.defaultdict(set)
for r in cards + wrong: ok_ans[(r["키워드"], r["요구조건"])].add(r["정답"])
# 문항 -> 선택지 답 (verified)
opt = {}
for s in range(57, 78):
    for q in json.load(open(f"{B}/analysis/verified/{s}.json", encoding="utf-8")):
        opt[(s, q["number"])] = [normalize(o.get("answer", ""), o.get("date")) for o in q.get("options", []) if o.get("answer")]
# 재위 순서 (나라별)
reign = collections.defaultdict(list)
START = {}                      # (나라, 왕) -> 즉위 연도
for (st, k), sp in SPAN.items():
    ys = [yr(f) for _, f, _ in sp if yr(f) is not None]
    if ys: reign[st].append((min(ys), k)); START[(st, k)] = min(ys)
FAKE = {"군사정권내각"}            # 연표에 있지만 답으로 쓰지 않는 자리
for st in reign: reign[st] = sorted(x for x in reign[st] if x[1] not in FAKE)
from norm import AGE
AGESTART = {}                   # (나라, 시대) -> 그 시대 첫 왕의 즉위 연도
for (st, k), ag in AGE.items():
    if ag and (st, k) in START:
        AGESTART[(st, ag)] = min(AGESTART.get((st, ag), 9999), START[(st, k)])
STSTART = {}
for (st, k), y in START.items(): STSTART[st] = min(STSTART.get(st, 9999), y)
PREHIST_Y = {"구석기": -700000, "신석기": -8000, "청동기": -2000, "철기": -400}
# 연표에 왕이 없어 연도를 못 잡는 시대 (연표의 시작 연도 / 통설)
AGESTART.update({("조선", "흥선대원군 섭정기"): 1863, ("조선", "개항기"): 1876,
                 ("일제강점기", "무단통치기"): 1910, ("일제강점기", "문화통치기"): 1919,
                 ("일제강점기", "민족말살기"): 1937})
STSTART.update({"일제강점기": 1910, "미군정기": 1945, "대한민국": 1948})
# 사실상 같은 것 — 보기에 둘이 같이 나오면 안 된다
SAME = [{"조선 고종", "대한제국 고종"}, {"노비", "천민"}, {"왜구", "일본"}, {"청나라", "청", "후금"}, {"원", "몽골"}, {"조·불 수호 통상 조약", "조프 수호 통상 조약"}]
def same_group(a, b):
    return any(a in g and b in g for g in SAME)
PREHIST = {"구석기", "신석기", "청동기", "철기"}
ENTITY_REQ = {"소속 단체/부대", "주도/관련 인물", "종교/사상", "관련 지역/장소", "대립 상대"}
def kind(a, req=None):
    """답의 종류 — 보기는 정답과 같은 종류여야 한다"""
    if req in ENTITY_REQ: return req          # 이 요구조건들은 답이 이미 한 종류다
    if a in PREHIST: return "선사"
    xs = a.split("·")
    if len(xs) > 1 and all(len(x) >= 2 for x in xs): a = xs[0]
    if re.search(r"개헌$", a): return "개헌"
    if re.search(r"(조약|협약|장정|늑약|협정|조규|밀약|선언)$", a): return "조약"
    if re.search(r"(정부|군정기)$", a): return "정부"
    t = a.split()
    if t and t[0] in STATES:
        if ruler_of(a) and (t[0], t[-1]) in SPAN: return "왕"
        return "나라·시대"
    if re.search(r"가야$", a): return "나라·시대"
    if re.search(r"(날|석|절|동지|단오|한식|추석|설|삼짇날|유두|백중|정월 대보름)$", a): return "세시"
    return "기타"
def span_of(a):
    """시대·왕·나라 이름의 (시작, 끝) 연도"""
    a = re.sub(r"\s*시대$", "", parts(a)[0]).strip()
    t = a.split()
    if not t or t[0] not in STATES: return None
    st = t[0]
    for i in range(1, len(t)):
        k = (st, " ".join(t[i:]))
        if k in SPAN:
            ys = [(yr(f), yr(to)) for _, f, to in SPAN[k] if yr(f) is not None]
            if ys: return min(y[0] for y in ys), max((y[1] or y[0] + 40) for y in ys)
    ks = [k for k in SPAN if k[0] == st and (len(t) == 1 or AGE.get(k) == " ".join(t[1:]))]
    ys = [(yr(f), yr(to)) for k in ks for _, f, to in SPAN[k] if yr(f) is not None]
    if ys: return min(y[0] for y in ys), max((y[1] or y[0] + 40) for y in ys)
    return None
def is_era_name(k):
    """키워드가 시대·왕·나라 이름 그 자체인가 (거꾸로 된 카드)"""
    k2 = re.sub(r"\s*시대$", "", k).strip()
    t = k2.split()
    return bool(t) and t[0] in STATES and len(t) <= 3 and span_of(k2) is not None \
        and not re.search(r"(건국|멸망|즉위|피난|천도|공인|반포|함락|전사|부흥|개국|도읍|구원|공격|승진|경연|통역|탄압|청사|기관|기구|형평사|인민|중립)", k2)
def year_of(a):
    """답의 대략적 연도 — 시간적으로 가까운 오답을 고르는 데 쓴다"""
    if a in PREHIST_Y: return PREHIST_Y[a]
    a0 = parts(a)[0]
    t = a0.split()
    if t and t[0] in STATES:
        st = t[0]
        for i in range(1, len(t)):                       # '박정희 정부' 처럼 이름에 빈칸이 있다
            if (st, " ".join(t[i:])) in START: return START[(st, " ".join(t[i:]))]
        for i in range(len(t), 1, -1):
            ag = " ".join(t[1:i])
            if (st, ag) in AGESTART: return AGESTART[(st, ag)]
        if st in STSTART: return STSTART[st]
    return ANCHOR.get(a)
def ruler_of(a):
    t = a.split()
    if not t or t[0] not in STATES or len(t) < 2: return None
    return t[0], t[-1]
def near(ans):
    """같은 나라 앞뒤 왕, 모자라면 연표상 가까운 다른 나라 왕"""
    r = ruler_of(ans)
    if not r or (r[0], r[1]) not in START: return []
    st, k = r; y = START[(st, k)]
    same = sorted((abs(yy - y), f"{st} {kk}") for yy, kk in reign[st] if kk != k)
    other = sorted((abs(yy - y), f"{s2} {kk}") for s2, lst in reign.items() if s2 != st
                   for yy, kk in lst)
    return [normalize(x) for _, x in same[:6]] + [normalize(x) for _, x in other[:6]]

EXTRA = {"대립 상대": ["수나라", "당나라", "송나라", "거란", "여진", "몽골", "명나라", "청나라", "일본"],
         "세시": ["설날", "정월 대보름", "한식", "단오", "유두", "칠석", "백중", "추석", "동지", "삼짇날"]}
# 연월일이 없는 이름은 그 이름이 가리킨 시대 답으로 연도를 추정한다
for r in cards + wrong:
    if r["키워드"] not in ANCHOR and r["요구조건"] in ("해당 시대/국가", "실시한 국왕"):
        y = year_of(r["정답"])
        if y is not None: ANCHOR[r["키워드"]] = y
# 인물·단체·책처럼 시대를 갖지 않는 답은 '그 답이 나온 문항의 시기' 를 빌린다
_qy = collections.defaultdict(list)
for r in cards + wrong:
    for m in r["매핑 ID"].split():
        q = m[:4]
        y = yr(r["연월일"].split("/")[0]) if r["연월일"] else year_of(r["정답"])
        if y is not None: _qy[q].append(y)
QYEAR = {q: sorted(v)[len(v)//2] for q, v in _qy.items()}
_ay = collections.defaultdict(list)
for r in cards + wrong:
    for m in r["매핑 ID"].split():
        if m[:4] in QYEAR: _ay[r["정답"]].append(QYEAR[m[:4]])
for a, v in _ay.items():
    if a not in ANCHOR: ANCHOR[a] = sorted(v)[len(v)//2]
ASK = {
 ("해당 시대/국가", "선사"): "어느 시대의 모습인가?",
 ("해당 시대/국가", "나라"): "어느 나라의 일인가?",
 ("해당 시대/국가", "시대"): "어느 시기의 일인가?",
 ("해당 시대/국가", "왕"):   "어느 왕 때의 일인가?",
 ("해당 시대/국가", "정부"): "어느 정부 때의 일인가?",
 ("실시한 국왕", "-"):       "이 일을 한 왕은?",
 ("주도/관련 인물", "-"):    "관련된 인물은?",
 ("촉발/관련 사건", "원인"): "이 일의 원인·계기가 된 것은?",
 ("촉발/관련 사건", "결과"): "이 일로 일어난 것은?",
 ("촉발/관련 사건", "관련"): "이와 관련된 사건은?",
 ("해당 제도/기구", "제도"): "관련된 제도·정책은?",
 ("해당 제도/기구", "기구"): "관련된 기구는?",
 ("해당 제도/기구", "개혁"): "어느 개혁의 내용인가?",
 ("소속 단체/부대", "단체"): "이 활동을 한 단체는?",
 ("소속 단체/부대", "부대"): "이 활동을 한 부대·군대는?",
 ("문화유산/양식", "유산"):  "관련된 문화유산은?",
 ("문화유산/양식", "기록"):  "관련된 책·기록은?",
 ("관련 지역/장소", "-"):    "관련된 지역·장소는?",
 ("체결 조약/법령", "조약"): "관련된 조약은?",
 ("체결 조약/법령", "법령"): "관련된 법령·헌법은?",
 ("대립 상대", "-"):         "맞서 싸운 나라·세력은?",
 ("종교/사상", "-"):         "관련된 종교·사상은?",
 ("신분/사회", "신분"):      "관련된 신분·계층은?",
 ("신분/사회", "풍속"):      "관련된 풍속은?",
}
def ask(card):
    if card["요구조건"] == "실시한 국왕" and card.get("타입", "").startswith("사건"):
        return "어느 왕 때의 일인가?"
    return ASK.get((card["요구조건"], card.get("세부") or "-"), card["요구조건"])
# 답 -> 세부 (보기를 같은 세부로 맞추는 데 쓴다)
SUB = collections.defaultdict(collections.Counter)
for r in cards + wrong:
    if r.get("세부") and r["세부"] != "-": SUB[r["정답"]][(r["요구조건"], r["세부"])] += 1
def sub_of(a, req):
    c = {k[1]: v for k, v in SUB.get(a, {}).items() if k[0] == req}
    return max(c, key=c.get) if c else None
def shown(card, rng=random):
    """화면에 띄울 정답 — 병기면 한 쪽만"""
    ps = parts(card["정답"])
    return ps[0] if len(ps) == 1 else rng.choice(ps)
def build(card, n=4, rng=random):
    ans, req, kw = card["정답"], card["요구조건"], card["키워드"]
    bad = ok_ans[(kw, req)] | {ans}
    K = kind(ans, req)
    Y = year_of(ans)
    TIMEK = {"왕", "나라·시대", "정부"}
    same_kind = (lambda x: kind(x, req) in TIMEK) if (req == "해당 시대/국가" and K in TIMEK) \
                else (lambda x: kind(x, req) == K)
    # (e) 키워드 타입을 알면 대분류가 같은 것만 (제도 문제에 사건 이름이 끼지 않도록)
    TA = TOP.get(ans)
    same_top = lambda x: TA is None or TOP.get(x) is None or TOP.get(x) == TA
    INV = span_of(kw) if is_era_name(kw) else None
    in_era = lambda x: INV is not None and year_of(x) is not None and INV[0] <= year_of(x) <= INV[1]
    SB = card.get("세부") if card.get("세부") not in ("", "-", "관련") else None
    strict = [True]
    same_sub = lambda x: (not strict[0]) or SB is None or sub_of(x, req) in (None, SB)
    usable = lambda x: (x and len(parts(x)) == 1 and same_kind(x) and same_top(x) and same_sub(x) and not in_era(x)
                        and all(not clash(x, b) and not same_group(x, b) for b in bad))
    picked, src = [], []
    def take(xs, tag):
        for x in xs:
            if len(picked) >= n: return
            if usable(x) and all(not clash(x, p) and not same_group(x, p) for p in picked):
                picked.append(x); src.append(tag)
    # ① 기출 보기 — 같은 요구조건 풀에 있는 답만 (성격이 같은 것)
    exam = []
    for m in card["매핑 ID"].split():
        exam += opt.get((int(m[:2]), int(m[2:4])), [])
    exam = [x for x in dict.fromkeys(exam) if x in pool[req]]
    if K == "왕" and req != "해당 시대/국가":
        st = ans.split()[0]
        take([x for x in exam if x.split()[0] == st], "기출")
        take(near(ans), "인접")
        take(exam, "기출")
    else:
        take(exam, "기출")
        if req != "해당 시대/국가": take(near(ans), "인접")
    # ③ 같은 요구조건 풀 — 자주 나온 답 위주로 섞어서
    cand = list(pool[req])
    if K in ("나라·시대", "정부", "왕") and req == "해당 시대/국가":
        cand += [f"{st} {ag}" for (st, ag) in AGESTART if not ag.endswith("공화국")] + list(STSTART)
        cand = list(dict.fromkeys(cand))
    if Y is not None:                         # 시간적으로 가까운 것부터 (약간 흔들어서)
        cand = [c for c in cand if year_of(c) is not None]
        pen = 40 if Y >= 1800 else 150        # 세부가 다르면 이만큼 멀리 있는 것으로 친다
        cand.sort(key=lambda c: abs(year_of(c) - Y) * rng.uniform(0.8, 1.25)
                  + (0 if SB is None or sub_of(c, req) in (None, SB) else pen))
    else:
        cand = [a for a, _ in pool[req].most_common(80)]; rng.shuffle(cand)
    strict[0] = False                           # 풀에서는 세부를 벌점으로만 반영했다
    take(cand, "풀")
    if len(picked) < n:                         # 같은 세부로 모자라면 풀어서 한 번 더
        strict[0] = False
        take(exam, "기출"); take(cand, "풀")
    # ④ 보충 어휘
    ex = list(EXTRA.get(K, [])); rng.shuffle(ex)
    take(ex, "보충")
    return picked, src

if __name__ == "__main__":
    rng = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    top = sorted(cards, key=lambda r: -len(r["매핑 ID"].split()))
    by_req = collections.defaultdict(list)
    for c in top: by_req[c["요구조건"]].append(c)
    sample = []
    if len(sys.argv) > 2 and sys.argv[2] == "rand":
        sample = rng.sample(cards, 40)
    else:
        for req, cs in by_req.items(): sample += cs[:2]
    stat = collections.Counter(); short = 0
    for c in sample:
        ds, src = build(c, rng=rng)
        stat.update(src); short += len(ds) < 4
        print(f"■ {c['키워드']}  —  {ask(c)}      [{c['요구조건']} > {c.get('세부')}]  ({len(c['매핑 ID'].split())}회 출제)")
        print(f"     정답  {c['정답']}")
        for d, s in zip(ds, src): print(f"     오답  {d:28s} ({s})")
        print()
    print("보기 출처:", dict(stat), "/ 보기 4개를 못 채운 카드", short)
