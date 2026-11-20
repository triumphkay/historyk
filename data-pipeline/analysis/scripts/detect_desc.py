# 설명형 제시 키워드 (A-17): desc_plan.tsv 의 `2단`·`제시 바꿈` 줄 중, json 에서 아직 그 제시 키워드가 2단 없이 남아 있는 자리를
# check 에 `[설명형·…]` 로 표시한다 (--mark). 고쳐진 자리는 표시가 사라진다. `그대로` 는 표시하지 않는다.
import json,glob,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
plan=[]
for l in open('analysis/scripts/desc_plan.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('문항\t'): continue
    p=l.split('\t'); plan.append(p+['']*(6-len(p)))
Q={}
for f in sorted(glob.glob('sources/handchecked/*.json')):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]: Q[f"{os.path.basename(f)[:-5]}-{q['number']}"]=q
marks=collections.defaultdict(list); left=0
for qid,place,kw,kind,a,why in plan:
    if kind=='그대로': continue
    q=Q[qid]; k='passage-analyze' if place.startswith('PA') else 'analyze'; i=int(place[2:])-1
    lines=q.get(k) or []
    if i>=len(lines): continue
    s=str(lines[i]); m=re.match(r'^(.*?)\[([^\]]*)\]\s*-\s*(.*)$',s)
    if not m: continue
    parts=[p.strip() for p in m.group(2).split(',')]
    still=any(re.split(r'[:@]',p)[0].strip()==kw and ' > ' not in p for p in parts)
    if not still: continue
    left+=1; exc=m.group(1)[:60]; ans=m.group(3)[:30]
    if kind=='2단': marks[qid].append(f"[설명형·2단 제안] {place} `{kw}` — 원문 \"{exc}\" 에 이름이 없다 → `[{a} > {kw}]` (카드: `{a} → {kw}`, `{kw} → {ans}`)")
    else: marks[qid].append(f"[설명형·제시 바꿈 제안] {place} `{kw}` — 원문 \"{exc}\" → {a}")
print('설명형 남은 줄',left,'/ 문항',len(marks))
if '--mark' in sys.argv:
    from checkmark import write_marks
    print('바뀐 check',write_marks('[설명형',marks))
