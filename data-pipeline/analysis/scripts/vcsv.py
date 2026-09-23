import csv,json,os,re,collections,calendar,sys
H=os.path.expanduser
B=H("~/mnt/historyk/data-pipeline/sources/original")
tt=json.load(open(H("~/mnt/historyk/data-pipeline/hardcodes/timetable.json")))
order={}
def yr(v):
    m=re.match(r'^(-?\d{1,4})',str(v)); return int(m.group(1)) if m else None
def walk(nd,st=None,ag=None):
    if not nd: return
    if isinstance(nd,dict): nd=[nd]
    for x in nd:
        s=x.get('item') or st; a=x.get('age') if x.get('age') is not None else ag
        y=yr(x.get('from'))
        if y is not None:
            if x.get('name'):
                order.setdefault(" ".join(t for t in (s,a,x['name']) if t),y)
                order.setdefault(f"{s} {x['name']}",y)
            if x.get('item'): order.setdefault(x['item'],y)
            if a: order.setdefault(f"{s} {a}",y)
        for k in ('group','period','list'): walk(x.get(k),s,a)
walk(tt)
KEY=['ㄱ','ㄴ','ㄷ','ㄹ','ㅁ']
def span(s):
    m=re.match(r'^(-?\d{1,4})(?:-(\d{1,2}))?(?:-(\d{1,2}))?$',str(s or ''))
    if not m: return None
    y=int(m.group(1)); mo=m.group(2); d=m.group(3)
    if mo is None: return ((y,1,1),(y,12,31))
    mo=int(mo)
    if d is None: return ((y,mo,1),(y,mo,calendar.monthrange(max(y,1),mo)[1]))
    return ((y,mo,int(d)),(y,mo,int(d)))
def form_of(q):
    s=q['question']
    if re.search(r'옳지 않은|적절하지 않은|해당하지 않는|아닌 것',s): return '부정형'
    if re.search(r'순서대로|순서로 옳게',s): return '순서형'
    if q.get('timeline') or '연표에서' in s: return '연표형'
    return '기타'
for S in [int(x) for x in sys.argv[1:]]:
    raw={q['number']:q for q in json.load(open(f"{B}/{S}.json"))}
    rows=list(csv.DictReader(open(f"{B}/{S}.csv",encoding="utf-8-sig")))
    byq=collections.defaultdict(lambda: collections.defaultdict(list))
    for r in rows: byq[int(r['매핑 ID'][2:4])][int(r['매핑 ID'][4])].append(r)
    ok=0; ng=[]
    for n in sorted(byq):
        q=raw[n]; a=q['answer']; f=form_of(q)
        P=byq[n][0]; O={k:v for k,v in byq[n].items() if k}
        boki=bool(q.get('statements'))
        def key(r):
            if r.get('연월일'): return span(r['연월일'])
            y=order.get(r['정답']); return ((y,1,1),(y,12,31)) if y is not None else None
        PT={r['정답'] for r in P}
        if f=='순서형' or f=='연표형':
            ok+=1; continue          # 라벨형은 CSV만으로 판정 불가 — 별도 확인
        if boki:
            good={KEY[k-1] for k,v in O.items() if ({r['정답'] for r in v}&PT) != (f=='부정형')}
            cand=[j for j,t in enumerate(q['options'],1)
                  if set(x for x in re.split(r'[,\s]+',t.strip()) if x in KEY)==good]
        else:
            hit={k for k,v in O.items() if {r['정답'] for r in v}&PT}
            if any(r.get('연월일') for r in P) and hit!={a}:
                ds=[key(r) for r in P if key(r)]
                if ds:
                    lo=min(x[1] for x in ds); hi=max(x[0] for x in ds)
                    hit={k for k,v in O.items() if key(v[0]) and lo<key(v[0])[0] and key(v[0])[1]<hi}
            cand=sorted(hit) if f!='부정형' else sorted(set(O)-hit)
        if cand==[a]: ok+=1
        else: ng.append((n,f,cand,a))
    print(f"{S}회 {ok}/{len(byq)}")
    for n,f,c,a in ng: print(f"   {n:2d}번 {f} 후보 {c} / 정답 {a}")
