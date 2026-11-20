# 문항 검증: 지문 분석의 정답 키워드와 정답 선택지 분석의 정답 키워드가 맞는가 (PROJECT.md 2.4 — 상하위 나라·시대 층위는 일치로 본다)
# 제외: 순서형식·연표형식, 사이·이후·이전 문항, '옳지 않은' 문항, (가)에 들어갈 내용 문항, 수집 제외, 지문 분석이 없는 문항
import json,glob,re,os,sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
SUB={}; PARENT={}
for e in T:
    for g in e.get('group',[]):
        it=g.get('item')
        for sb in g.get('sub',[]): SUB[sb['name']]=it
        for pd in g.get('period',[]):
            ag=pd.get('age'); era=f'{it} {ag}'.strip() if ag else it
            if ag: PARENT[era]=it
            for kk in pd.get('list',[]):
                nm=kk.get('name')
                if nm: PARENT[f'{it} {nm}']=era; PARENT[f'{it} {ag} {nm}'.strip()]=era
                for al in kk.get('alias',[]): PARENT[f'{it} {al}']=era
def up(a):
    out={a}
    while a in PARENT: a=PARENT[a]; out.add(a)
    return out
dt=re.compile(r'\s*(?:-\d{1,4}|\d{3,4})년.*$')
def answers(line):
    if ' - ' not in line: return []
    left,_,ans=line.rpartition(' - ')
    m=re.search(r'\[([^\]]*)\]\s*$',left)
    if m is not None and not m.group(1).strip(): return []          # [] 줄: 카드 없음
    return [dt.sub('',a.strip()) for a in ans.split(',') if a.strip()]
def same(a,b):
    if a==b: return True
    if SUB.get(a)==b or SUB.get(b)==a: return True
    # 시대 층위: 한쪽이 다른 쪽의 접두(조선 ⊂ 조선 숙종, 일제강점기 ⊂ 일제강점기 문화통치기)
    if a.startswith(b+' ') or b.startswith(a+' '): return True
    if b in up(a) or a in up(b): return True                    # timetable 상하위 (신라 하대 ⊃ 신라 진성여왕)
    return False
rows=[]; n=0; skip=0; nopa=0
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=f[-7:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        if q['type']=='수집 제외' or q['form'] in ('순서형식','연표형식') or q.get('req')=='순서' or re.search(r'사이|이후|이전|직후|앞서|뒤에|않은|들어갈',q['question']): skip+=1; continue
        pa=[a for l in (q.get('passage-analyze') or []) for a in answers(str(l))]
        pa+=[dt.sub('',str(l).rpartition(' - ')[2].strip()) for l in (q.get('passage-analyze') or []) if '[] - ' in str(l)]   # [] 줄도 정답 이름은 쓴다
        if not pa: nopa+=1; continue
        ans=q.get('answer'); src=q.get('analyze') or []
        if q['form']=='보기형식':
            idx=[i-1 for i in (q.get('actual-answer') or [])]
        else:
            idx=[ans-1] if ans else []
        oa=[a for i in idx if i<len(src) for a in answers(str(src[i]))]
        n+=1
        if not oa:
            # 정답 선택지가 `[]` 면 선택지 자체가 정답 이름이다 → 지문 정답과 그 이름이 같아야 한다
            names=[dt.sub('',str(src[i]).rpartition(' - ')[2].strip()) for i in idx if i<len(src)]
            if not any(same(a,b) for a in pa for b in names): rows.append((f"{rd}-{q['number']}",q['type'],q.get('req'),'정답 선택지 [] 이름 불일치',pa,names))
            continue
        if not any(same(a,b) for a in pa for b in oa): rows.append((f"{rd}-{q['number']}",q['type'],q.get('req'),'불일치',pa,oa))
print(f'대상 {n}문항 (제외 {skip}, 지문 분석 없음 {nopa}) — 지문 정답과 선택지 정답이 맞지 않는 문항 {len(rows)}')
import collections; print(collections.Counter(r[3] for r in rows))
with open('analysis/_scratch/match-mismatch.tsv','w',encoding='utf-8') as w:
    w.write('문항\ttype\treq\t이유\t지문 정답\t선택지 정답\n')
    for r in rows: w.write('\t'.join([r[0],r[1],str(r[2]),r[3],', '.join(r[4]),', '.join(r[5])])+'\n')
if '-v' in sys.argv:
    for r in rows: print(f"{r[0]} [{r[1]}|{r[2]}] {r[3]} | 지문 {r[4]} | 선택지 {r[5]}")
