"""검토 웹 기록(review_edits.json)을 지금 카드에 맞춘다.
   파이프라인에서 이름·요구조건·정답을 바꾸면 기록의 '원래 모습'이 더 이상 맞지 않아
   review_edits.py 가 멈춘다. 이 스크립트가 매핑 ID 로 짝을 찾아 기록을 옮겨 준다.
   (사람이 남긴 상태·메모·이력은 그대로 둔다)"""
import csv, json, os, shutil, datetime
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
P = f"{B}/analysis/review_edits.json"
F = ('키워드','행위','타입','요구조건','세부','정답','연월일')
ident = lambda r: (r['키워드'], r.get('행위','') or '', r['요구조건'], r['정답'])
rows = []
for fn in ('all.csv','all_wrong.csv'):
    rows += list(csv.DictReader(open(f"{B}/sources/original/{fn}", encoding='utf-8-sig')))
# 카드가 합쳐져 같은 카드를 가리키는 기록이 둘 이상이면 하나로 모은다
def merge_dupes(E, rows):
    import collections
    hit = collections.defaultdict(list)
    for k, e in E.items():
        mp = set(e.get('maps', []))
        for r in rows:
            m = set(r['매핑 ID'].split())
            if m & mp and ident(r) in (ident(e['before']), ident(e.get('after') or e['before'])):
                hit[ident(r)].append(k); break
    merged = 0
    for key, ks in hit.items():
        if len(ks) < 2: continue
        ks.sort(key=lambda k: -len(E[k].get('history', [])))
        keep, rest = ks[0], ks[1:]
        for k in rest:
            e = E.pop(k)
            E[keep]['maps'] = sorted(set(E[keep].get('maps', [])) | set(e.get('maps', [])))
            E[keep]['history'] = (E[keep].get('history', []) + e.get('history', []))
            n1, n2 = (E[keep].get('note') or '').strip(), (e.get('note') or '').strip()
            if n2 and n2 not in n1: E[keep]['note'] = (n1 + '\n' + n2).strip()
            if e.get('status') == '재검토': E[keep]['status'] = '재검토'
            merged += 1
    return merged

d = json.load(open(P, encoding='utf-8')); E = d['entries']
cur = {ident(r): r for r in rows}
moved = []
widened = 0        # 출처가 합쳐져 기록의 범위를 넓힌 건수 (이걸 안 세면 아래에서 파일을 안 쓴다)
for k, e in E.items():
    if ident(e['before']) in cur or ident(e.get('after') or e['before']) in cur:
        mp = set(e['maps'])
        for r in rows:                      # 출처가 합쳐졌으면 범위를 넓힌다
            m = set(r['매핑 ID'].split())
            if m & mp and ident(r) in (ident(e['before']), ident(e.get('after') or e['before'])) and m - mp:
                e['maps'] = sorted(m | mp); widened += 1
        continue
    cand = [r for r in rows if set(r['매핑 ID'].split()) & set(e['maps'])]
    if not cand: continue
    # 같은 카드가 정답덱·오답풀 양쪽에 있으면 두 줄로 잡힌다 — 갈라진 게 아니므로 신원으로 합쳐 센다
    import collections as _c
    byid = _c.defaultdict(list)
    for r in cand: byid[ident(r)].append(r)
    ov = {k: len({m for r in v for m in r['매핑 ID'].split()} & set(e['maps'])) for k, v in byid.items()}
    order = sorted(ov, key=lambda k: -ov[k])
    if len(order) > 1 and ov[order[0]] == ov[order[1]]:
        continue                            # 정말 둘로 갈라졌고 겹침도 같으면 사람이 확인
    r = byid[order[0]][0]
    old = dict(e['before'])
    for tgt in (e['before'], e.get('after')):
        if tgt:
            for f in F: tgt[f] = r.get(f, tgt.get(f))
    # 같은 카드가 정답덱·오답풀 양쪽에 있으면 두 줄이다 — 양쪽 출처를 모두 합친다
    e['maps'] = sorted(set(e['maps']) | {m for x in byid[order[0]] for m in x['매핑 ID'].split()})
    moved.append((ident(old), ident(r)))
# --- 없어진 카드의 기록은 보관함으로 -----------------------------------------
# override.py 의 DROP 으로 카드를 지우면 그 카드를 가리키던 검토 기록이 갈 곳을 잃어
# review_edits.py 가 "원본에서 찾지 못한 수정 카드" 로 멈춘다. 지우지 않고 옮겨 둔다.
ALLMAPS = set()
for r in rows: ALLMAPS |= set(r['매핑 ID'].split())
dropped = [k for k, e in E.items()
           if e.get('maps') and not (set(e['maps']) & ALLMAPS)
           and not (ident(e['before']) in cur or ident(e.get('after') or e['before']) in cur)]
if dropped:
    arc = d.setdefault('dropped', {})
    for k in dropped: arc[k] = E.pop(k)

# --- 타입 맞춤 -------------------------------------------------------------
# 타입의 기준은 analysis/types_hand.json 이다. 검토 웹 기록이 들고 있는 옛 타입이
# 카드에 되씌워지지 않도록, 기록의 타입을 지금 카드 타입으로 새로 고친다.
# 다만 웹에서 사람이 타입을 직접 바꾼 기록(before != after)은 손수 정한 값이므로
# types_hand.json 으로 옮겨 적어 둔다(다음 재실행부터 그 키워드 전체에 적용).
TH = f"{B}/analysis/types_hand.json"
th = json.load(open(TH, encoding='utf-8'))
RH = f"{B}/analysis/req_hand.json"
rh = json.load(open(RH, encoding='utf-8'))
card_of = {}
for k, e in E.items():
    mp = set(e.get('maps', []))
    for r in rows:
        if (set(r['매핑 ID'].split()) & mp or not mp) and ident(r) in (ident(e['before']), ident(e.get('after') or e['before'])):
            card_of[k] = r; break
promoted, refreshed = {}, 0
for k, e in E.items():
    r = card_of.get(k)
    if not r: continue
    a = e.get('after') or e['before']
    if e['before']['타입'] != a['타입']:          # 웹에서 손수 바꾼 타입
        if th.get(a['키워드']) != a['타입']:
            th[a['키워드']] = a['타입']; promoted[a['키워드']] = a['타입']
    elif a['타입'] != r['타입']:                   # 기록이 들고 있던 옛 타입
        e['before']['타입'] = a['타입'] = r['타입']; refreshed += 1
    rk = f"{a['키워드']}|{a['요구조건']}|{a['정답']}"
    if rk in rh:                                  # req_hand.json 이 기준이면 기록을 거기에 맞춘다
        if a['세부'] != rh[rk]: e['before']['세부'] = a['세부'] = rh[rk]; refreshed += 1
    elif e['before']['세부'] != a['세부'] and a['세부'] not in ('', '-'):   # 웹에서 손수 바꾼 세부
        rh[rk] = a['세부']; promoted[rk] = a['세부']
    elif a['세부'] != r['세부']:                   # 기록이 들고 있던 옛 세부
        e['before']['세부'] = a['세부'] = r['세부']; refreshed += 1
    # 행위의 기준은 act_hand.json 이다. 사람이 웹에서 바꾼 것(before != after)은 웹이 act_hand 에
    # 직접 적으므로, 여기서는 기록이 들고 있던 옛 행위만 지금 카드 값으로 새로 고친다.
    if e['before'].get('행위','') == a.get('행위','') and a.get('행위','') != (r.get('행위') or ''):
        e['before']['행위'] = a['행위'] = r.get('행위') or ''; refreshed += 1
if promoted:
    json.dump(dict(sorted(th.items())), open(TH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(dict(sorted(rh.items())), open(RH, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

m2 = merge_dupes(E, rows)
if moved or m2 or refreshed or dropped or widened:
    shutil.copyfile(P, P + '.bak-' + datetime.date.today().isoformat())
    json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(f"보관함으로 옮긴 기록 {len(dropped)}건") if dropped else None
print(f"검토 기록 맞춤 {len(moved)}건 / 합친 기록 {m2}건 / 타입 갱신 {refreshed}건 / 출처 범위 넓힘 {widened}건")
if promoted:
    print('   hand 파일로 옮긴 손수정(다음 재실행부터 적용):', promoted)
for a, b in moved[:10]: print('   ', a, '->', b)
