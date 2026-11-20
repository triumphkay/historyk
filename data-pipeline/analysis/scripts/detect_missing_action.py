import json,glob,re,collections,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ACT=[w.strip() for w in open('hardcodes/actions.txt',encoding='utf-8') if w.strip() and not w.startswith('#')]  # 행위어는 hardcodes/actions.txt 하나에서 읽는다
A='|'.join(sorted(set(ACT),key=len,reverse=True))
# 붙이지 않기로 판정한 것 (행위가 주체를 바꾸는 자리)
SKIP=set()
for l in open('analysis/scripts/action_ok.tsv',encoding='utf-8').read().splitlines()[1:]:
    p2=l.split('\t')
    if len(p2)>=2: SKIP.add((p2[0],p2[1]))
hit=[]
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        opts=q.get('options') or []; stm=q.get('statements') or []
        for fld in ('passage-analyze','analyze'):
            src=(stm if q.get('form')=='보기형식' else opts) if fld=='analyze' else []
            for i,l in enumerate([str(x) for x in (q.get(fld) or [])]):
                if ' - ' not in l: continue
                head=l.rsplit(' - ',1)[0]
                m=re.search(r'^(.*?)\[([^\]]*)\]\s*$',head)
                if not m: continue          # 대괄호가 없으면 실제 문구 = 키워드다
                raw,body=m.group(1).strip(),m.group(2)
                if not body.strip(): continue
                ks=[re.split(r'[:@]',s)[0].strip() for p in body.split(',') for s in p.split(' > ') if re.split(r'[:@]',s)[0].strip()]
                otxt=(src[i] if i<len(src) else '')
                for k in ks:
                    if re.search(r'('+A+r')$',k): continue        # 이미 행위가 붙었다
                    # 원문·실제 문구에서 그 키워드 바로 뒤에 행위어가 오는가
                    for t in (raw,otxt):
                        mm=re.search(re.escape(k)+r'[을를이가에의\s]{0,4}('+A+r')',t)
                        if mm and (k,mm.group(1)) not in SKIP: hit.append((rd,q['number'],fld,i+1,k,mm.group(1),l)); break
print(f'대괄호에 행위가 빠진 자리: {len(hit)}곳\n')
c=collections.Counter((x[4],x[5]) for x in hit)
for (k,a),n in c.most_common(40): print(f'  {n:>2}곳  `{k}` → `{k} {a}`')
print(f'\n... {len(c)}종')

