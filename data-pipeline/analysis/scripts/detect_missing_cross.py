# 교차 누락 탐지: 다른 문항에서 제시 키워드로 뽑은 말(키워드 이름 또는 그 실제 문구 조각)이 이 자리의 원문에 그대로 있는데
# 이 줄에는 그 키워드(또는 그것을 품은/품긴 키워드)가 없으면 후보로 뽑는다. analysis/_scratch/miss_cross.tsv
#   구분 — 빈칸: 이 줄에 다른 키워드만 있다 / `[]`: 카드 없음으로 둔 줄 / 없음: 분석 줄이 없다
# missing_ok.tsv (빠진 키워드, 정답) 와 cross_ok.tsv (빠진 키워드, 이 줄의 키워드 쌍) 에 적힌 것은 보고하지 않는다. 같은 대표 키워드에 행위만 다른 쌍도 뺀다 (A-13).
import json,glob,re,os,collections,sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
HAN=re.compile(r'[가-힣]')
def norm(s): return re.sub(r'\s+',' ',s).strip()
def inside(k,t):
    for m in re.finditer(re.escape(k),t):
        a,b=m.start()-1,m.end()
        if a>=0 and HAN.match(t[a]): continue
        if b<len(t) and HAN.match(t[b]): continue
        return True
    return False
def frags_in(frs,t):
    pos=-1
    for fr in frs:
        j=t.find(fr,pos+1 if pos>=0 else 0)
        if j<0: return False
        pos=j
    return True
dt=re.compile(r'\s(?:-\d{1,4}|\d{3,4})년.*$')
def parse(l):
    if ' - ' not in l: return None
    head,tail=l.rsplit(' - ',1)
    m=re.search(r'^(.*?)\[([^\]]*)\]\s*$',head)
    raw=(m.group(1).strip() if m else head.strip()); body=m.group(2) if m else head
    ks=[]
    for p in body.split(','):
        for seg in p.split(' > '):
            s=re.split(r'[:@]',seg)[0].strip()
            if s: ks.append(s)
    ans=[dt.sub('',a.strip()).strip() for a in tail.split(',') if a.strip()]
    return raw,ks,ans,bool(m)
OK=set(); OKP=set()
for l in open('analysis/scripts/missing_ok.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: OK.add((p[0],p[1]))
for l in open('analysis/scripts/cross_ok.tsv',encoding='utf-8').read().splitlines():
    p=l.split('\t')
    if l and not l.startswith('#') and not l.startswith('빠진 키워드\t') and len(p)>=2: OKP.add(tuple(sorted(p[:2])))
# 대표 키워드(행위를 뗀 것): 같은 대표에 행위만 다른 쌍은 A-13(유사 행위 통합)의 일이라 여기서 보지 않는다
split={}
for l in open('analysis/split-applied.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=3: split[p[0]]=p[1]
rep=lambda k: split.get(k,k)
Q={}
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]: Q[f"{rd}-{q['number']}"]=q
def src_lines(q):
    """(칸, 줄번호, 원문, 분석줄) — 선택지/보기/연표 줄과 지문 한 덩어리"""
    form=q.get('form')
    src=q.get('statements') if form=='보기형식' else (q.get('timeline') if form=='연표형식' else (q.get('options') or []))
    az=[str(x) for x in (q.get('analyze') or [])]
    for i,t in enumerate(src or []):
        yield 'AN',i+1,norm(t),(az[i] if i<len(az) else None)
    ptxt=norm(' '.join(x if isinstance(x,str) else json.dumps(x,ensure_ascii=False) for x in (q.get('passage') or []))+' '+' '.join(q.get('timeline') or []))
    pa=[str(x) for x in (q.get('passage-analyze') or [])]
    if ptxt: yield 'PA',0,ptxt,pa
# 색인: 키워드 → {실제 문구 조각 묶음}, 정답들, 출처
idx=collections.defaultdict(lambda:{'frags':set(),'ans':set(),'src':set()})
for qid,q in Q.items():
    if q.get('type')=='수집 제외': continue
    for k in ('passage-analyze','analyze'):
        for l in [str(x) for x in (q.get(k) or [])]:
            p=parse(l)
            if not p: continue
            raw,ks,ans,br=p
            for kw in ks:
                e=idx[kw]; e['ans'].update(ans); e['src'].add(qid)
                if raw and (len(ks)==1):
                    frs=tuple(norm(x) for x in raw.split(',') if x.strip())
                    if sum(len(x) for x in frs)>=4: e['frags'].add(frs)
out=[]
for qid,q in Q.items():
    if q.get('type')=='수집 제외': continue
    for fld,i,text,az in src_lines(q):
        if fld=='PA':
            lines=[parse(l) for l in az]; lines=[x for x in lines if x]
            have=set(k for x in lines for k in x[1]); raws=' '.join(x[0] for x in lines)
            ans_here=set(a for x in lines for a in x[2]); tag='' if lines else '없음'
            if lines and not have: tag='[]'
        else:
            p=parse(az) if az else None
            if az=='-' or az is None: have=set(); raws=''; ans_here=set(); tag='없음'
            elif not p: continue
            else:
                have=set(p[1]); raws=p[0]; ans_here=set(p[2]); tag='' if have else '[]'
        yr=bool(re.search(r'(^|[^\d.])\d{3,4}([^\d.]|$)',text))
        for kw,e in idx.items():
            if kw not in text and not any(frs[0] in text for frs in e['frags']): continue
            if kw in have or any(kw in x or x in kw for x in have): continue
            if any(tuple(sorted((kw,h))) in OKP for h in have): continue
            if any(rep(kw)==rep(h) for h in have): continue
            # 차수만 다른 것(1차/2차 미소 공동 위원회)은 다른 사건이다
            if any(re.findall(r'\d+차',kw) and re.findall(r'\d+차',h) and re.findall(r'\d+차',kw)!=re.findall(r'\d+차',h) for h in have): continue
            if any((kw,a) in OK for a in ans_here|e['ans']): continue
            # 지문: 정답이 같은 키워드만 (다른 정답의 키워드는 문맥·배경 서술이다 — detect_missing C 와 같은 기준)
            if fld=='PA' and not (e['ans'] & ans_here): continue
            # 연표형식 `[]` 줄에 연도가 있으면 카드를 만들지 않는 자리다 (6.1)
            if tag=='[]' and q.get('form')=='연표형식' and yr: continue
            # 그 키워드가 가리키는 이름이 이 원문에 이미 있으면 단서 카드가 필요 없다 (6.2 `[A > B]` 는 B 이름이 없을 때만)
            if any(a in text for a in e['ans'] if len(a)>=2): continue
            # `[]` 식별 줄: 그 선택지가 곧 그 사건이다 (`임오군란[] - 임오군란`)
            if tag=='[]' and any(kw in a or a in kw for a in ans_here): continue
            hit=(kw in text) and inside(kw,text)
            how='이름'
            if not hit:
                for frs in e['frags']:
                    if frs[0] in text and frags_in(frs,text): hit=True; how='문구 '+', '.join(frs); break
            if not hit: continue
            if e['src']<= {qid}: continue
            out.append((qid,f'{fld}{i}' if i else fld,tag,kw,how,','.join(sorted(e['ans']))[:40],' '.join(sorted(e['src']-{qid}))[:40],' / '.join(sorted(have))[:60]))
out.sort()
with open('analysis/_scratch/miss_cross.tsv','w',encoding='utf-8') as w:
    w.write('문항\t자리\t구분\t빠진 키워드\t근거\t그 키워드의 정답\t출처 문항\t이 줄의 키워드\n')
    for r in out: w.write('\t'.join(r)+'\n')
c=collections.Counter(r[2] for r in out)
print('교차 누락 후보',len(out),dict(c))
if '-v' in sys.argv:
    for r in out: print(' | '.join(r))

# --mark: 정답이 같은 선택지 자리만 check.issues 에 `[교차]` 줄로 적는다 (기존 `[교차]` 줄은 지우고 다시 쓴다)
if '--mark' in sys.argv:
    marks=collections.defaultdict(list)
    for r in out:
        qid,place,tag,kw,how,kans,src,have=r
        if not place.startswith('AN') or tag: continue
        q=Q[qid]; i=int(place[2:])-1; l=str(q['analyze'][i])
        ans=set(dt.sub('',a.strip()).strip() for a in l.rsplit(' - ',1)[1].split(','))
        if not ans&set(kans.split(',')): continue
        hs=have.split(' / ')
        kind='이름 다름' if any(set(kw.replace('·',' ').split())&set(h.replace('·',' ').split()) for h in hs) else '단서 둘'
        ev=how[3:] if how.startswith('문구 ') else kw
        marks[qid].append(f"[교차·{kind}] {place} 이 줄은 `{have}` — 원문의 `{ev}` 를 {src} 에서는 `{kw}` 로 뽑았다 → 하나로 통일할지 / 둘 다 뽑을지 K 판정")
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    from checkmark import write_marks
    changed=write_marks('[교차',marks)
    print('교차 표시 문항',len(marks),'/ 바뀐 check',changed)
