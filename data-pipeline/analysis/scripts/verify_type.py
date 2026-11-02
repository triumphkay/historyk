import json,glob,re,collections,os
B=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.makedirs(B+'/analysis/_scratch',exist_ok=True)
reg={}
for l in open(B+'/analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: reg[p[0]]=p[1]
# 시대축
tt=json.load(open(B+'/hardcodes/timetable.json',encoding='utf-8'))
axis={}
for e in tt:
    axis.setdefault(e['epic'],'시대')
    for g in e.get('group',[]):
        it=g.get('item'); 
        if it: axis.setdefault(it,'국가')
        for pd in g.get('period',[]):
            ag=pd.get('age')
            if ag: axis.setdefault(f"{it} {ag}".strip(),'시대'); axis.setdefault(ag,'시대')
            for k in pd.get('list',[]):
                nm=k.get('name')
                if nm:
                    for a in [nm]+list(k.get('alias',[])):
                        axis.setdefault(f"{it} {a}".strip(),'왕'); axis.setdefault(a,'왕')
def _walk(t,parent=None):
    """categories.json 의 중첩 트리를 (경로, 부모 경로) 로 펼친다. `질문` 은 이름이지 하위 분류가 아니다."""
    for k,v in t.items():
        if k=='질문': continue
        p=f'{parent} > {k}' if parent else k
        yield p,parent
        yield from _walk(v,p)
# 분류 트리는 hardcodes/categories.json 하나에서 읽는다
par={}
for path,parent in _walk(json.load(open(B+'/hardcodes/categories.json',encoding='utf-8'))['트리']):
    if parent: par.setdefault(path.split(' > ')[-1],parent.split(' > ')[-1])
def chain(c):
    if not c: return set()
    segs=[x.strip() for x in str(c).split('>') if x.strip()]
    out=set(segs)
    for leaf in segs:
        x=leaf
        while x: out.add(x); x=par.get(x)
    return out
EXP={'시기':{'시대','왕','정권','국가','선사시대'},'왕':{'왕'},'인물':{'인물'},'국가':{'국가','시대'},
'사건':{'사건','제도','개혁','단체','고유키워드'},'정부':{'정권','시대'},'단체':{'단체'},'지역':{'지역'},'기구':{'기구','교육기관'},
'문화유산':{'유산','문화','선사시대'},'운동':{'운동','봉기'},'군사조직':{'군사조직'},'선사시대':{'선사시대','시대','선사','국가'},
'상대국가':{'국가','시대'},'배경':None,'개혁':{'개혁'},'제도':{'제도','개혁'},'종교':{'종교'},
'조약':{'조약'},'주제':None,'역사서':{'역사서'},'영향':None,'궁궐':{'건축','유산'},
'헌법':{'헌법'},'신문':{'신문'},'신분':{'신분'},'의병':{'의병'},'세시풍속':{'풍속'},
'사절단':{'사절단'},'설명':{'고유키워드','사건','제도'}}
YR=re.compile(r'\s*\d{1,4}년(대)?(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
def norm(k):
    k=k.split(':')[0].strip()
    k=YR.sub('',k).strip()
    return k
def cls_of(k):
    if k in reg: return reg[k],'reg'
    if k in axis: return axis[k],'axis'
    return None,'none'
rows=[];stats=collections.Counter();unk=collections.Counter()
for f in sorted(glob.glob(B+'/sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    qs=json.load(open(f,encoding='utf-8'))
    for q in qs:
        t=q.get('type'); a=q.get('answer'); az=q.get('analyze') or []
        if t not in EXP: stats['A 미지 type']+=1; continue
        exp=EXP[t]
        if exp is None: stats['B 요구조건형 type (판정 보류)']+=1; continue
        if q.get('form')=='보기형식': idxs=[i-1 for i in (q.get('actual-answer') or [])]
        elif isinstance(a,int) and 1<=a<=len(az): idxs=[a-1]
        else: idxs=[]
        if not idxs: stats['C 정답 줄 없음']+=1; continue
        kws=[]
        for i in idxs:
            if 0<=i<len(az) and ' - ' in az[i]:
                kws+=[norm(x) for x in az[i].split(' - ',1)[1].split(',') if x.strip()]
        kws=[k for k in kws if k]
        if not kws: stats['D 정답 키워드 없음']+=1; continue
        # 그 줄의 `:타입` 꼬리가 있으면 문항 type 대신 그것을 쓴다 (PROJECT.md 4.2). 2단이면 마지막 단의 꼬리
        for i in idxs:
            if 0<=i<len(az) and ' - ' in az[i]:
                head=az[i].rsplit(' - ',1)[0]; mm=re.search(r'\[([^\]]*)\]',head)
                tails=[x.split(':')[1].strip() for x in (mm.group(1) if mm else head).split(' > ')[-1:] if ':' in x]
                if tails and tails[-1] in EXP and EXP[tails[-1]]: exp=EXP[tails[-1]]
        info=[(k,)+cls_of(k) for k in kws]
        if all(s=='none' for _,c,s in info):
            stats['E 분류 미확인']+=1; [unk.update([k]) for k,_,_ in info]; continue
        if any(chain(c)&exp for _,c,s in info if c): stats['F 일치']+=1
        else:
            stats['G 불일치']+=1
            rows.append((rd+'-'+str(q['number']),t,'; '.join(f"{k}:{c or '?'}" for k,c,s in info),q.get('question','')[:40]))
for k,v in sorted(stats.items()): print(v,k)
print('--- 불일치 type 분포')
for k,v in collections.Counter(r[1] for r in rows).most_common(): print(v,k)
print('--- 미확인 키워드 상위')
for k,v in unk.most_common(20): print(v,k)
open(B+'/analysis/_scratch/type-verify-mismatch.tsv','w',encoding='utf-8').write('\n'.join('\t'.join(r) for r in rows))
