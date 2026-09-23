"""카드에 사진 연결 (build_all 다음 단계)
- 사진 파일 i+회차2+문항2+보기2 (00=지문) ↔ 매핑 ID 회차2+문항2+위치1(+순번2)
- all.csv / all_wrong.csv 에 '출제형태'(텍스트만/이미지만/둘 다), '이미지'(대표 사진) 칸 추가
- 보기 이름이 곧 정답이라 자기참조로 빠졌던 보기 사진은 '[사진] + 문화유산 명칭 → 유물명' 카드로 새로 만든다
  (그 문항 정답이었으면 all.csv, 아니면 all_wrong.csv)"""
import csv,json,os,re,collections
H=os.path.expanduser
B=H('~/mnt/historyk/data-pipeline');O=f'{B}/sources/original';IMG=f'{B}/sources/images'
_src=open(H('~/hk/mkcsv.py')).read().splitlines()
_ns={};exec(chr(10).join(l for l in _src if l.startswith(('REQ=','TIME='," '"))),_ns)
REQ,TIME=_ns['REQ'],_ns['TIME']   # mkcsv 와 같은 요구조건 규칙
N=lambda t:re.sub(r'\s','',t or '')
# 원본 사진 -> 대표 사진 / 유물명
REP={};NAME={}
for r in csv.DictReader(open(f'{IMG}/IMAGE_MAP.csv',encoding='utf-8-sig')):
    for f in r['전체'].split(): REP[f]=r['대표파일'];NAME[f]=r['유물명']
V={};ANS={}
for s in range(57,78):
    d=json.load(open(f'{B}/analysis/verified/{s}.json'));d=d['questions'] if isinstance(d,dict) else d;V[s]={x['number']:x for x in d}
    ANS[s]={q['number']:q.get('answer') for q in json.load(open(f'{O}/{s}.json'))}
occ={}   # (s,q,n) -> 원본파일
for f in os.listdir(IMG):
    m=re.fullmatch(r'i(\d\d)(\d\d)(\d\d)\.\w+',f)
    if m: occ[tuple(map(int,m.groups()))]=f
def hint(s,q,n):
    x=V[s][q]
    if n==0: return None
    return [o for o in x['options'] if o['n']==n][0]
used=collections.Counter()
def link(row):
    ids=row['매핑 ID'].split();im=[]
    for mid in ids:
        s,q,slot=int(mid[:2]),int(mid[2:4]),int(mid[4])
        f=occ.get((s,q,slot))
        if not f: continue
        if slot==0 and N(NAME[f])!=N(row['키워드']): continue   # 지문 사진은 그 이름의 키워드만
        im.append(f);used[f]+=1
    tx=len(ids)-len(im)
    row['출제형태']='텍스트만' if not im else ('이미지만' if tx==0 else '둘 다')
    row['이미지']=collections.Counter(REP[f] for f in im).most_common(1)[0][0] if im else ''
    return row
decks={}
for fn in ['all.csv','all_wrong.csv']:
    rows=[link(r) for r in csv.DictReader(open(f'{O}/{fn}',encoding='utf-8-sig'))]
    decks[fn]=rows
# 문화유산 명칭 카드
name_cards={'all.csv':collections.OrderedDict(),'all_wrong.csv':collections.OrderedDict()}
for (s,q,n),f in sorted(occ.items()):
    if used[f] or n==0: continue
    o=hint(s,q,n);x=V[s][q]
    fn='all.csv' if ANS[s].get(q)==n else 'all_wrong.csv'
    if N(o.get('hint'))==N(o.get('answer')):
        key=('문화유산 명칭',NAME[f])                     # 사진 → 유물 이름
    else:                                                # 키워드가 정답을 품어서(농경문 청동기→청동기) 빠졌던 보기
        req='해당 시대/국가' if x['form'] in TIME else REQ.get(x['asks'],'해당 시대/국가')
        key=(req,o['answer'])
    e=name_cards[fn].setdefault(key,{'ids':[],'reps':collections.Counter()})
    e['ids'].append(f'{s}{q:02d}{n}01');e['reps'][REP[f]]+=1;used[f]+=1
for fn,g in name_cards.items():
    rows=decks[fn];pre='K' if fn=='all.csv' else 'W';start=len(rows)
    for i,((req,nm),e) in enumerate(sorted(g.items()),1):
        sb={'문화유산/양식':'유산','해당 시대/국가':'선사' if nm in ('구석기','신석기','청동기','철기') else '나라'}.get(req,'-')
        if req == '해당 시대/국가':                       # 2026-09-23: 나라/시대로 가른다
            req, sb = ('해당 시대', '선사') if sb == '선사' else ('해당 국가', '-')
        rows.append({'고유넘버':f'{pre}{start+i:04d}','키워드':'[사진]','타입':'문화>유산','요구조건':req,'세부':sb,
                     '정답':nm,'연월일':'','매핑 ID':' '.join(e['ids']),'출제형태':'이미지만','이미지':e['reps'].most_common(1)[0][0]})
    FN=list(rows[0].keys())
    with open(f'{O}/{fn}','w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=FN);w.writeheader();w.writerows(rows)
    c=collections.Counter(r['출제형태'] for r in rows)
    print(f"{fn}: 사진 카드 {c['이미지만']+c['둘 다']}장 (이미지만 {c['이미지만']}, 둘 다 {c['둘 다']}) / [사진] 카드 {len(g)}장 추가 → 총 {len(rows)}장")
left=[f for f in occ.values() if not used[f]]
print('연결 안 된 사진',len(left),sorted(left))
