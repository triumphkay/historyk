# -*- coding: utf-8 -*-
"""키워드 타입을 대분류/하위 두 층으로 매긴다. 확실한 만큼만 내려간다.
     인물 > 별칭
     단체 > 국가 · 기관 · 신분
     사건 > 활동   (국채 보상 운동처럼 이름이 '운동' 으로 끝나는 지속적 활동)
     개혁          (갑오개혁·광무개혁처럼 정책 묶음으로 이루어진 개혁. 사건·제도 어느 쪽도 아니라 따로 둔다)
     제도 > 정책 · 법령 · 조약 · 기구
     문화 > 유산 · 기록 · 풍속 · 사상   (유산=남아 있는 물건. 건축·불상·탑·유물·비석을 함께 둔다)
     장소 > 지역
     시대 > 왕 · 정권
     설명 > 연호   (정답을 가리키는 서술구. '국왕 직속 사법 기구' -> 의금부)
   정하는 순서
     ① 직접 지정(types.json)  ② 말뭉치 사전  ③ 답으로 쓰였을 때의 요구조건  ④ 이름"""
import csv, json, os, collections, sys, re
sys.path.insert(0, os.path.expanduser("~/hk"))
import mkcsv_guess as G
from norm import STATES, ALLAGES
B = os.path.expanduser("~/hk"); S = list(range(57, 78))
_tp = f"{B}/pilot/types.json"
T = json.load(open(_tp, encoding="utf-8")) if os.path.exists(_tp) else {}
# 옛 작업본(~/hk/pilot/types.json)에만 있던 직접 지정 타입을 폴더 안으로 옮겨 둔 것 (2026-09-22 복원)
_pp = os.path.expanduser("~/mnt/historyk/data-pipeline/analysis/types_pilot.json")
PILOT = json.load(open(_pp, encoding="utf-8")) if os.path.exists(_pp) else {}
# 사람이 정한 타입 — HOLD.csv 에 적힌 것과 이미 옮겨 둔 것 둘 다 읽는다
_hj = os.path.expanduser("~/mnt/historyk/data-pipeline/analysis/types_hand.json")
norm_t = lambda v: re.sub(r'\s*>\s*', '>', v.strip())
HAND = {k: norm_t(v) for k, v in (json.load(open(_hj, encoding="utf-8")) if os.path.exists(_hj) else {}).items()}
_hp = os.path.expanduser("~/mnt/historyk/data-pipeline/sources/original/HOLD.csv")
if os.path.exists(_hp):
    for x in csv.DictReader(open(_hp, encoding="utf-8-sig")):
        if x.get('타입','').strip(): HAND[x['고유 키워드']] = norm_t(x['타입'])
ORG = re.compile(r'(청$|감$|부$|원$|서$|창$|도감$|아문$|국$|소$|관$)')   # 기구 이름꼴
OLD = {'왕':'시대>왕','인물':'인물','국가/정권':'단체>국가','기관/단체':'단체>기관',
       '신분/직역':'단체>신분','사건/활동':'사건','제도/정책':'제도>정책','조약/법령':'제도>법령',
       '문화유산':'문화>유산','유물/유적':'문화>유산','기록/작품':'문화>기록',
       '생활풍속':'문화>풍속','사상':'문화>사상','지역':'장소>지역','시대/시기':'시대'}
REQT = {'주도/관련 인물':'인물', '실시한 국왕':'시대>왕', '소속 단체/부대':'단체>기관',
        '체결 조약/법령':'제도', '관련 지역/장소':'장소>지역', '문화유산/양식':'문화',
        '종교/사상':'문화>사상', '촉발/관련 사건':'사건', '신분/사회':'단체>신분',
        '해당 시대/국가':'시대', '해당 국가':'단체>국가', '해당 시대':'시대',
        '해당 제도/기구':'제도', '대립 상대':'단체>국가'}
files = {(s,w): list(csv.DictReader(open(f"{B}/{s}{w}.csv", encoding="utf-8-sig"))) for s in S for w in ("","_오답")}
allr = [r for v in files.values() for r in v]
ans = collections.defaultdict(collections.Counter)
for r in allr:
    t = REQT.get(r['표준 요구조건'])
    if t: ans[r['정답']][t] += 1
PEOPLE = {r['정답'] for r in allr if r['표준 요구조건'] == '주도/관련 인물'}
PLACES = {r['정답'] for r in allr if r['표준 요구조건'] == '관련 지역/장소'}
GOV    = {r['정답'] for r in allr if '정부' in r['정답'] or '군정기' in r['정답']}
TREATY = re.compile(r'(조약|약조|협정|늑약|각서|의정서|장정)$')
LAW    = re.compile(r'(법$|령$|헌법|칙령|조칙|법전|대전$)')
IDEA   = re.compile(r'(교$|학$|론$|설$|주의$|사상$|신앙$)')
MOVE   = re.compile(r'운동$')                      # 국채 보상 운동 같은 지속적 활동
ALIAS  = {'추사':'김정희', '목은':'이색', '남명':'조식', '몽양':'여운형'}   # 호·별칭
def refine(k, top):
    """대분류만 아는 상태에서 이름으로 하위를 좁혀 본다"""
    if top == '제도':
        if TREATY.search(k): return '제도>조약'
        if LAW.search(k): return '제도>법령'
        if ORG.search(k): return '제도>기구'
        return '제도'
    if top == '사건' and MOVE.search(k): return '사건>활동'
    if top == '시대':
        if k in GOV: return '시대>정권'
        return '시대'
    g = OLD.get(G.guess(k), '')
    return g if g.startswith(top + '>') else top
def decide(k):
    if k in HAND: return HAND[k], '손'
    if k in ALIAS: return '인물>별칭', '사전'
    if k in PILOT: return PILOT[k], '직접'
    if k in T: return refine(k, OLD.get(T[k], '사건').split('>')[0]) if OLD.get(T[k],'').startswith('제도') else OLD.get(T[k], '사건'), '직접'
    if k in PEOPLE: return '인물', '사전'
    if k in GOV:    return '시대>정권', '사전'
    if k in PLACES: return '장소>지역', '사전'
    if k in STATES: return '단체>국가', '사전'
    if k in ALLAGES:return '시대', '사전'
    c = ans.get(k)
    if c:
        t = c.most_common(1)[0][0]
        return (refine(k, t) if '>' not in t else t), '답'
    if TREATY.search(k): return '제도>조약', '이름'
    if IDEA.search(k) and len(k) <= 6: return '문화>사상', '이름'
    g = OLD.get(G.guess(k), '')
    if g: return ('사건>활동' if (g == '사건' and MOVE.search(k)) else g), '이름'
    return ('사건>활동' if MOVE.search(k) else '미분류'), '못정함'
changed = 0
for r in allr:
    t, how = decide(r['고유 키워드'])
    if r['키워드 타입'] != t: r['키워드 타입'] = t; changed += 1
for (s,w), rs in files.items():
    with open(f"{B}/{s}{w}.csv", "w", encoding="utf-8-sig", newline="") as fp:
        wr = csv.DictWriter(fp, fieldnames=list(rs[0].keys())); wr.writeheader(); [wr.writerow(r) for r in rs]
kw = {r['고유 키워드'] for r in allr}
tp = collections.Counter(decide(k)[0] for k in kw)
by = collections.Counter(decide(k)[1] for k in kw)
print(f"타입 재산정 {changed}행 / 키워드 {len(kw)}개   출처: " + ", ".join(f"{k} {v}" for k,v in by.most_common()))
for k, v in tp.most_common(): print(f"   {k:10s} {v:5d}")
