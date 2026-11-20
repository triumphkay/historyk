# A-13: 같은 대표 키워드(행위를 뗀 것)에 둘 이상의 행위가 붙은 조합을 찾아 act_plan.tsv 에 판정이 없는 것만 보고한다.
import json,glob,re,os,collections
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ACTW=set(w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#'))
HARD=re.compile(r'(전투|정변|반정|봉기|대첩|양요|왜란|호란|사화|환국|천도|점령|수복|함락|획득)$')
def split(k):
    if HARD.search(k): return k,''
    t=k.split(' ')
    if len(t)>=3 and ' '.join(t[-2:]) in ACTW: return ' '.join(t[:-2]),' '.join(t[-2:])
    if len(t)>=2 and t[-1] in ACTW: return ' '.join(t[:-1]),t[-1]
    return k,''
done={}
for l in open('analysis/scripts/act_plan.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('대표 키워드\t'): continue
    p=l.split('\t'); done[p[0]]=(set(a.strip() for a in p[1].split('/')),p[2])
use=collections.Counter()
for f in glob.glob('sources/handchecked/*.json'):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        for k in ('passage-analyze','analyze'):
            for s in q.get(k) or []:
                s=str(s)
                if ' - ' not in s: continue
                head,tail=s.rsplit(' - ',1); m=re.search(r'\[([^\]]*)\]\s*$',head); body=m.group(1) if m else head
                if m and not body.strip(): continue
                for part in body.split(','):
                    for seg in part.split(' > '):
                        x=re.split(r'[:@]',seg)[0].strip()
                        if x: use[x]+=1
G=collections.defaultdict(dict)
for k in use:
    rep,act=split(k)
    if act: G[rep][act]=use[k]
new=[]; bad=[]
for rep,acts in G.items():
    if len(acts)<2: continue
    if rep in done:
        plan_acts,verdict=done[rep]
        if verdict.startswith('통합'):
            keep=verdict.split('→')[1].strip()
            extra=[a for a in acts if a!=keep]
            if extra: bad.append((rep,extra,keep))
        elif set(acts)-plan_acts: new.append((rep,dict(acts),'판정에 없는 행위 '+' / '.join(set(acts)-plan_acts)))
    else: new.append((rep,dict(acts),'새 조합'))
print('행위 둘 이상 대표',sum(1 for r,a in G.items() if len(a)>=2),'/ 판정 없는 조합',len(new),'/ 통합 판정인데 남은 변형',len(bad))
for x in new: print('  ',*x)
for x in bad: print('  통합 안 됨:',*x)
