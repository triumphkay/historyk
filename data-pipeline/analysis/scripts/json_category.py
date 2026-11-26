# json 기준 분류 (K 11-16): 분석 줄 정답의 분류 = 그 줄의 @분류 꼬리, 없으면 그 문항의 type.
# 이름마다 모든 줄의 분류를 모아, 위아래로 이어지면 가장 깊은 것, 갈리면 가장 많이 쓰인 것을 쓴다 (갈린 것은 보고).
# 시대·선사시대·고유키워드·수집 제외 문항은 줄의 분류를 정하지 않는다. 2단 [A > B] 의 B 는 이 규칙을 받지 않는다.
import json,glob,re,collections,os
_B=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATE=re.compile(r'\s*(-\d{1,4}|\d{3,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
SKIP=('시대','선사시대','수집 제외','고유키워드')
def _cpath():
    CP={}
    def w(node,path):
        if isinstance(node,str): CP.setdefault(node,[]).append(' > '.join(path+[node])); return
        for k,v in node.items():
            CP.setdefault(k,[]).append(' > '.join(path+[k]))
            for ch in v: w(ch,path+[k])
    for t,v in json.load(open(_B+'/hardcodes/categories.json',encoding='utf-8'))['트리'].items(): w(v,[])
    return CP
def kfk():
    """kfix.tsv 의 K 판정 — 꼬리 없는 줄에서 문항 type 보다 먼저 쓴다 (H-14 2, K 11-26)"""
    out={}
    for l in open(_B+'/analysis/scripts/kfix.tsv',encoding='utf-8').read().splitlines():
        p=l.split('\t')
        if len(p)>2 and not l.startswith('#') and p[2]=='K': out[p[0]]=p[1]
    return out
KFK=kfk()
def uses(split=None):
    """이름 → [(분류, '회차-번호', 자리, 꼬리인가, []줄인가)]"""
    CP=_cpath(); split=split or {}; U=collections.defaultdict(list)
    for f in sorted(glob.glob(_B+'/sources/handchecked/*.json')):
        rd=re.search(r'(\d+)\.json$',f).group(1)
        for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
            t=q.get('type') or ''
            for k in ('passage-analyze','analyze'):
                for i,s in enumerate(q.get(k) or []):
                    s=str(s)
                    if ' - ' not in s: continue
                    left,_,right=s.rpartition(' - ')
                    empty=bool(re.search(r'\[\s*(?:@[^\]]*)?\]\s*$',left))   # [@분류] 도 [] 줄이다
                    tags=right_tags(left)
                    if tags:
                        ps=CP.get(tags[-1].strip(),[]); c=ps[0] if len(ps)==1 else None; tl=True
                    else:
                        c=None if (not t or t.startswith(SKIP) or ':시기' in left) else t; tl=False   # `:시기` 줄의 정답은 시대값이다 — 문항 type 을 받지 않는다 (3.2, build_distractors 의 칸 분류와 같다)
                    if not c: continue
                    for p in right.split(','):
                        n=DATE.sub('',p.strip()).strip()
                        if n: U[split.get(n,n)].append(((c if tl else KFK.get(n,c)),f"{rd}-{q['number']}",'지문' if k=='passage-analyze' else f'선택지{i+1}',tl,empty))   # 꼬리 없는 줄은 K 판정 먼저 (H-14 2)
    return U
def right_tags(left):   # 줄 끝 정답에 걸리는 @꼬리만 — 2단 [A@분류 > B] 의 꼬리는 A 카드(정답 B)의 것이다 (PROJECT.md 4.2, K 11-17)
    m=re.search(r'\[([^\]]*)\]\s*$',left); body=m.group(1) if m else left
    return [t for part in body.split(', ') for t in re.findall(r'@([^:@\]>,]+)',part.split(' > ')[-1])]
def derive(split=None):
    """이름 → (분류, 갈렸나)"""
    out={}
    anc=lambda a,b:a==b or b.startswith(a+' > ')
    for n,us in uses(split).items():
        cs=collections.Counter(c for c,*_ in us)
        ks=sorted(cs,key=lambda x:x.count(' > ')); deep=ks[-1]
        if all(anc(k,deep) for k in ks): out[n]=(deep,False)
        else: out[n]=(cs.most_common(1)[0][0],True)
    return out
