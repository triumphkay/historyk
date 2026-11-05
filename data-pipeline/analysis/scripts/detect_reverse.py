# 역방향 쌍 탐지 (PROJECT.md A-15). 카드 `제시 → 정답` 과 `정답 → 제시` 가 모두 있는 쌍을 찾아
# analysis/_scratch/reverse-pairs.tsv 로 뽑고, --mark 를 주면 해당 문항 check.issues 에 `[역방향]` 줄을 다시 쓴다
# (기존 `[역방향]` 줄은 지우고 새로 쓴다. 다른 issues 는 그대로 둔다. 파일은 통째로 덤프하지 않고 check 블록만 바꿔 쓴다).
import json,glob,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as ac
os.chdir(ac.ROOT)
rep=lambda kw: ac.split.get(kw,(kw,))[0]   # 대표 키워드(행위를 뗀 것)로 비교한다 — `금관가야 병합` 의 `금관가야` 가 정답 `금관가야` 와 같으면 역방향 (K 11-04)
cards=[]   # (qid, 칸, 줄, 제시원문, 제시대표, 조건, 정답)
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=re.search(r'(\d+)\.json$',f).group(1)
    for q in json.load(open(f,encoding='utf-8')):
        qid=f"{rd}-{q['number']}"
        for c,rel,how,cat in ac.assign(q):
            k,i,pi,j,kw,a,tail,isA=c
            if not kw or not a: continue
            cards.append((qid,k,i+1,kw,rep(kw),rel,a))
fwd=collections.defaultdict(list)
for c in cards: fwd[(c[4],c[6])].append(c)
OK={}   # 유지 판정 쌍 (reverse_ok.tsv) — 표시하지 않는다
for l in open('analysis/scripts/reverse_ok.tsv',encoding='utf-8').read().splitlines():
    if l.startswith('#') or l.startswith('A\t'): continue
    p=l.split('\t')
    if len(p)>=3: OK[tuple(sorted(p[:2]))]=p[2]
pairs={}
for (p,a),cs in fwd.items():
    if p==a or (a,p) not in fwd: continue
    key=tuple(sorted([p,a]))
    pairs.setdefault(key,((p,a),cs,fwd[(a,p)]))
rows=[]
for key,((p,a),cs,rs) in sorted(pairs.items()):
    rows.append((p,a,','.join(sorted({c[5] for c in cs})),','.join(sorted({c[5] for c in rs})),
                 ' '.join(sorted({c[0] for c in cs},key=lambda s:tuple(map(int,s.split('-'))))),
                 ' '.join(sorted({c[0] for c in rs},key=lambda s:tuple(map(int,s.split('-')))))))
with open('analysis/_scratch/reverse-pairs.tsv','w',encoding='utf-8') as w:
    w.write('A\tB\t판정\tA→B 조건\tB→A 조건\tA→B 문항\tB→A 문항\n')
    for r in rows: w.write('\t'.join((r[0],r[1],OK.get(tuple(sorted(r[:2])),''))+r[2:])+'\n')
print('역방향 쌍',len(rows),'/ 유지',sum(1 for r in rows if tuple(sorted(r[:2])) in OK))
if '--mark' not in sys.argv: sys.exit()
PFX={'analyze':'AN','passage-analyze':'PA'}
def qsort(s): return tuple(map(int,s.split('-')))
marks=collections.defaultdict(list)
for c in cards:
    qid,k,ln,kw,rp,rel,a=c
    rev=fwd.get((a,rp))
    if not rev or rp==a or tuple(sorted((rp,a))) in OK: continue
    others=sorted({r[0] for r in rev if r[0]!=qid},key=qsort)
    if not others: continue
    marks[qid].append(f"[역방향] {PFX[k]}{ln} `{kw}:{rel} → {a}` — 반대 방향 `{a} → {rp}` 카드가 {', '.join(others)} 에 있다")
changed=0; nq=0
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=re.search(r'(\d+)\.json$',f).group(1)
    txt=open(f,encoding='utf-8').read()
    qs=json.loads(txt)
    # check 블록을 문항 순서대로 찾는다 ("check": { ... } 가 문항마다 하나)
    blocks=list(re.finditer(r'"check": \{\n(.*?)\n    \}',txt,re.S))
    assert len(blocks)==len(qs),(f,len(blocks),len(qs))
    out=[];pos=0
    for q,m in zip(qs,blocks):
        qid=f"{rd}-{q['number']}"
        ck=q['check']; old=[s for s in ck.get('issues',[]) if not s.startswith('[역방향]')]
        new=marks.get(qid,[])
        cur=ck.get('issues',[])
        if cur==old+new: continue
        issues=old+new
        res=ck['result']
        if not issues and res=='의심': res='ok'
        if new and res=='ok': res='의심'
        if not old and new: res='의심'
        body=f'      "at": {json.dumps(ck["at"])},\n      "scope": {json.dumps(ck["scope"],ensure_ascii=False)},\n      "result": {json.dumps(res,ensure_ascii=False)},\n'
        if issues: body+='      "issues": [\n'+',\n'.join('        '+json.dumps(s,ensure_ascii=False) for s in issues)+'\n      ]'
        else: body+='      "issues": []'
        out.append(txt[pos:m.start(1)]); out.append(body); pos=m.end(1); changed+=1
    if out:
        out.append(txt[pos:]); open(f,'w',encoding='utf-8').write(''.join(out)); nq+=1
    # 검증: 다시 읽힌다
    json.load(open(f,encoding='utf-8'))
print('표시 문항',len(marks),'/ 바뀐 check',changed,'/ 파일',nq)
