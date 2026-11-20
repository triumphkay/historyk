"""문항 type ↔ 정답 분류 교차검증.

json 의 `type` 은 정답 선택지의 분류(hardcodes/categories.json 의 이름)다.
정답 선택지의 분석 줄에서 정답 키워드를 뽑아 키워드 목록표의 분류와 같은지 본다.

- type 과 같거나 그 아래 분류면 일치
- type 이 시대 갈래(시대 > 국가·왕·정권)거나 req 가 `시기` 면 시대축끼리는 서로 바꿔 쓸 수 있다
- type `고유키워드` 는 어느 분류든 된다 (정답이 하나로 묶이지 않는 문항)
- type `수집 제외` 는 보지 않는다
어긋난 것은 analysis/_scratch/type-verify-mismatch.tsv 로 떨어진다.
"""
import json,glob,re,collections,os
B=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.makedirs(B+'/analysis/_scratch',exist_ok=True)
reg={}
for l in open(B+'/analysis/keyword-registry-draft.tsv',encoding='utf-8').read().splitlines()[1:]:
    p=l.split('\t')
    if len(p)>=2: reg[p[0]]=p[1]
split=dict(l.split('\t')[:2] for l in open(B+'/analysis/split-applied.tsv',encoding='utf-8').read().splitlines()[1:] if '\t' in l)
dt=re.compile(r'\s*\d{1,4}년(대)?(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
AX={'시대','시대 > 정권','시대 > 국가','시대 > 왕','단체 > 국가','인물 > 왕','선사시대'}   # 시기를 묻는 자리에서는 서로 바꿔 쓴다
def ok(t,c,req):
    if t=='고유키워드': return True
    if t.startswith('시대') and c in AX: return True   # 시대 갈래는 2형용 — 국가·왕·정권·시대 어느 것이든
    if c==t or c.startswith(t+' > '): return True
    if req=='시기' and t in AX and c in AX: return True
    return False
st=collections.Counter(); rows=[]
for f in sorted(glob.glob(B+'/sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        t=q.get('type'); req=q.get('req',''); a=q.get('answer'); az=q.get('analyze') or []
        if t=='수집 제외': st['A 수집 제외']+=1; continue
        if q.get('form') in ('순서형식','연표형식'): st['B 순서·연표 (정답이 키워드가 아님)']+=1; continue
        idxs=[i-1 for i in (q.get('actual-answer') or [])] if q.get('form')=='보기형식' else ([a-1] if isinstance(a,int) and 1<=a<=len(az) else [])
        kws=[]
        for i in idxs:
            if 0<=i<len(az) and ' - ' in az[i]:
                kws+=[split.get(dt.sub('',x.strip()).strip(),dt.sub('',x.strip()).strip()) for x in az[i].rsplit(' - ',1)[1].split(',') if x.strip()]
        kws=[k for k in kws if k]
        if not kws: st['C 정답 키워드 없음']+=1; continue
        cls=[(k,reg.get(k,'')) for k in kws]
        if any(not c for k,c in cls): st['D 분류 없는 정답']+=1; rows.append((f'{rd}-{q["number"]}',t,'; '.join(f'{k}:{c or "?"}' for k,c in cls),'분류 없음')); continue
        if any(ok(t,c,req) for k,c in cls): st['E 일치']+=1
        else:
            st['F 불일치']+=1; rows.append((f'{rd}-{q["number"]}',t,'; '.join(f'{k}:{c}' for k,c in cls),q.get('question','')[:40]))
for k,v in sorted(st.items()): print(v,k)
for r in rows: print('  ','\t'.join(r))
open(B+'/analysis/_scratch/type-verify-mismatch.tsv','w',encoding='utf-8').write('\n'.join('\t'.join(r) for r in rows))
