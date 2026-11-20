# B-7: kfix.tsv 의 AI 판정(오답풀 분류)을 K 가 json 에서 보도록 표시한다 (--mark).
# 키워드가 정답으로 쓰인 첫 문항의 check 에 `[분류]` 한 줄. 정답으로 더 안 쓰이는 AI 행은 보고만 한다.
import json,glob,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as ac
os.chdir(ac.ROOT)
dt=re.compile(r'\s(?:-\d{1,4}|\d{3,4})년.*$')
AI=[]
for l in open('analysis/scripts/kfix.tsv',encoding='utf-8').read().splitlines():
    if not l or l.startswith('#') or l.startswith('키워드\t'): continue
    p=l.split('\t')
    if len(p)>=3 and p[2]=='AI': AI.append((p[0],p[1]))
use=collections.defaultdict(list)
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        qid=f"{rd}-{q['number']}"
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                s=str(s)
                if ' - ' not in s: continue
                head,tail=s.rsplit(' - ',1)
                m=re.search(r'\[([^\]]*)\]\s*$',head)
                for a in tail.split(','):
                    a=dt.sub('',a.strip()).strip()
                    if a: use[ac.split.get(a,a)].append((qid,k[:2].upper()+str(i+1)))
                if m:
                    for part in m.group(1).split(','):
                        for b in part.split(' > ')[1:]:
                            b=re.split(r'[:@]',b)[0].strip()
                            if b: use[b].append((qid,k[:2].upper()+str(i+1)))
marks=collections.defaultdict(list); unused=[]
def qsort(x): return tuple(map(int,x[0].split('-')))
for kw,cl in AI:
    us=sorted(set(use.get(kw,[])),key=qsort)
    if not us: unused.append(kw); continue
    qid,pl=us[0]
    marks[qid].append(f"[분류] `{kw}` 의 오답풀 분류를 `{cl}` 로 제안 (AI, 정답으로 쓰인 자리 {len(us)}곳: {' '.join(q for q,_ in us[:5])}) → 맞으면 비워 두고, 틀리면 note 에 분류를 적는다")
print('AI 판정',len(AI),'표시 문항',len(marks),'정답으로 안 쓰임',unused)
if '--mark' in sys.argv:
    from checkmark import write_marks
    print('바뀐 check',write_marks('[분류]',marks))
