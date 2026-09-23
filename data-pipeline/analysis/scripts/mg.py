# -*- coding: utf-8 -*-
import csv, os, re, sys, collections
H = os.path.expanduser
SES = [int(x) for x in sys.argv[1:]]
P = lambda s: H(f"~/hk/{s}.csv")
W = lambda s: H(f"~/hk/{s}_오답.csv")
R = {s: list(csv.DictReader(open(P(s), encoding="utf-8-sig"))) for s in SES}
RW = {s: list(csv.DictReader(open(W(s), encoding="utf-8-sig"))) for s in SES}
rows = [r for s in SES for r in R[s]] + [r for s in SES for r in RW[s]]
# 1) 표기 통일 (정답)
sys.path.insert(0, H("~/hk"))
from norm import normalize
n1 = 0
for r in rows:
    v = normalize(r['정답'], r.get('연월일'))
    if v != r['정답']: r['정답'] = v; n1 += 1
# 2) 키워드 병합: (요구조건, 정답) 이 같고 한쪽 낱말이 다른 쪽에 모두 들어있을 때만
SUF = ('설치','설립','창건','창설','축조','편찬','저술','간행','발행','창간','발간','제정','반포',
       '시행','실시','조직','결성','개최','체결','개통','개척','파견','건립','조성','제작','배포',
       '지급','선포','수립','공포','발표','조인','개설','설정','운영','도입','완성')
import evt
BLOCK=evt.blocker(rows)
def tok(s): return frozenset(t for t in re.split(r'[\s·,]+', s) if t)
g = collections.defaultdict(set)
for r in rows: g[(r['표준 요구조건'], r['정답'])].add(r['고유 키워드'])
ren = {}
for k, ws in g.items():
    ws = sorted(ws, key=lambda x: (len(x), x))
    for i, a in enumerate(ws):
        for b in ws[i+1:]:
            if a == b or not a: continue
            ta, tb = tok(a), tok(b)
            if ta == tb: continue                      # 낱말 순서만 다른 경우는 뜻이 뒤집힐 수 있어 제외
            if not (ta < tb): continue
            extra = [t for t in re.split(r'[\s·,]+', b) if t and t not in ta]
            if all(t in SUF for t in extra) and b.startswith(a):
                if BLOCK(b, a): continue        # 서로 다른 사건이면 합치지 않는다
                ren.setdefault(b, a)
for a, b in list(ren.items()):
    while b in ren and ren[b] != b: b = ren[b]
    ren[a] = b
n2 = 0
for r in rows:
    if r['고유 키워드'] in ren:
        r['고유 키워드'] = ren[r['고유 키워드']]; n2 += 1
FN = ['매핑 ID','고유 키워드','키워드 타입','표준 요구조건','정답','연월일','상태','비고']
def dump(p, data):
    with open(p, "w", encoding="utf-8-sig", newline="") as fp:
        w = csv.DictWriter(fp, fieldnames=FN); w.writeheader(); [w.writerow(r) for r in data]
for s in SES:
    dump(P(s), R[s]); dump(W(s), RW[s])
print(f"정답 표기 통일 {n1}행 / 키워드 병합 {len(ren)}쌍 {n2}행")
for a, b in sorted(ren.items())[:40]: print(f"   {a}  ->  {b}")
