# -*- coding: utf-8 -*-
"""키워드 전체 검토 웹에서 정한 '과다 추출' 판정을 데이터에 반영한다.
   판정 방법: 해당 카드 메모 맨 앞에 '제외' 라고 적으면 학습에서 뺀다. 그 밖이면 유지.
   - 제외 -> analysis/exclude_hand.json (카드는 남고 문제만 안 나온다. 연표·커버리지는 그대로)
   - 판정한 카드는 검토 웹에서 '확인 완료' 로 내린다
   먼저 hinttrim.py 를 돌려 analysis/HINT_TRIM.csv (후보 목록) 를 만들어 둬야 한다."""
import csv, json, os, collections
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
CAND = f"{B}/analysis/HINT_TRIM.csv"
if not os.path.exists(CAND): raise SystemExit("먼저 hinttrim.py 를 돌려 주세요")
cands = list(csv.DictReader(open(CAND, encoding='utf-8-sig')))
SP = f"{B}/analysis/review_edits.json"; d = json.load(open(SP, encoding='utf-8')); E = d['entries']
byid = {}
for k, e in E.items():
    for v in (e['before'], e.get('after') or e['before']):
        byid[(v['키워드'], v['요구조건'], v['정답'])] = (k, e)
XP = f"{B}/analysis/exclude_hand.json"
ex = json.load(open(XP, encoding='utf-8')) if os.path.exists(XP) else []
have = {(x['키워드'], x.get('요구조건'), x.get('정답')) for x in ex}
n = collections.Counter(); added = []
for c in cands:
    k3 = (c['뺄 단서'], c['요구조건'], c['정답'])
    hit = byid.get(k3)
    if not hit: n['기록없음'] += 1; continue
    key, e = hit
    note = (e.get('note') or '').strip()
    if note.startswith('[과다추출]'): n['아직 안 봄'] += 1; continue
    if note.startswith('제외'):
        if k3 not in have:
            ex.append({"키워드": k3[0], "요구조건": k3[1], "정답": k3[2],
                       "사유": f"과다 추출 — {c['회차']}회 {int(c['문항'])}번에서 '{c['남길 단서']}' 와 같은 정답 (K 제외)"})
            have.add(k3); added.append(k3[0])
        n['제외'] += 1
    else:
        n['유지'] += 1
    e['status'] = '확인 완료'
json.dump(ex, open(XP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
json.dump(d, open(SP, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"과다 추출 판정 {dict(n)} / 학습제외에 새로 넣은 카드 {len(added)}장")
if added: print('   ' + ', '.join(added[:12]) + (' …' if len(added) > 12 else ''))
