import json,os,re,calendar,sys
H=os.path.expanduser
tt=json.load(open(H("~/mnt/historyk/data-pipeline/hardcodes/timetable.json")))
order={}
def yr(v):
    m=re.match(r'^(-?\d{1,4})',str(v)); return int(m.group(1)) if m else None
def walk(nd,st=None):
    if not nd: return
    if isinstance(nd,dict): nd=[nd]
    for x in nd:
        s=x.get('item') or st; y=yr(x.get('from'))
        if x.get('name') and y is not None: order.setdefault(f"{s} {x['name']}",y)
        if x.get('item') and y is not None: order.setdefault(x['item'],y)
        if x.get('age') and y is not None: order.setdefault(f"{s} {x['age']}".strip(),y); order.setdefault(x['age'],y)
        if x.get('epic') and y is not None: order.setdefault(x['epic'],y)
        for k in ('group','period','list'): walk(x.get(k),s)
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
def key(x):
    if x.get('date'): return span(x['date'])
    y=order.get(x.get('answer'))
    return ((y,1,1),(y,12,31)) if y is not None else None

def _p(a):
    xs=[x for x in str(a).split('·') if x]
    return xs if len(xs)>1 and all(len(x)>=2 for x in xs) else [str(a)]
def eq(a,b):
    if a is None or b is None: return False
    if a==b: return True
    for x in _p(a):
        for y in _p(b):
            if x==y or x.startswith(y+' ') or y.startswith(x+' '): return True
    return False
def inPT(a,PT): return any(eq(a,t) for t in PT)

EXC={(70,33):'한성 사범 학교만 1895년 이후 존속 — 문맥상 정답 확정',
     (75,21):'고려 여진과 조선 여진이 갈리나 답은 여진으로 확정'}

def verify(S, ana):
    raw={q["number"]:q for q in json.load(open(H(f"~/mnt/historyk/data-pipeline/sources/original/{S}.json")))}
    ok=0; ng=[]; skip=0; exc=[]
    for q in sorted(ana,key=lambda x:x['number']):
        n=q['number']; r=raw[n]
        if not (1<=r.get('answer',0)<=len(r['options'])): skip+=1; continue   # 출제 철회 문항
        f=q['form']; P=q.get('passage',[]) or q.get('targets',[]); O=q['options']
        boki=bool(r.get('statements'))
        TF={'기간형','기간부정형','이후형','이전형','이후부정형','이전부정형'}
        NEG={'부정형','복수대상부정형','기간부정형','이후부정형','이전부정형'}
        BASE={'기간부정형':'기간형','이후부정형':'이후형','이전부정형':'이전형'}
        fb=BASE.get(f,f)
        def _iv():
            ds=[key(x) for x in P if x.get('label') in ('앞','뒤') and key(x)] or [key(x) for x in P if key(x)]
            return ds
        def _inside():
            ds=_iv()
            if not ds: return set()
            if fb=='이후형':
                b=max(x[1] for x in ds); return {o['n'] for o in O if key(o) and key(o)[0]>b}
            if fb=='이전형':
                b=min(x[0] for x in ds); return {o['n'] for o in O if key(o) and key(o)[1]<b}
            lo=min(x[1] for x in ds); hi=max(x[0] for x in ds)
            return {o['n'] for o in O if key(o) and lo<key(o)[0] and key(o)[1]<hi}
        if boki:
            PT={x['answer'] for x in P}
            mL={t['label']:t['answer'] for t in q.get('targets',[]) if 'label' in t}
            good=set()
            ins=_inside() if f in TF else None
            for o in O:
                if ins is not None: hit_ = o['n'] in ins
                elif o.get('label') in mL: hit_=eq(mL[o['label']],o.get('answer'))
                else: hit_=inPT(o.get('answer'),PT)
                if hit_!=(f in NEG): good.add(KEY[o['n']-1])
            cand=[j for j,t in enumerate(r['options'],1)
                  if set(y for y in re.split(r'[,\s]+',t.strip()) if y in KEY)==good]
        elif f in ('지목형','부정형'):
            PT={x['answer'] for x in P}
            hit={o['n'] for o in O if inPT(o['answer'],PT)}
            cand=sorted(hit) if f=='지목형' else sorted({o['n'] for o in O}-hit)
        elif f in ('복수대상형','복수대상부정형'):
            m={t['label']:t['answer'] for t in q.get('targets',[])}
            hit={o['n'] for o in O if o.get('label') in m and eq(m[o['label']],o.get('answer'))}
            cand=sorted(hit) if f=='복수대상형' else sorted({o['n'] for o in O}-hit)
        elif f=='순서형':
            seq=[x.get('label','') for x in sorted([x for x in P if key(x)],key=lambda x:key(x))]
            cand=[j for j,t in enumerate(r['options'],1) if re.findall(r'\([가-마]\)',t)==seq]
        elif f=='연표형':
            base=key(P[0]); pts=[];labs=[]
            for t in q.get('timeline',[]):
                if 'label' in t and not t.get('date'): labs.append((t['label'],len(pts)))
                else: pts.append(key(t))
            cand=[]
            for lab,idx in labs:
                lo=pts[idx-1] if idx-1>=0 else None; hi=pts[idx] if idx<len(pts) else None
                if lo and hi and base and lo[1]<base[0] and base[1]<hi[0]:
                    cand+=[o['n'] for o in O if o.get('label')==lab]
            cand=sorted(set(cand))
        else:
            inside=_inside()
            cand=sorted({o['n'] for o in O}-inside) if f in NEG else sorted(inside)
        if cand==[r['answer']]: ok+=1
        elif (S,n) in EXC: exc.append((n,EXC[(S,n)]))
        else: ng.append((n,f,cand,r['answer']))
    return ok,ng,exc
