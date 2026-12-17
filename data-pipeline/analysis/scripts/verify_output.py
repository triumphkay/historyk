#!/usr/bin/env python3
"""빌드 결과(output/*.json · historyk.db)의 불변식을 한 번에 검사한다 (정리 1단계, 12-17).
build_all.sh 맨 끝에서 돈다. 어기면 종료 코드 1. `--update-baseline` 은 카드 수 기준(analysis/output-baseline.json)을 새로 쓴다.
기준과 5% 넘게 다르면 경고만 한다(실패 아님) — 일부러 바꾼 것인지 확인하라는 뜻이다."""
import json,os,sqlite3,sys,collections
os.chdir(os.path.join(os.path.dirname(__file__),'..','..'))
O='output/'; bad=[]; warn=[]
def L(n): return json.load(open(O+n+'.json',encoding='utf-8'))
cards=L('cards')['cards']; imgs=L('image_cards')['cards']; dis=L('distractors')['cards']; qs=L('questions')['cards']
ids=[c['card_id'] for c in cards]+[c['card_id'] for c in imgs]
dup=[k for k,v in collections.Counter(ids).items() if v>1]
if dup: bad.append(f'card_id 중복 {len(dup)}: {dup[:3]}')
for c in cards:
    if not c.get('answers'): bad.append(f"정답 없음: {c['keyword']}")
for cid in ids:
    if cid not in dis: bad.append(f'오답 항목 없음: {cid}')
    if cid not in qs: bad.append(f'질문 항목 없음: {cid}')
few=same=0
PRE={'구석기','신석기','청동기','철기'}  # 선사 시대 넷뿐이라 오답이 3개가 정상이다
for cid,d in dis.items():
    for a,v in d.get('answers',{}).items():
        names=[o['name'] for o in v.get('options',[])]
        if a in names: same+=1
        if len(set(names))!=len(names): bad.append(f'오답 중복 {cid} {a}')
        q=(qs.get(cid) or {}).get(a) or {}
        if q.get('asked') and len(names)<(3 if a in PRE else 4): few+=1; bad.append(f'오답 4개 미만 {cid} {a} ({len(names)})')
if same: bad.append(f'정답이 오답에 섞임 {same}건')
for c in imgs:
    if not c.get('files'): bad.append(f"이미지 파일 없음: {c['image']}")
    for f in c.get('files',[]):
        if not os.path.exists('sources/images/'+f): bad.append(f"이미지 파일 없음: {c['image']} {f}")
db=sqlite3.connect(O+'historyk.db')
if db.execute('pragma integrity_check').fetchone()[0]!='ok': bad.append('DB 무결성 실패')
n_db=db.execute('select count(*) from cards').fetchone()[0]
if n_db!=len(ids): bad.append(f'DB cards {n_db} ≠ json {len(ids)}')
for (f,) in db.execute('select distinct file from card_images'):
    if not os.path.exists('sources/images/'+f): bad.append(f'DB 이미지 파일 없음 {f}')
cur=dict(cards=len(cards),image_cards=len(imgs),distractor_rows=db.execute('select count(*) from distractors').fetchone()[0],card_images=db.execute('select count(*) from card_images').fetchone()[0])
B='analysis/output-baseline.json'
if '--update-baseline' in sys.argv: json.dump(cur,open(B,'w'),indent=2); print('기준 갱신',cur)
elif os.path.exists(B):
    base=json.load(open(B))
    for k,v in cur.items():
        if base.get(k) and abs(v-base[k])/base[k]>0.05: warn.append(f'{k}: 기준 {base[k]} → {v}')
for w in warn: print('경고',w)
for b in bad[:30]: print('실패',b)
print(f"출력 검사 {'실패 %d건'%len(bad) if bad else '통과'} · {cur}")
sys.exit(1 if bad else 0)
