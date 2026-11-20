# 같은 (제시 대표, 정답) 쌍은 어디서나 같은 조건 (PROJECT.md 2.3, A-18). cond_plan.tsv 의 쌍마다 정한 조건과 다른 줄을
# check 에 `[조건]` 로 표시한다 (--mark). 적용은 꼬리로 한다: 줄의 조건이 달라야 하면 `:조건` 꼬리를 그 단계에 달고, 이미 맞는 꼬리가 군말이면 뗀다.
import json,glob,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as ac
os.chdir(ac.ROOT)
PLAN={}
for l in open('analysis/scripts/cond_plan.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('제시(대표)\t'): continue
    p=l.split('\t'); PLAN[(p[0],p[1])]=(p[2],p[3],p[4] if len(p)>4 else '')
marks=collections.defaultdict(list); n=0
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        qid=f"{rd}-{q['number']}"
        for c,rel,how,cat in ac.assign(q):
            k,i,pi,j,kw,a,tail,isA=c
            key=(ac.split.get(kw,(kw,))[0],a)
            if key not in PLAN: continue
            want,who,why=PLAN[key]
            if rel==want: continue
            n+=1
            fix=f"이 단계에 `:{want}` 꼬리" if want!=q.get('req') or isA else "꼬리를 뗀다"
            marks[qid].append(f"[조건] {k[:2].upper()}{i+1} `{kw} → {a}` 이 줄은 {rel}({how}) — 이 쌍은 `{want}` 로 정함({who} 판정: {why}) → {fix}")
print('조건 어긋난 줄',n,'/ 문항',len(marks))
ac.auto()
print('배경·영향이 둘 다 달린 쌍 (조건표에 정해야 함)',len(ac.CONFLICT))
for k,v in ac.CONFLICT.items(): print('  ',k[0],'→',k[1],' '.join(f'{q}:{t}' for t,q in v))
if '--mark' in sys.argv:
    from checkmark import write_marks
    print('바뀐 check',write_marks('[조건]',marks))
