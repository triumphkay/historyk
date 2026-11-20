# 연도 검증: 정답 `나라 왕 YYYY년` 의 연도가 timetable.json 의 그 왕(또는 시대·나라) 재위·존속 기간 안에 있는가 (PROJECT.md 2.3 — 67-5 `신라 무열왕 663년` 같은 오류).
# 결과: analysis/_scratch/year-mismatch.tsv. 기간 정보가 없는 이름은 건너뛴다.
import json,glob,re,os,sys
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
T=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
R={}   # 이름 → (from,to)
def yr(s):
    m=re.match(r'^(-?\d+)',str(s))   # '1919-03-01', '-37-02', '1873' 모두 앞의 연도만 (11-09 고침 — 전에는 날짜형을 못 읽어 대부분 건너뛰었다)
    return int(m.group(1)) if m else None
for e in T:
    for g in e.get('group',[]):
        it=g.get('item')
        if g.get('from') and g.get('to'): R[it]=(yr(g['from']),yr(g['to']))
        for sb in g.get('sub',[]):
            if sb.get('from') and sb.get('to'): R[sb['name']]=(yr(sb['from']),yr(sb['to']))
        for pd in g.get('period',[]):
            ag=pd.get('age'); era=f'{it} {ag}'.strip() if ag else it
            pf,pt=yr(pd.get('from')),yr(pd.get('to'))
            if pf is not None and pt is not None:
                R.setdefault(era,(pf,pt))
                if it not in R or R[it][0] is None: R[it]=(pf,pt)
                else: a,b=R[it]; R[it]=(min(a,pf),max(b,pt))
            for kk in pd.get('list',[]):
                if kk.get('from') and kk.get('to'):
                    for nm in [kk.get('name')]+list(kk.get('alias',[])):
                        if nm:
                            for key in (f'{it} {nm}',f'{it} {ag} {nm}'.strip()):   # 같은 이름이 여러 번(이승만 정부 1~3대, 고종 섭정기·개항기) 나오면 합친다
                                a_,b_=yr(kk['from']),yr(kk['to'])
                                R[key]=(min(R[key][0],a_),max(R[key][1],b_)) if key in R else (a_,b_)
bad=[]; n=0; unknown=set()
pat=re.compile(r'^(.*?)\s+(-\d{1,4}|\d{3,4})년')
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=f[-7:-5]
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                s=str(s)
                if ' - ' not in s: continue
                for a in s.rpartition(' - ')[2].split(','):
                    m=pat.match(a.strip())
                    if not m: continue
                    name,y=m.group(1).strip(),int(m.group(2)); n+=1
                    if name not in R: unknown.add(name); continue
                    lo,hi=R[name]
                    if lo is None or hi is None: continue
                    if not lo-1<=y<=hi+1: bad.append((f"{rd}-{q['number']}",k[:2].upper()+str(i+1),a.strip(),f'{lo}~{hi}'))
print(f'연도 달린 정답 {n}개 중 재위·존속 기간 밖 {len(bad)}개 (기간 정보 없는 이름 {len(unknown)}종)')
with open('analysis/_scratch/year-mismatch.tsv','w',encoding='utf-8') as w:
    w.write('문항\t줄\t정답\t기간\n')
    for b in bad: w.write('\t'.join(b)+'\n')
for b in bad: print(' ',*b)
if unknown: print('[오류] 시대값이 아닌 정답에 날짜가 붙었다 — 날짜는 시대값(왕·정권·시대) 정답에만 붙인다:',sorted(unknown))
