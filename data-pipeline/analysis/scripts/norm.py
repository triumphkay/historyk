import json,os,re,csv,collections,sys
H=os.path.expanduser
tt=json.load(open(os.path.join(os.environ.get("HISTORYK_PIPELINE", H("~/mnt/historyk/data-pipeline")), "hardcodes/timetable.json")))
AGE={}      # (나라, 왕) -> 시대
AMBIG=set() # 여러 시대에 걸친 왕 — 날짜가 있으면 그 날짜로 시대를 고른다
SPAN=collections.defaultdict(list)   # (나라, 왕) -> [(시대, 시작, 끝)]
STATES=set(); AGES=collections.defaultdict(set)
def walk(nodes,state=None,age=None):
    if not nodes: return
    if isinstance(nodes,dict): nodes=[nodes]
    for n in nodes:
        st=n.get('item') or state
        ag=n.get('age') if n.get('age') is not None else age
        if st: STATES.add(st)
        if st and ag: AGES[st].add(ag)
        if n.get('name') and st:
            k=(st,n['name'])
            # 한 왕이 여러 시대에 걸치면(조선 고종: 흥선대원군 섭정기/개항기)
            # 시대 이름을 임의로 고르지 않는다 — 나라 이름만으로도 이미 구분된다
            SPAN[k].append((ag or '', str(n.get('from') or ''), str(n.get('to') or '')))
            if k in AGE and AGE[k]!=(ag or ''): AGE[k]=''; AMBIG.add(k)
            else: AGE.setdefault(k, ag or '')
        for k in ('group','period','list'): walk(n.get(k),st,ag)
walk(tt)
ALLAGES={a for v in AGES.values() for a in v}
RULER=None
def _rulers():
    global RULER
    if RULER is None:
        c=collections.Counter(k for (_,k) in AGE)
        RULER={k:st for (st,k) in AGE if c[k]==1}   # 나라가 하나뿐인 왕·정부만
    return RULER
def _age_at(k, d):
    """날짜가 어느 시대에 드는지 고른다"""
    if not d: return None
    d=str(d).strip()
    for ag, fr, to in SPAN.get(k, ()):
        if fr and d[:len(fr)] >= fr[:len(d)] and (not to or d[:len(to)] <= to[:len(d)]):
            return ag
    return None
def normalize(ans, date=None):
    """'고려 인종' -> '고려 전기 인종'.  병기(·)된 답은 낱개로 나눠 각각 처리한다."""
    raw=(ans or '').strip()
    xs=[x.strip() for x in raw.split('·') if x.strip()]
    # 조각이 전부 왕·나라 이름일 때만 따로 정리한다.
    # '원종·애노의 난' 처럼 사건 이름이 섞이면 '원종' 을 고려 원종으로 착각하므로 통째로 둔다.
    def _is_ruler(x): return x.split()[0] in STATES or x in _rulers()
    if len(xs)>1 and all(len(x)>=2 for x in xs) and all(_is_ruler(x) for x in xs):
        return '·'.join(_one(x, date) for x in xs)
    return _one(raw, date)

def _one(ans, date=None):
    s=(ans or '').strip()
    if not s: return s
    toks=s.split()
    if toks[0] not in STATES:
        st=_rulers().get(s)                          # '박정희 정부' -> '대한민국 박정희 정부'
        if st: toks=[st]+toks; s=" ".join(toks)
        else: return s                               # 인물·단체·기구 등은 손대지 않음
    state=toks[0]; rest=toks[1:]
    age=''; king=''
    for i in range(len(rest),0,-1):          # 시대 이름이 여러 낱말일 수 있다 ('흥선대원군 섭정기')
        if " ".join(rest[:i]) in ALLAGES: age=" ".join(rest[:i]); rest=rest[i:]; break
    if rest:
        cand=" ".join(rest)
        if (state,cand) in AGE:
            king=cand; age=age or AGE[(state,cand)]
        else:
            king=cand                                # 순서·시대 이름이 아닌 꼬리는 왕으로 취급
    if not age and king and (state,king) in AGE: age=AGE[(state,king)]
    if (state,king) in AMBIG:                  # 조선 고종처럼 한 왕이 두 시대에 걸친 경우
        age=_age_at((state,king), date) or ''  # 날짜가 있으면 그 시대, 없으면 왕만 남긴다
    if state=='대한민국': age=''                      # 정부명이 이미 구체적이라 공화국 구분은 생략
    return " ".join(x for x in (state,age,king) if x)
if __name__=="__main__":
    for S in sys.argv[1:]:
        p=H(f"~/mnt/historyk/data-pipeline/sources/original/{S}.csv")
        rows=list(csv.DictReader(open(p,encoding="utf-8-sig")))
        ch=0
        for r in rows:
            new=normalize(r['정답'])
            if new!=r['정답']: ch+=1; r['정답']=new
        fn=list(rows[0].keys())
        with open(p,"w",encoding="utf-8-sig",newline="") as fp:
            w=csv.DictWriter(fp,fieldnames=fn); w.writeheader(); [w.writerow(r) for r in rows]
        print(f"{S}회 {len(rows)}행 중 {ch}행 표기 통일")
