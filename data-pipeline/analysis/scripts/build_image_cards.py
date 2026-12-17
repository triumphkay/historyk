# 3형 이미지 카드 (PROJECT.md 4.5·5.3, F-5). 이미지형식 문항의 `(이미지 - 이름)` 선택지에서 걷는다.
#  - 이미지마다 ① 이름 카드 (이미지 → 이름) 
#  - ② 그 이름이 제시 키워드인 글 카드(output/cards.json)의 정답 중 이미지만 보고 답할 수 있는 것: 국가(단체 > 국가) · 시대(2형 시기) · 인물(작가 등)
#    "이름을 모르면 시대·국가도 물을 수 없다" — ②는 ① 다음에 낸다 (order)
#  - 이미지 파일은 자리 번호로 짝짓는다: sources/images/i{회차}{문항:02}{선택지:02}.png
# 결과: output/image_cards.json · 보고 analysis/_scratch/image-cards-report.txt
import json,glob,re,os,sys,hashlib,collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
cards=json.load(open('output/cards.json',encoding='utf-8'))['cards']
REG={}
for l in open('analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: REG[p[0]]=p[1]
nz=lambda s:re.sub(r'\s+','',s)
bykw=collections.defaultdict(list)
for c in cards: bykw[nz(c['keyword'])].append(c)
img=collections.OrderedDict(); miss=[]
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        if q.get('form')!='이미지형식' or q.get('type')=='수집 제외': continue
        for i,o in enumerate(q['options']):
            m=re.match(r'(?:\([가-마]\)\s*)?\(이미지 - (.+)\)$',o.strip())   # 68-49 처럼 앞에 (가)~(마) 가 붙은 선택지도 (11-18)
            if not m: continue
            nm=m.group(1).strip()
            fn=f"i{rd}{q['number']:02d}{i+1:02d}.png"
            e=img.setdefault(nz(nm),dict(name=nm,files=[],sources=[]))
            e['sources'].append(dict(exam=rd,no=q['number'],option=i+1,side='정답' if i+1==q.get('answer') else '오답',score=q.get('score') or 1))
            if os.path.exists('sources/images/'+fn): e['files'].append(fn)
            else: miss.append(f"{rd}-{q['number']} ⑤{i+1} {nm} {fn}")
# H-18 (K 12-07): 같은 유물의 똑같은 사진은 한 장으로 합친다 — hardcodes/image-same.json (각 묶음의 첫 파일이 대표)
SAME=json.load(open('hardcodes/image-same.json',encoding='utf-8'))['묶음']
for e in img.values():
    rep={f:g[0] for g in SAME.get(e['name'],[]) for f in g}
    def top(f):  # 묶음이 겹치면(나중 묶음이 우선) 대표를 끝까지 따라간다
        for _ in range(10):
            if rep.get(f,f)==f: break
            f=rep[f]
        return f
    e['files']=list(dict.fromkeys(top(f) for f in e['files']))
out=[]; R=collections.Counter(); noname=[]
for k,e in img.items():
    cat=REG.get(e['name']) or None   # 이름 카드의 분류는 이름 자신의 것 — 글 카드 정답의 분류(국가·인물)를 쓰면 안 된다 (11-13)
    base=dict(image=e['name'],files=e['files'],sources=e['sources'])
    out.append(dict(base,card_id=hashlib.sha1(f"img|{e['name']}|이름".encode()).hexdigest()[:12],ask='이름',order=1,answers=[e['name']],category=cat or '문화 > 유산',
        review_keys={e['name']:f"img|{e['name']}|이름|{e['name']}"}))   # K 판정 키 (K 11-17) — card_id 와 달리 분류가 바뀌어도 그대로
    R['이름']+=1
    for c in bykw.get(k,[]):
        top=(c['category'] or '')
        if c['cond']=='시기': ask='시대'
        elif top.startswith('단체 > 국가'): ask='국가'
        elif top.startswith('인물'): ask='인물'
        else: R['이미지로 못 묻는 글 카드(지역·사건 등)']+=1; continue
        out.append(dict(base,card_id=hashlib.sha1(f"img|{e['name']}|{ask}|{c['card_id']}".encode()).hexdigest()[:12],ask=ask,order=2,
            answers=[a.get('display',a['name']) for a in c['answers']],accept=sorted({x for a in c['answers'] for x in a.get('accept',[a['name']])}),category=c['category'],text_card=c['card_id'],
            review_keys={a.get('display',a['name']):f"img|{e['name']}|{ask}|{a.get('display',a['name'])}" for a in c['answers']}))
        R[ask]+=1
    if not bykw.get(k): noname.append(e['name'])
# D-6 학습 제외·중요도 — 글 카드(build_cards.py)와 같은 규칙. 이미지 카드는 그 이미지가 나온 자리로 센다
LATEST=max(s['exam'] for c in cards for s in c['sources'])   # 글 카드(build_cards.py)와 같은 기준 — 가장 큰 회차 (K 11-25)
for o in out:
    srcs=o['sources']; qs={(x['exam'],x['no']) for x in srcs}
    o['excluded']='오답으로 한 번만 등장' if len(qs)==1 and all(x['side']=='오답' for x in srcs) else ''
    o['importance']=round(sum((1.0 if x['side']=='정답' else 0.5)*0.5**((LATEST-x['exam'])/20)*x['score'] for x in srcs)*(1+0.1*len({x['exam'] for x in srcs})),3)
R['학습 제외(오답 한 번)']=sum(1 for o in out if o['excluded'])
json.dump(dict(built=__import__('datetime').date.today().isoformat(),count=len(out),cards=out),open('output/image_cards.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
L=[f"이미지 {len(img)}개 → 3형 카드 {len(out)}장 {dict(R)}",f"이미지 파일 없는 자리 {len(miss)}",f"글 카드가 없어 이름만 묻는 이미지 {len(noname)}"]+['  '+m for m in miss]+['[이름만]']+['  '+n for n in noname]
os.makedirs('analysis/_scratch',exist_ok=True); open('analysis/_scratch/image-cards-report.txt','w',encoding='utf-8').write('\n'.join(L)+'\n')
print('\n'.join(L[:3]))
