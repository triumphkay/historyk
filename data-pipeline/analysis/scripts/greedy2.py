import sqlite3, json, collections, os
DB=os.path.expanduser("~/mnt/historyk/data-pipeline/database/korean-history.db")
c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
rows=[dict(r) for r in c.execute("select * from sessions")]
J=lambda s: json.loads(s or '[]')
items=[]
for r in rows:
    pa=J(r['passage_analyze']); oa=J(r['option_analyze']); ans=r['answer']
    if not ans or ans>len(oa): continue
    p=[x.strip() for x in pa if x and x.strip()]
    cc=oa[ans-1].strip() if oa[ans-1] else None
    items.append(dict(s=r['session'],sc=r['score'] or 0,p=p,c=cc,type=r['type']))
NS=len(set(i['s'] for i in items))
freq=collections.Counter()
for it in items:
    for x in it['p']: freq[x]+=1
    if it['c']: freq[it['c']]+=1

def missing(it,K):
    need=set()
    if it['c'] and it['c'] not in K: need.add(it['c'])
    if it['p'] and not (set(it['p'])&K):
        need.add(max(it['p'],key=lambda x:freq[x]))
    return need

K=set(); pts=0; curve=[]; marks={}
unsolved=list(items)
while unsolved:
    best=None;bestr=-1
    for it in unsolved:
        m=missing(it,K)
        if not m: best=it;bestr=1e9;break
        r=it['sc']/len(m)
        if r>bestr: bestr=r;best=it
    m=missing(best,K)
    K|=m
    # 새로 풀린 문항 집계
    still=[]
    for it in unsolved:
        if missing(it,K): still.append(it)
        else: pts+=it['sc']
    unsolved=still
    avg=pts/NS
    curve.append((len(K),round(avg,2)))
    for t in (50,60,70,80,85,90,95,99):
        if t not in marks and avg>=t: marks[t]=len(K)
print("총 clue 수:",len(K),"최종 평균점:",round(pts/NS,1))
print("도달 지점:",{f"{k}점":f"{v}개" for k,v in sorted(marks.items())})
print()
print("커버리지 곡선 (clue수 → 평균점):")
seen=set()
for n,a in curve:
    b=n//50*50
    if b not in seen and n>=b and b>0:
        seen.add(b); print(f"   {b:4d}개 → {a:5.1f}점")
print()
# 90점 시점의 clue set 저장
K2=set(); pts2=0; unsolved=list(items); K90=None
while unsolved:
    best=None;bestr=-1
    for it in unsolved:
        m=missing(it,K2)
        if not m: best=it;bestr=1e9;break
        r=it['sc']/len(m)
        if r>bestr: bestr=r;best=it
    K2|=missing(best,K2)
    still=[]
    for it in unsolved:
        if missing(it,K2): still.append(it)
        else: pts2+=it['sc']
    unsolved=still
    if pts2/NS>=90 and K90 is None: K90=set(K2); break
json.dump(sorted(K90),open(os.path.expanduser("~/hk/k90.json"),"w"),ensure_ascii=False,indent=1)
print("90점 커버 clue 수:",len(K90))
# 90점 셋에 안 들어간 문항 유형
rest=collections.Counter()
for it in items:
    if missing(it,K90): rest[it['type']]+=it['sc']
print("90점 셋으로 못 푸는 배점(유형별, 21회 합계):",rest.most_common(12))
