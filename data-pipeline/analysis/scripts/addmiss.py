# -*- coding: utf-8 -*-
"""findmiss 가 찾은 '지문에 있으나 안 뽑힌 힌트'를 채운다."""
import json, os, csv, re, collections
exec(open(os.path.expanduser("~/hk/findmiss.py"),encoding='utf-8').read().split("hits=[]")[0])
SKIP={(69,46,'포항 제철소 1기 준공')}     # 기존 '포항 제철소 준공' 과 사실상 같은 말
added=collections.defaultdict(list)
for s in S:
    raw={q['number']:q for q in json.load(open(f"{B}/{s}.json"))}
    p=H(f"~/hk/conv_{s}.json"); d=json.load(open(p,encoding='utf-8')); ch=0
    for q in d:
        n=q['number']; r=raw.get(n)
        if not r or not (1<=r.get('answer',0)<=len(r['options'])): continue
        req=req_of(q); P=q.get('passage',[])+q.get('targets',[])
        pans={x.get('answer') for x in P if x.get('answer')}
        if not pans or len(pans)>2: continue
        pansn={nm(a) for a in pans}
        used={nm(x.get('hint')) for x in P+(q.get('timeline') or [])+q['options'] if x.get('hint')}
        txt=nm(" ".join(r.get('passage-origin',[])))
        for k,nk,pairs in V:
            if nk not in txt or (s,n,k) in SKIP: continue
            if any(nk in u or u in nk for u in used): continue
            if any(nk in a or a in nk for a in pansn): continue
            m=[a for rq,a in pairs if rq==req and a in pans]
            if not m: continue
            q.setdefault('passage',[]).append({'hint':k,'answer':m[0]})
            used.add(nk); added[s].append((n,k,m[0])); ch+=1
    if ch: json.dump(d,open(p,"w"),ensure_ascii=False,indent=1)
tot=0
for s in sorted(added):
    for n,k,a in added[s]: print(f"  {s}회 {n:2d}번  + '{k}' → {a}"); tot+=1
print(f"\n{tot}개 힌트 추가")
