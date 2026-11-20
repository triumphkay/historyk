import json,glob,re,collections,os
HAN=re.compile(r'[가-힣]')
def inside(k,t):
    """k 가 t 안에 '낱말로' 있는가. 앞뒤가 한글이면 더 긴 낱말의 조각이다 (춘향전 안의 향전)."""
    for m in re.finditer(re.escape(k),t):
        a,b=m.start()-1,m.end()
        if a>=0 and HAN.match(t[a]): continue
        if b<len(t) and HAN.match(t[b]): continue
        return True
    return False
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.makedirs('analysis/_scratch',exist_ok=True)
dt=re.compile(r'\s(?:-\d{1,4}|\d{3,4})년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
def parse(l):
    if ' - ' not in l: return None
    head,tail=l.rsplit(' - ',1)
    m=re.search(r'^(.*?)\[([^\]]*)\]\s*$',head)
    raw=(m.group(1).strip() if m else head.strip()); body=m.group(2) if m else head
    req=None; ks=[]
    for p in body.split(','):
        for seg in p.split(' > '):
            s=seg.strip()
            mr=re.search(r':([^:@]+)',s)
            if mr: req=mr.group(1).strip()
            s=re.split(r'[:@]',s)[0].strip()
            if s: ks.append(s)
    ans=[dt.sub('',a.strip()).strip() for a in tail.split(',') if a.strip()]
    return raw,ks,req,ans
# 판정이 끝난 쌍은 다시 보고하지 않는다 (그대로 두기로 한 것)
OK=set()
for l in open('analysis/scripts/missing_ok.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: OK.add((p[0],p[1]))   # (빠진 키워드, 정답)
Q={}
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        Q[f"{rd}-{q['number']}"]=q
pool=collections.defaultdict(lambda: collections.defaultdict(set))
for qid,q in Q.items():
    if q.get('type')=='수집 제외': continue
    for fld in ('passage-analyze','analyze'):
        for l in [str(x) for x in (q.get(fld) or [])]:
            p=parse(l)
            if not p: continue
            raw,ks,req,ans=p; r=req or q.get('type')
            for a in ans:
                for k in ks: pool[(a,r)][k].add(qid)
A=[];B=[];C=[]
for qid,q in Q.items():
    if q.get('type')=='수집 제외': continue
    r0=q.get('type')
    ps=' \u0001 '.join(q.get('passage') or [])
    opt=q.get('options') or []; stm=q.get('statements') or []; tl=q.get('timeline') or []
    pana=[str(x) for x in (q.get('passage-analyze') or [])]
    panaraw=' \u0001 '.join([parse(l)[0] for l in pana if parse(l)])
    # 선택지/보기/연표 자리: 줄 단위
    for fld,src in (('analyze',opt if q.get('form')!='보기형식' else stm),):
        az=[str(x) for x in (q.get(fld) or [])]
        for i,l in enumerate(az):
            p=parse(l)
            if not p: continue
            raw,ks,req,ans=p; r=req or r0
            line=(src[i] if i<len(src) else '')+' '+raw
            if not ks: continue   # `[]` 빈 대괄호 = 제시 키워드를 만들지 않기로 한 자리 (6.1 연표 규칙)
            for a in ans:
                for k,where in pool[(a,r)].items():
                    if k in ks or not inside(k,line): continue
                    if (k,a) in OK: continue
                    if any(k in x or x in k for x in ks): A.append((qid,i+1,r,a,k,ks))
                    else: B.append((qid,i+1,r,a,k,ks))
    # 지문 자리: 분석된 실제 문구 밖에 있으면 진짜 누락
    done=set()
    for l in pana:
        p=parse(l)
        if p: done.update(p[1])
    for l in pana:
        p=parse(l)
        if not p: continue
        raw,ks,req,ans=p; r=req or r0
        if not ks: continue   # `[]` 빈 대괄호 = 제시 키워드를 만들지 않기로 한 자리
        for a in ans:
            for k,where in pool[(a,r)].items():
                if k in done or not inside(k,ps) or (k,a) in OK: continue
                if inside(k,panaraw) or any(k in x or x in k for x in ks): continue
                C.append((qid,r,a,k,ks,sorted(where)[:2])); done.add(k)
print(f'A 행위 유무로 두 표기가 쓰인 자리: {len(A)}건  (결함이 아니다 — 원문이 행위를 말하는지는 detect_missing_action.py 가 본다. 분해 작업에서 흡수한다)')
print(f'B 같은 줄의 다른 요소 (복수 추출 후보): {len(B)}건')
print(f'C 지문에서 분석 안 된 자리 (진짜 누락 후보): {len(C)}건')
print('\n--- C 전체')
for x in sorted(C): print(f'{x[0]}  [{x[1]}] 정답 {x[2]}  ← 빠진 제시: {x[3]}   (이 줄은 {x[4]} / 출처 {", ".join(x[5])})')
print('\n--- A 예시 12')
for x in sorted(A)[:12]: print(f'{x[0]}-{x[1]}  정답 {x[3]}  빠진 {x[4]}  vs 적힌 {x[5]}')
print('\n--- B 예시 12')
for x in sorted(B)[:12]: print(f'{x[0]}-{x[1]}  정답 {x[3]}  빠진 {x[4]}  vs 적힌 {x[5]}')
for n,d in (('A',A),('B',B),('C',C)):
    open(f'analysis/_scratch/miss_{n}.tsv','w',encoding='utf-8').write(
      '\n'.join('\t'.join(str(y) for y in x) for x in sorted(d)))
