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
def plain_king(a):
    """'조선 개항기 고종' -> '조선 고종'. 연표 이름을 카드 표기에 맞춘다 (kingname.py 와 같은 규칙)"""
    if not a: return a
    xs = a.split("·")
    if len(xs) > 1 and all(len(x) >= 2 for x in xs): return "·".join(plain_king(x) for x in xs)
    t = a.split()
    if len(t) < 3 or t[0] not in STATES: return a
    for i in range(1, len(t)):
        if (t[0], " ".join(t[i:])) in SPAN: return a if i == 1 else f"{t[0]} {' '.join(t[i:])}"
    return a
B = os.environ.get("HISTORYK_PIPELINE", os.path.expanduser("~/mnt/historyk/data-pipeline"))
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

_all = list(csv.DictReader(open(f"{B}/sources/original/all.csv", encoding="utf-8-sig")))
_allw = list(csv.DictReader(open(f"{B}/sources/original/all_wrong.csv", encoding="utf-8-sig")))
# 보기로 쓰면 안 되는 이름 (실재하지 않거나 주제를 적어 둔 말) — analysis/ban_options.json
_bp = f"{B}/analysis/ban_options.json"
BAN = {x["이름"] for x in json.load(open(_bp, encoding="utf-8"))} if os.path.exists(_bp) else set()
live = lambda r: not r.get("학습제외")          # 학습제외 카드는 문제로 내지 않는다 (보기 풀에도 안 쓴다)
cards = [r for r in _all if live(r)]
wrong = [r for r in _allw if live(r)]
# 출제 대상은 '필수' 만 (K 기준 2026-09-23). '참고' 카드는 문제로 내지 않지만 보기 후보로는 남긴다 —
# 실제로 기출에 나온 이름들이라 오답으로 쓰기에 좋다.
must  = lambda r: (r.get("학습등급") or "필수") == "필수"
study  = [r for r in cards if must(r)]
studyw = [r for r in wrong if must(r)]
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
# 같은 키워드·행위·요구조건에서 정답이었던 것 (보기로 쓰면 안 됨)
#   행위까지 봐야 한다 — '청해진 설치 → 흥덕왕' 과 '청해진 폐지 → 문성왕' 은 서로 오답이 될 수 있다
act_of = lambda r: (r.get("행위") or "")
ok_ans = collections.defaultdict(set)
for r in cards + wrong: ok_ans[(r["키워드"], act_of(r), r["요구조건"])].add(r["정답"])
# Additional verified answers protect against plausible-but-valid distractors.
_valid_path = f"{B}/analysis/reviewed_valid_answers.json"
if os.path.exists(_valid_path):
    for rule in json.load(open(_valid_path, encoding="utf-8"))["rules"]:
        ok_ans[tuple(rule["identity"])].update(rule["answers"])
# 문항 -> 선택지 답 (verified)
opt = {}
for s in range(57, 78):
    for q in json.load(open(f"{B}/analysis/verified/{s}.json", encoding="utf-8")):
        opt[(s, q["number"])] = [plain_king(normalize(o.get("answer", ""), o.get("date"))) for o in q.get("options", []) if o.get("answer")]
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
# 우리 연표에 없는 바깥 세력 — 이름만으로는 '나라' 로 안 잡힌다
FOREIGN = {"여진", "몽골", "일본", "왜구", "거란", "홍건적", "명나라", "청나라", "원나라", "당나라",
           "수나라", "요나라", "금나라", "후금", "송나라", "한나라", "미국", "영국", "프랑스",
           "러시아", "독일", "네덜란드", "돌궐", "말갈", "왜"}
TIMEREQ = {"해당 국가", "해당 시대"}      # '해당 시대/국가' 를 둘로 가른 것 (2026-09-23)
ENTITY_REQ = {"소속 단체/부대", "주도/관련 인물", "종교/사상", "관련 지역/장소", "대립 상대", "문화유산 명칭"}
def kind(a, req=None):
    """답의 종류 — 보기는 정답과 같은 종류여야 한다"""
    if req in ENTITY_REQ: return req          # 이 요구조건들은 답이 이미 한 종류다
    if a in PREHIST: return "선사"
    xs = a.split("·")
    if len(xs) > 1 and all(len(x) >= 2 for x in xs): a = xs[0]
    if re.search(r"(개헌|헌법)$", a): return "개헌"
    if re.search(r"(조약|협약|장정|늑약|협정|조규|밀약|선언|약조|각서|의정서)$", a): return "조약"
    if re.search(r"(정부|군정기)$", a): return "정부"
    t = a.split()
    if t and t[0] in STATES:
        r = ruler_of(a)
        if r and r in SPAN: return "왕"
        # '조선 건국 준비 위원회'·'백제 부흥 운동' 처럼 나라 이름으로 시작할 뿐인 것을
        # 나라·시대로 보면 보기가 엉뚱해진다. 연표에 있는 시기 이름일 때만 나라·시대로 친다.
        if len(t) == 1 or (t[0], " ".join(t[1:])) in AGESTART: return "나라·시대"
    if re.search(r"가야$", a) or a in FOREIGN: return "나라·시대"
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
        r = ruler_of(a0)                                  # 연표 표기와 다른 왕 이름(발해 대조영 등)
        if r and r in START: return START[r]
        for i in range(len(t), 1, -1):
            ag = " ".join(t[1:i])
            if (st, ag) in AGESTART: return AGESTART[(st, ag)]
        if len(t) == 1 and st in STSTART: return STSTART[st]   # 나라 이름 하나일 때만
    return ANCHOR.get(a)
KING_ALIAS = {("발해", "대조영"): "고왕"}       # 연표 표기와 다른 왕 이름
def ruler_of(a):
    """'신라 내물 마립간' 처럼 왕 이름이 두 낱말인 경우까지 잡는다 — 연표에 있는 가장 긴 꼬리"""
    t = a.split()
    if not t or t[0] not in STATES or len(t) < 2: return None
    for i in range(1, len(t)):
        tail = " ".join(t[i:])
        if (t[0], tail) in SPAN: return t[0], tail
        if (t[0], tail) in KING_ALIAS: return t[0], KING_ALIAS[(t[0], tail)]
    return t[0], t[-1]
def near(ans):
    """같은 나라 앞뒤 왕, 모자라면 연표상 가까운 다른 나라 왕"""
    r = ruler_of(ans)
    if not r or (r[0], r[1]) not in START: return []
    st, k = r; y = START[(st, k)]
    same = sorted((abs(yy - y), f"{st} {kk}") for yy, kk in reign[st] if kk != k)
    other = sorted((abs(yy - y), f"{s2} {kk}") for s2, lst in reign.items() if s2 != st
                   for yy, kk in lst)
    # 같은 나라를 조금 우대하되(20년) 결국 시간이 가까운 순서로 — 고종처럼 왕이 드문 시기에 먼 왕이 끼지 않게
    allk = sorted([(d, x) for d, x in same[:8]] + [(d + 20, x) for d, x in other[:8]])
    out = [plain_king(normalize(x)) for _, x in allk]
    # 같은 왕의 다른 시기 (조선 개항기 고종 ↔ 흥선대원군 섭정기 고종 ↔ 대한제국 고종) — 시기 구분이 곧 문제
    phase = [a for a in pool["해당 시대"]
             if st in ("조선", "대한제국") and a != ans and a != f"{st} {k}" and ruler_of(a) and ruler_of(a)[1] == k
             and a.split()[0] in ("조선", "대한제국")]
    out = phase + out
    return list(dict.fromkeys(out))

EXTRA = {"대립 상대": ["수나라", "당나라", "송나라", "거란", "여진", "몽골", "명나라", "청나라", "일본"],
         "세시": ["설날", "정월 대보름", "한식", "단오", "유두", "칠석", "백중", "추석", "동지", "삼짇날"]}
# 연월일이 없는 이름은 그 이름이 가리킨 시대 답으로 연도를 추정한다
for r in cards + wrong:
    if r["키워드"] not in ANCHOR and r["요구조건"] in ("해당 국가", "해당 시대", "실시한 국왕"):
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
 ("해당 국가", "-"):        "어느 나라의 일인가?",
 ("해당 시대", "선사"):      "어느 시대의 모습인가?",
 ("해당 시대", "시대"):      "어느 시기의 일인가?",
 ("해당 시대", "왕"):        "어느 왕 때의 일인가?",
 ("해당 시대", "정부"):      "어느 정부 때의 일인가?",
 ("실시한 국왕", "-"):       "이 일을 한 왕은?",
 ("주도/관련 인물", "-"):    "관련된 인물은?",
 ("촉발/관련 사건", "원인"): "이 일의 원인·계기가 된 것은?",
 ("촉발/관련 사건", "결과"): "이 일로 일어난 것은?",
 ("촉발/관련 사건", "전개"): "어떤 사건 중에 있었던 일인가?",
 ("촉발/관련 사건", "관련"): "이와 관련된 사건은?",
 ("해당 제도/기구", "제도"): "관련된 제도·정책은?",
 ("해당 제도/기구", "기구"): "관련된 기구는?",
 ("해당 제도/기구", "개혁"): "어느 개혁의 내용인가?",
 ("해당 제도/기구", "개념"): "무엇에 관한 것인가?",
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
 ("문화유산 명칭", "-"):     "이 문화유산의 이름은?",
 # 2026-10-19: requirements 표에는 있는데 ASK 에 없어 질문 칸에 분류 이름이 새던 조합
 ("해당 시대", "왕·연도"):   "어느 왕 때이며 몇 년인가?",
 ("해당 시대", "시대·연도"): "어느 시기이며 몇 년인가?",   # 2026-10-20 신설 (K 지시)
 ("해당 시대", "정부·날짜"): "어느 정부 때이며 정확한 날짜는?",
 ("체결 조약/법령", "헌법"): "관련된 헌법·개헌은?",
 ("상대 국가", "국가"):      "상대 나라·세력은?",
}
# ---------------- 사진 ----------------
IMGDIR = f"{B}/sources/images"
IMG_OF = {}                     # 유물명(공백 제거) -> 대표 사진 파일
for r in csv.DictReader(open(f"{IMGDIR}/IMAGE_MAP.csv", encoding="utf-8-sig")):
    IMG_OF[re.sub(r"\s", "", r["유물명"])] = r["대표파일"]
NAMES = [r["유물명"] for r in csv.DictReader(open(f"{IMGDIR}/IMAGE_MAP.csv", encoding="utf-8-sig"))]
IMG_OCC = {f[1:5] + str(int(f[5:7])) for f in os.listdir(IMGDIR) if re.fullmatch(r"i\d{6}\.\w+", f)}
def img_of(name):
    return IMG_OF.get(re.sub(r"\s", "", name or ""))
def img_counts(card):
    ids = card["매핑 ID"].split(); im = sum(m[:5] in IMG_OCC for m in ids)
    return len(ids) - im, im
def mode(card, rng=random):
    """이미지만 -> 사진, 텍스트만 -> 글자, 둘 다 -> 실제 출제 비율대로"""
    f = card.get("출제형태") or "텍스트만"
    if f == "이미지만": return "image"
    if f == "둘 다":
        tx, im = img_counts(card)
        return "image" if rng.random() < im / max(1, tx + im) else "text"
    return "text"
WARE = ["청자", "상감 청자", "백자", "청화 백자", "분청사기", "청동기토기", "빗살무늬 토기", "민무늬 토기", "덧무늬 토기"]
SHRINE = {"종묘", "문묘", "만동묘", "충렬사", "도동서원", "경기전"}    # 이름은 묘로 끝나지만 사당·서원
def cat(name):
    """문화유산 갈래 — 사진 이름 문제의 오답은 같은 갈래(탑이면 탑)부터"""
    n = re.sub(r"\s", "", name)
    if n in SHRINE: return "건축"                                  # 종묘·문묘·만동묘는 사당이지 무덤이 아니다
    for c, pat in [("무덤", r"(릉|총|고분|고분군|묘$|의총)$"),          # 왕릉·고분은 따로 (건축과 섞이면 안 된다)
                   ("탑", r"탑$"), ("불상", r"(불|상|좌상|입상|존상)$"), ("그림", r"(도|도병|화)$"),
                   ("도자기", r"(자|청자|백자|항아리|병|매병|연적|주전자|향로|잔|제기|그릇|합)$"),
                   ("건축", r"(묘|궁|정|헌|루|단|전)$")]:
        if re.search(pat, n): return c
    return "기타"
IMG_ASK = {
 ("해당 국가", "-"):        "어느 나라의 문화유산인가?",
 ("해당 시대", "선사"):      "어느 시대의 유물인가?",
 ("해당 시대", "시대"):      "어느 시기의 문화유산인가?",
 ("해당 시대", "왕"):        "어느 왕 때 만들어졌나?",
 ("실시한 국왕", "-"):       "어느 왕 때 만들어졌나?",
 ("주도/관련 인물", "-"):    "이 작품을 남긴 인물은?",
 ("문화유산/양식", "유산"):  "어떤 종류의 문화유산인가?",
 ("문화유산/양식", "-"):     "어떤 종류의 문화유산인가?",
 ("해당 시대", "-"):         "어느 시대의 문화유산인가?",
 ("문화유산 명칭", "-"):     "이 문화유산의 이름은?",
}
def front(card):
    """카드 앞면에 보일 글 — 키워드 + 행위. (행위 칸 2026-10-02)
       키워드는 실체의 이름만 두고('훈련도감'), 그 카드가 묻는 일은 행위 칸에 둔다('창설').
       앞면은 둘을 붙여 '훈련도감 창설' 로 보이므로 ASK 의 '이 일을 한 왕은?' 과 맞물린다."""
    a = (card.get("행위") or "").strip()
    return f"{card['키워드']} {a}" if a else card["키워드"]
# 2026-10-19: (요구조건, 세부) → 질문 은 requirements 표(검토 웹에서 등록)가 살아 있는 원본이다.
#   ASK 에 없는 조합은 여기서 찾는다. DB 가 없어도 돌아가게 best-effort 로 읽는다.
def _load_req_q():
    import sqlite3
    try:
        db=sqlite3.connect(f"file:{B}/canonical/cards.sqlite3?mode=ro",uri=True)
        try: return {(r[0],r[1] or "-"):r[2] for r in db.execute("select req,sub,question from requirements")}
        finally: db.close()
    except Exception: return {}
REQ_Q = _load_req_q()
_question_path = os.path.join(B, "analysis/card_questions.json")
CARD_QUESTIONS = json.load(open(_question_path, encoding="utf-8")) if os.path.exists(_question_path) else {}

def _ask_base(card, m="text", photo_opts=False, shown_ans=None):
    if not photo_opts and card_key(card) in CARD_QUESTIONS:
        return CARD_QUESTIONS[card_key(card)]
    key = (card["요구조건"], card.get("세부") or "-")
    if key == ("해당 시대", "왕") and shown_ans and kind(shown_ans, "해당 시대") != "왕":
        key = ("해당 국가", "-")                 # 병기 답에서 나라 쪽이 보이면 '어느 나라' 로 묻는다
    if photo_opts:                               # 보기가 사진이면 무엇을 고르는지 분명하게
        return "관련된 작품은?" if cat(card["정답"]) == "그림" else "관련된 문화유산은?"
    # 원문에서 묻는 왕의 역할을 재위 시기와 구별한다.
    role_questions = {('금석과안록', '', '실시한 국왕', '신라 진흥왕'): '이 책에서 고증한 순수비를 세운 왕은?', ('위화도 회군', '', '실시한 국왕', '조선 태조'): '회군을 주도하고 이후 조선을 건국한 왕은?'}
    role_key = (card["키워드"], card.get("행위") or "", card["요구조건"], card["정답"])
    if role_key in role_questions: return role_questions[role_key]
    if m == "image":
        return IMG_ASK.get(key) or IMG_ASK.get((card["요구조건"], "-")) or "사진 속 문화유산 — " + ASK.get(key, card["요구조건"])
    # 대립 상대에 포함된 교역·외교 관계: 원문에 맞는 질문을 사용한다.
    if card["요구조건"] == "대립 상대":
        relation_questions = {
            ('관동대학살', '일본'): '이 학살이 일어난 나라는?',
            ('만부교 사건', '거란'): '낙타를 선물로 보낸 나라는?',
            ('서희 외교담판', '거란'): '외교담판을 벌인 상대 나라는?',
            ('초조대장경', '거란'): '조판의 계기가 된 침입을 한 나라는?',
            ('팔만대장경', '몽골'): '조판으로 극복하고자 했던 침입의 주체는?',
            ('결혼도감', '원나라'): '공녀를 보낸 나라는?',
            ('경성·경원 무역소 설치', '여진'): '무역소를 설치하여 회유한 세력은?',
            ('계해약조', '일본'): '이 약조를 맺은 상대 나라는?',
            ('기유약조', '일본'): '이 약조를 맺은 상대 나라는?',
            ('나선 정벌', '청나라'): '조선에 파병을 요청한 나라는?',
            ('대보단', '명나라'): '이 제단에서 기린 황제의 나라는?',
            ('동평관', '일본'): '이곳에서 접대한 사신의 나라는?',
            ('만권당', '몽골'): '만권당을 통한 학문 교류의 상대 나라는?',
            ('만상', '청나라'): '원문에서 만상이 교역한 나라는?',
            ('백두산정계비', '청나라'): '함께 국경을 정한 상대 나라는?',
            ('북평관', '여진'): '이곳에서 접대한 사절의 세력은?',
            ('삼포 개항', '일본'): '삼포를 개방한 교역 상대 나라는?',
            ('청방인문표', '당나라'): '인질 석방을 요청한 상대 나라는?',
            ('하정사', '명나라'): '원문에서 사절단을 보낸 상대 나라는?',
            ('회답 겸 쇄환사', '일본'): '포로 송환을 위해 사절을 보낸 나라는?',
        }
        specific = relation_questions.get((card["키워드"], card["정답"]))
        if specific: return specific
    # 관련 지역/장소에 포함된 교역·외교 관계: 원문에 맞는 질문을 사용한다.
    if card["요구조건"] == "관련 지역/장소":
        relation_questions = {
            ('국채 보상 운동', '대구'): '이 운동이 처음 시작된 지역은?',
            ('금동 대향로', '충남 부여'): '백제 금동 대향로가 출토된 지역은?',
            ('김윤후 몽골군 격퇴', '충주'): '김윤후가 노비 등을 이끌고 몽골군을 격퇴한 지역은?',
            ('김주열 사망', '마산'): '김주열의 시신이 발견된 지역은?',
            ('박용만', '하와이'): '박용만이 대조선 국민군단을 창설한 지역은?',
            ('반계수록', '부안'): '유형원이 이 책을 저술한 지역은?',
            ('보빙사', '미국'): '보빙사가 파견된 나라는?',
            ('송상현', '부산'): '임진왜란 때 송상현이 성을 지키며 항전한 지역은?',
            ('신립', '충주'): '신립이 배수의 진을 치고 왜군과 맞선 지역은?',
            ('온조', '서울'): '온조가 도읍으로 삼은 곳의 오늘날 지역은?',
            ('유관순', '천안'): '유관순이 아우내 만세 시위를 주도한 지역은?',
            ('유인석', '충북 제천'): '유인석이 의병을 일으킨 지역은?',
            ('임술농민봉기', '진주'): '유계춘이 백낙신의 수탈에 맞서 봉기한 지역은?',
            ('장용영', '수원'): '장용영의 외영이 설치된 지역은?',
            ('전라도 지명 유래', '나주'): '전주와 함께 전라도라는 이름의 유래가 된 지역은?',
            ('황제 즉위', '환구단'): '고종의 황제 즉위식이 거행된 장소는?',
            ('이괄의 난', '공주'): '이 난으로 인조가 피란한 곳은?',
            ('중앙아시아 강제 이주', '연해주'): '강제 이주 이전 한인들이 살던 지역은?',
            ('소련 강제 이주', '중앙아시아'): '한인들이 강제로 이주된 목적지는?',
            ('경천사지 십층석탑', '개성'): '이 석탑이 원래 건립된 지역은?',
        }
        specific = relation_questions.get((card["키워드"], card["정답"]))
        if specific: return specific
    if card["요구조건"] == "실시한 국왕":
        # 왕이 한 일이라고 단정할 수 있는 것은 행위가 적혀 있을 때뿐이다 (K 결정 2026-10-02).
        #   보안회·포츠머스 조약·기유각서 처럼 왕이 하지 않은 일을 "이 일을 한 왕은?" 으로 묻던
        #   카드 167장이 여기서 걸러진다. 정답은 그대로고 문구만 바뀐다.
        # 원문상 주체가 왕이 아닌 경우: 행위 값이 있어도 재위 시기를 묻는다.
        # 60-36② 베델, 60-18(가) 몽골, 59-3①·71-8 본문 당.
        time_relations = {
            ("대한매일신보", "창간", "대한제국 고종"),
            ("쌍성총관부", "설치", "고려 고종"),
            ("안동도호부", "설치", "신라 문무왕"),
            ("정동행성", "설치", "고려 충렬왕"),
        }
        if (card["키워드"], card.get("행위") or "", card["정답"]) in time_relations:
            return "어느 왕 때의 일인가?"
        t = card.get("타입", "") or ""
        if t.startswith(("사건", "개혁")): return "어느 왕 때의 일인가?"
        if card.get("행위"):               return "이 일을 한 왕은?"
        if t.startswith("인물"):           return "어느 왕 때의 인물인가?"
        return "어느 왕 때의 것인가?"
    if key in ASK: return ASK[key]
    # requirements 표(검토 웹에서 등록한다)에 있으면 그것을 쓴다.
    if key in REQ_Q: return REQ_Q[key]
    # 둘 다 없으면 분류 이름('설명'·'해당 주체')이 질문으로 새어 나간다 (2026-10-15 에 고친 증상).
    # 조용히 새지 않게 표시를 달아 검토에서 바로 눈에 띄게 한다.
    return f'[질문 규칙 없음 — {key[0]}/{key[1]}]'

# 2026-10-19: (요구조건, 세부) 로 뽑은 기본 문구에 qrules 의 세 겹을 덧입힌다.
#   타입별 '해당 국가' 문구 · 행위 서술형 · 키워드 삽입.
#   2026-10-16 에는 DB 의 cards.question 에만 써 넣어서 새 회차는 옛 문구를 받게 돼 있었다
#   (K 지적 2026-10-19). 손으로 쓴 문구(CARD_QUESTIONS·role_questions·relation_questions)는
#   기본 문구 목록에 없으므로 그대로 통과한다.
import qrules as _R
_GENERATED = set(ASK.values()) | set(_R.SENT) | _R.COLON | set(_R.COUNTRY_BY_TYPE.values())
def ask(card, m="text", photo_opts=False, shown_ans=None):
    q = _ask_base(card, m, photo_opts, shown_ans)
    if photo_opts or m != "text" or q not in _GENERATED: return q
    return _R.apply(card, q, m)

def option_images(opts):
    """보기가 모두 사진이 있는 문화유산이면 사진으로 보여준다 (글자 → 사진 고르기)"""
    fs = [img_of(o) for o in opts]
    return fs if all(fs) else None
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
def auto_build(card, n=4, rng=random, target=None):
    """규칙으로 그때그때 만드는 보기 (굳힌 풀이 없을 때).
       target: 화면에 보일 정답 (병기 답이면 그중 한 쪽). 보기는 이것과 같은 종류로 맞춘다."""
    full, req, kw = card["정답"], card["요구조건"], card["키워드"]
    ans = target or full
    bad = {full, ans} if kw == "[사진]" else ok_ans[(kw, act_of(card), req)] | {full, ans}   # [사진] 카드는 키워드가 모두 같아서 따로
    K = kind(ans, req)
    Y = year_of(ans)
    TIMEK = {"왕", "나라·시대", "정부"}
    same_kind = (lambda x: kind(x, req) in TIMEK) if (req in TIMEREQ and K in TIMEK) \
                else (lambda x: kind(x, req) == K)
    if req == "해당 국가" or (req == "해당 시대" and card.get("세부") == "왕" and K == "나라·시대"):
        # '어느 나라' 문제(병기 답에서 나라 쪽이 보일 때 포함)에 왕 이름이 끼지 않도록
        same_kind = lambda x: kind(x, req) == "나라·시대" and len(x.split()) == 1   # 나라 이름만 (백제 부흥 운동·고려 전기 X)
    if req == "해당 시대" and K == "왕":                          # '어느 왕' 문제에는 왕 이름만
        same_kind = lambda x: bool(ruler_of(x)) and kind(x, req) == "왕"   # 정부 이름 제외
    # (e) 키워드 타입을 알면 대분류가 같은 것만 (제도 문제에 사건 이름이 끼지 않도록)
    TA = TOP.get(ans)
    same_top = lambda x: TA is None or TOP.get(x) is None or TOP.get(x) == TA
    INV = span_of(kw) if is_era_name(kw) else None
    in_era = lambda x: INV is not None and year_of(x) is not None and INV[0] <= year_of(x) <= INV[1]
    SB = card.get("세부") if card.get("세부") not in ("", "-", "관련") else None
    strict = [True]
    same_sub = lambda x: (not strict[0]) or SB is None or sub_of(x, req) in (None, SB)
    usable = lambda x: (x and x not in BAN and len(parts(x)) == 1 and same_kind(x) and same_top(x) and same_sub(x) and not in_era(x)
                        and all(not clash(x, b) and not same_group(x, b) for b in bad))
    picked, src = [], []
    def take(xs, tag):
        for x in xs:
            if len(picked) >= n: return
            if usable(x) and all(not clash(x, p) and not same_group(x, p) for p in picked):
                picked.append(x); src.append(tag)
    # 정답이 사진 있는 문화유산 이름이면 보기도 문화유산 이름끼리 (기출 보기 → 같은 갈래)
    if req == "문화유산 명칭" or (req == "문화유산/양식" and img_of(ans)):
        exam = []
        for m in card["매핑 ID"].split(): exam += opt.get((int(m[:2]), int(m[2:4])), [])
        take([x for x in dict.fromkeys(exam) if img_of(x)], "기출")
        C = cat(ans); cand = list(NAMES); rng.shuffle(cand); cand.sort(key=lambda c: cat(c) != C)
        strict[0] = False; take(cand, "풀")
        return picked, src
    # ① 기출 보기 — 같은 요구조건 풀에 있는 답만 (성격이 같은 것)
    exam = []
    for m in card["매핑 ID"].split():
        exam += opt.get((int(m[:2]), int(m[2:4])), [])
    exam = [x for x in dict.fromkeys(exam) if x in pool[req]]
    if K == "왕" and req not in TIMEREQ:
        st = ans.split()[0]
        take([x for x in exam if x.split()[0] == st], "기출")
        take(near(ans), "인접")
        take(exam, "기출")
    else:
        take(exam, "기출")
        if req not in TIMEREQ or K == "왕": take(near(ans), "인접")
    # ③ 같은 요구조건 풀 — 자주 나온 답 위주로 섞어서
    cand = list(pool[req])
    if K in ("나라·시대", "정부", "왕") and req in TIMEREQ:
        cand += [f"{st} {ag}" for (st, ag) in AGESTART if not ag.endswith("공화국")] + list(STSTART)
        cand = list(dict.fromkeys(cand))
    if Y is not None:                         # 시간적으로 가까운 것부터 (약간 흔들어서)
        cand = [c for c in cand if year_of(c) is not None]
        pen = 40 if Y >= 1800 else 150        # 세부가 다르면 이만큼 멀리 있는 것으로 친다
        cand.sort(key=lambda c: abs(year_of(c) - Y) * rng.uniform(0.8, 1.25)
                  + (0 if SB is None or sub_of(c, req) in (None, SB) else pen))
    else:
        cand = [a for a, _ in pool[req].most_common(80)]; rng.shuffle(cand)
    if req == "문화유산/양식" and ans in WARE:   # 도자기·토기 종류 문제는 종류 이름끼리
        take([w for w in WARE if w != ans], "보충")
    if req == "문화유산 명칭":                 # 같은 갈래(탑·불상·그림·도자기)부터
        C = cat(ans); cand.sort(key=lambda c: cat(c) != C)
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
        print(f"■ {front(c)}  —  {ask(c)}      [{c['요구조건']} > {c.get('세부')}]  ({len(c['매핑 ID'].split())}회 출제)")
        print(f"     정답  {c['정답']}")
        for d, s in zip(ds, src): print(f"     오답  {d:28s} ({s})")
        print()
    print("보기 출처:", dict(stat), "/ 보기 4개를 못 채운 카드", short)

# ---------------- 굳힌 오답 풀 ----------------
# distpool.py 가 카드마다 보기 8개를 미리 만들어 둔다 (사람이 고친 것을 지키기 위해).
# 문제를 낼 때는 그 풀에서 뽑고, 풀에 없으면 규칙으로 즉석에서 만든다.
DISTP = f"{B}/analysis/distractors.json"
def card_key(c):
    """카드의 신원 글자. 행위가 있으면 키워드 뒤에 끼운다 —
       행위가 비면 예전과 똑같은 '키워드|요구조건|정답' 이므로 card_id 가 바뀌지 않는다."""
    return "|".join(x for x in (c['키워드'], c.get('행위') or '', c['요구조건'], c['정답']) if x)
try:
    DIST = json.load(open(DISTP, encoding="utf-8"))
    DIST.pop("_사라짐", None)
except Exception:
    DIST = {}
def build(card, n=4, rng=random, target=None):
    """굳힌 풀에서 n개를 뽑는다. 풀이 없으면 규칙으로 만든다."""
    e = DIST.get(card_key(card))
    if e:
        pools = e.get("보기", {})
        xs = pools.get(target or card["정답"]) or (list(pools.values())[0] if pools else [])
        xs = [(d, s) for d, s in xs]
        valid = {card['정답']} if card['키워드'] == '[사진]' else ok_ans[(card['키워드'], act_of(card), card['요구조건'])]
        xs = [(d, s) for d, s in xs if not any(clash(d, a) for a in valid)]
        if len(xs) > n:
            head = [x for x in xs if x[1] == "기출"][:n]
            rest = [x for x in xs if x not in head]
            rng.shuffle(rest)
            xs = (head + rest)[:n]
        if len(xs) >= min(4, n):
            return [d for d, _ in xs], [s for _, s in xs]
    return auto_build(card, n=n, rng=rng, target=target)
