# 가이드라인 규칙 중 다른 검출기가 보지 않는 것들 (PROJECT.md 2.1·2.3·6.2·6.3·4.2). 결과는 analysis/_scratch/rule-*.tsv
#  A 지문 정답당 제시 4개 이상 (2.1 '가급적 3개')            E 시기 복수 정답인데 연도가 다름 (6.2 오류)
#  G 같은 (제시 대표, 정답) 쌍인데 조건이 다름 (2.3; 관련·시기 조합은 정상)   H 2단인데 B 이름이 원문에 있음 (6.2)
#  J 발췌 = 키워드인데 대괄호 (6.2 생략)                        (L years 검사는 11-05 필드 삭제로 뺌)
#  M 꼬리 조건이 문항 req 와 같음 (4.2 군말)
import json,glob,re,os,collections,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as ac
os.chdir(ac.ROOT)
dt=re.compile(r'\s(-\d{1,4}|\d{3,4})년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
def norm(s): return re.sub(r'[\s·\.\(\)「」『』]','',s)
Q={}
for f in sorted(glob.glob('sources/handchecked/*.json')):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]: Q[f"{os.path.basename(f)[:-5]}-{q['number']}"]=q
def src_text(q,k,i):
    if k=='passage-analyze': return ' '.join(x for x in (q.get('passage') or []) if isinstance(x,str))+' '+' '.join(q.get('timeline') or [])
    s=q.get('statements') if q['form']=='보기형식' else (q.get('timeline') if q['form']=='연표형식' else q['options'])
    return s[i] if i<len(s) else ''
R=collections.defaultdict(list); G=collections.defaultdict(set)
for qid,q in Q.items():
    if q['type']=='수집 제외': continue
    cnt=collections.Counter(); hasyear=False
    for k in ('passage-analyze','analyze'):
        for i,s in enumerate(q.get(k) or []):
            s=str(s)
            if ' - ' not in s: continue
            head,tail=s.rsplit(' - ',1); m=re.search(r'^(.*?)\[([^\]]*)\]\s*$',head)
            raw=(m.group(1).strip() if m else head.strip()); body=m.group(2) if m else head
            if m and not body.strip(): 
                if any(dt.search(a.strip()) for a in tail.split(',')): hasyear=True
                continue
            text=norm(src_text(q,k,i)); ans=[a.strip() for a in tail.split(',') if a.strip()]
            years=[dt.search(a).group(1) for a in ans if dt.search(a)]
            if years: hasyear=True
            if len(ans)>1 and len(set(years))>1: R['E'].append((qid,k[:2].upper()+str(i+1),s[:80]))
            if m and raw.strip()==body.strip(): R['J'].append((qid,k[:2].upper()+str(i+1),s[:80]))
            if k=='passage-analyze':
                n=len([p for p in body.split(',') if p.strip()])
                for a in ans: cnt[dt.sub('',a)]+=n
            for part in body.split(','):
                segs=[re.split(r'[:@]',x)[0].strip() for x in part.split(' > ')]
                for b in segs[1:]:
                    if b and norm(b) in text: R['H'].append((qid,k[:2].upper()+str(i+1),b,s[:70]))
            for mt in re.finditer(r':([^:@\]>,]+)',body):
                if mt.group(1).strip()==q.get('req'): R['M'].append((qid,k[:2].upper()+str(i+1),mt.group(1)))
    for a,n in cnt.items():
        if n>3: R['A'].append((qid,a,n))
    if q.get('form')=='순서형식': continue   # 순서 줄은 유형 3 묶음용 시기 (4.4)
    for c,rel,how,cat in ac.assign(q):
        k,i,pi,j,kw,a,tail,isA=c
        G[(ac.split.get(kw,(kw,))[0],a)].add((rel,qid,k[:2].upper()+str(i+1),how,kw))
# 주체가 낀 쌍은 행위까지 본다 (2.2 R1: 같은 쌍의 행위 없는 줄은 그 행위가 있는 것으로 본다). 행위가 서로 다르면 다른 카드다
for p,v in list(G.items()):
    if '주체' not in {x[0] for x in v}: continue
    acts={x[4] for x in v if x[4]!=p[0]}
    for x in list(v):
        if x[4]==p[0] and len(acts)==1: v.discard(x); v.add(x[:4]+(next(iter(acts)),))
    if len(acts)>1:
        del G[p]
        for x in v: G[(x[4],p[1])].add(x)
for p,v in G.items():
    rels={x[0] for x in v}
    # 시기는 '언제', 관련·주체·대상은 '누가' 라 함께 있어도 정상 (PROJECT.md 2.3·4.3)
    if len(rels-{'시기'})>1: R['G'].append((p[0],p[1],'/'.join(sorted(rels)),' '.join(sorted(f"{x[1]}{x[2]}:{x[0]}({x[3]})" for x in v))))
names={'A':'지문 정답당 제시 4개 이상','E':'시기 복수 정답 연도 다름','G':'같은 쌍 다른 조건(관련·시기 제외)','H':'2단인데 B 이름이 원문에 있음','J':'발췌=키워드인데 대괄호','M':'꼬리=req'}
for key in 'AEGHJM':
    rows=R.get(key,[]); print(f"{key} {names[key]}: {len(rows)}")
    with open(f'analysis/_scratch/rule-{key}.tsv','w',encoding='utf-8') as w:
        for r in rows: w.write('\t'.join(map(str,r))+'\n')
    if '-v' in sys.argv:
        for r in rows[:30]: print('  ',*r)
