import csv,os,collections,sys
H=os.path.expanduser
SES=[int(x) for x in sys.argv[1:]]
R={s:list(csv.DictReader(open(H(f"~/hk/{s}.csv"),encoding="utf-8-sig"))) for s in SES}
allr=[(s,r) for s in SES for r in R[s]]
d=collections.defaultdict(set)
for s,r in allr:
    if r['고유 키워드']!=r['정답']:   # 힌트와 답이 같은 행은 카드 구실을 못하므로 충돌 판정에서 제외
        d[(r['고유 키워드'],r.get('행위') or '',r['표준 요구조건'])].add(r['정답'])
def prefix(v):
    v=sorted(v,key=len); return all(b.startswith(a) for a,b in zip(v,v[1:]))
hold={k:('상세도 차이' if prefix(v) else '답이 갈림') for k,v in d.items() if len(v)>1}
MAN={}
NOTE={(70,33,None):'한성 사범 학교만 1895년 이후 존속 — 문맥상 정답 확정',
      (75,21,None):'고려 여진과 조선 여진이 갈리나 답은 여진으로 확정'}
# 키워드 자체가 두 실체를 모두 가리키는 것이 사실로 확인된 경우 — 회차별로 답이 다른 것이 정상
KWNOTE={('총사령관 지청천','소속 단체/부대'):
          '문항별 정답은 하나씩이나 회차에 따라 갈림 — 한국광복군 5문항(충칭·임시정부), 한국 독립군 2문항(만주). 지청천이 두 부대 총사령을 모두 지냄. 이 힌트가 지문의 유일한 단서인 4문항은 모두 한국광복군',
        ('고창 전투','해당 시대'):
          '문항별 정답은 하나씩이나 회차에 따라 갈림 — 고려 태조(승자) / 신라 경순왕(같은 시기). 병기하면 71회가 깨져 구분 유지',
        ('한중 연합 전선','소속 단체/부대'):
          '문항별 정답은 하나씩이나 회차에 따라 갈림 — 조선혁명군 3문항, 한국 독립군 2문항. 두 부대 모두 한중연합작전을 폄',
        ('7재 개설','해당 제도/기구'):
          '세부가 다름 — 국자감(기구, 5문항) / 관학진흥책(제도, 71회). 7재는 예종의 관학 진흥책으로 국자감에 둔 것 (타입 검토 2026-09-22, K 확인 / 2026-09-23 이름을 7재 개설 로 통일)'}
for s,r in allr:
    k=(r['고유 키워드'],r['표준 요구조건']); kc=(r['고유 키워드'],r.get('행위') or '',r['표준 요구조건']); q=int(r['매핑 ID'][2:4])
    st,note='검토됨',''
    if (s,q,None) in NOTE: st,note='확인',NOTE[(s,q,None)]
    elif (s,q,None) in MAN: st,note='보류',MAN[(s,q,None)]
    elif (s,q,r['고유 키워드']) in MAN: st,note='보류',MAN[(s,q,r['고유 키워드'])]
    elif k in KWNOTE: st,note='확인',KWNOTE[k]
    elif kc in hold:
        st='보류' if hold[kc]=='답이 갈림' else '확인'
        note=f"{hold[kc]}: {' / '.join(sorted(d[kc]))}"
    r['상태'],r['비고']=st,note
for s in SES:
    fn=list(R[s][0].keys())
    with open(H(f"~/hk/{s}.csv"),"w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=fn); w.writeheader(); [w.writerow(r) for r in R[s]]
    import shutil
    shutil.copy(H(f"~/hk/{s}.csv"),H(f"~/mnt/historyk/data-pipeline/sources/original/{s}.csv"))
    wp=H(f"~/hk/{s}_오답.csv")
    wr=list(csv.DictReader(open(wp,encoding="utf-8-sig")))
    for x in wr: x['상태'],x['비고']='검토됨',''
    with open(wp,"w",encoding="utf-8-sig",newline="") as fp2:
        w2=csv.DictWriter(fp2,fieldnames=fn); w2.writeheader(); [w2.writerow(x) for x in wr]
    shutil.copy(wp,H(f"~/mnt/historyk/data-pipeline/sources/original/{s}_오답.csv"))
c=collections.Counter(r['상태'] for s,r in allr); print("상태:",dict(c))
out=[];seen=set()
for s,r in allr:
    if r['상태']!='보류': continue
    k=(r['고유 키워드'],r['비고'])
    if k in seen: continue
    seen.add(k); out.append({'회차':s,'매핑 ID':r['매핑 ID'],'고유 키워드':r['고유 키워드'],
        '표준 요구조건':r['표준 요구조건'],'정답':r['정답'],'사유':r['비고']})
# 타입을 못 정한 키워드도 같은 파일에 올린다 (사람이 판정해 줄 목록)
W={s_:list(csv.DictReader(open(H(f"~/hk/{s_}_오답.csv"),encoding="utf-8-sig"))) for s_ in SES}
HP=H("~/mnt/historyk/data-pipeline/sources/original/HOLD.csv")
# 채워진 타입은 HOLD.csv 밖으로 옮겨 영구 보관한다.
# HOLD.csv 는 매번 '미분류' 만 다시 쓰기 때문에, 여기 두면 다음 실행에서 지워진다.
import json
HANDP=H("~/mnt/historyk/data-pipeline/analysis/types_hand.json")
HAND=json.load(open(HANDP,encoding="utf-8")) if os.path.exists(HANDP) else {}
if os.path.exists(HP):
    for x in csv.DictReader(open(HP,encoding="utf-8-sig")):
        if x.get('타입','').strip():
            import re as _re; HAND[x['고유 키워드']]=_re.sub(r'\s*>\s*','>',x['타입'].strip())
json.dump(HAND, open(HANDP,"w",encoding="utf-8"), ensure_ascii=False, indent=1, sort_keys=True)
PREV=HAND
both=[(s_,r) for s_ in SES for r in R[s_]]+[(s_,r) for s_ in SES for r in W[s_]]
cnt=collections.defaultdict(set)
for s_,r in both: cnt[r['고유 키워드']].add(s_)
side=collections.defaultdict(set)
for s_ in SES:
    for r in R[s_]: side[r['고유 키워드']].add('정답덱')
    for r in W[s_]: side[r['고유 키워드']].add('오답풀')
seen2=set(); ntype=0
for s_,r in sorted(both, key=lambda x: x[1]['고유 키워드']):
    k=r['고유 키워드']
    if r['키워드 타입']!='미분류' or k in seen2: continue
    seen2.add(k); ntype+=1
    out.append({'회차':s_,'매핑 ID':r['매핑 ID'],'고유 키워드':k,
        '표준 요구조건':r['표준 요구조건'],'정답':r['정답'],
        '사유':'타입 미정', '타입':PREV.get(k,''),
        '회차수':len(cnt[k]), '구분':'양쪽' if len(side[k])>1 else list(side[k])[0]})
out.sort(key=lambda x:(-int(x.get('회차수') or 0), x['고유 키워드']))
p=HP
with open(p,"w",encoding="utf-8-sig",newline="") as fp:
    w=csv.DictWriter(fp,fieldnames=['고유 키워드','타입','회차수','구분','사유','표준 요구조건','정답','회차','매핑 ID'],restval='')
    w.writeheader(); [w.writerow(x) for x in out]
print(f"보류 {len(out)-ntype}건 + 타입 미정 {ntype}건 -> HOLD.csv")

for x in out[:len(out)-ntype]: print(f"   {x['회차']}회 {x['매핑 ID']} {x['고유 키워드'][:18]:20s} {x['사유'][:50]}")
