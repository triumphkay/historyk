# -*- coding: utf-8 -*-
"""충돌 키워드를 후보 답 하나로 통일했을 때 21개 회차 검증이 유지되는지 실험."""
import json, os, csv, collections, copy, itertools, vcore
H = os.path.expanduser
B = H("~/mnt/historyk/data-pipeline/sources/original")
S = list(range(57, 78))
BASE = {s: json.load(open(H(f"~/hk/conv_{s}.json"), encoding="utf-8")) for s in S}
base_ok = {s: vcore.verify(s, BASE[s])[0] for s in S}

REQ = {r['매핑 ID']: r['표준 요구조건'] for s in S
       for r in csv.DictReader(open(f"{B}/{s}.csv", encoding="utf-8-sig"))}
rows = [(s, r) for s in S for r in csv.DictReader(open(f"{B}/{s}.csv", encoding="utf-8-sig"))]
g = collections.defaultdict(set)
for s, r in rows:
    if r['고유 키워드'] != r['정답']: g[(r['고유 키워드'], r['표준 요구조건'])].add(r['정답'])
conf = {k: sorted(v) for k, v in g.items() if len(v) > 1}

def apply(hint, val):
    """모든 회차에서 그 힌트를 가진 항목의 답을 val 로 바꾼 사본을 만든다."""
    out = {}
    for s in S:
        d = copy.deepcopy(BASE[s]); touched = False
        for q in d:
            for x in q.get('passage', []) + q.get('targets', []) + (q.get('timeline') or []) + q['options']:
                if x.get('hint') == hint and 'answer' in x:
                    if x['answer'] != val: x['answer'] = val; touched = True
        out[s] = (d, touched)
    return out

print(f"충돌 {len(conf)}건 실험\n")
for (hint, req), cands in sorted(conf.items()):
    tests = list(cands) + ['·'.join(cands)]
    good = []
    for v in tests:
        mod = apply(hint, v); okall = True
        for s in S:
            d, t = mod[s]
            if not t: continue
            if vcore.verify(s, d)[0] != base_ok[s]: okall = False; break
        if okall: good.append(v)
    mark = "확정가능" if len(good) == 1 else ("병기만" if good and good[-1] == '·'.join(cands) and len(good) == 1 else "")
    print(f"■ {hint} [{req}]")
    print(f"   후보 {cands}")
    print(f"   검증 유지되는 값: {good if good else '없음'}")
