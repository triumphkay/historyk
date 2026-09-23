# -*- coding: utf-8 -*-
import json, os, re, collections
H=os.path.expanduser
def nm(t): return re.sub(r'[^가-힣A-Za-z0-9]','',str(t))
def toks(t): return [x for x in re.split(r'[\s·,]+',str(t)) if len(x)>=2]
def cov(h,src):
    tk=toks(h)
    return 1.0 if not tk else sum(1 for t in tk if nm(t) in src)/len(tk)
zero=[]; part=[]
for s in range(57,78):
    raw={q['number']:q for q in json.load(open(H(f"~/mnt/historyk/data-pipeline/sources/original/{s}.json")))}
    ana={q['number']:q for q in json.load(open(H(f"~/hk/conv_{s}.json"),encoding='utf-8'))}
    for n,a in ana.items():
        r=raw[n]
        whole=nm(" ".join(r.get('passage-origin',[])+(r.get('timeline') or [])+[r.get('question','')]+r['options']+(r.get('statements') or [])))
        psrc=nm(" ".join(r.get('passage-origin',[])+(r.get('timeline') or [])+[r.get('question','')]))
        for x in a.get('passage',[])+a.get('targets',[])+(a.get('timeline') or []):
            h=x.get('hint')
            if not h: continue
            c=cov(h,psrc)
            if c<0.5:
                (zero if cov(h,whole)==0 else part).append((s,n,'지문',h,round(cov(h,whole),2)))
        pool=r['statements'] if r.get('statements') else r['options']
        for o in a['options']:
            h=o.get('hint'); i=o.get('n')
            if not h or not i or i>len(pool): continue
            if cov(h,nm(pool[i-1]))<0.5:
                (zero if cov(h,whole)==0 else part).append((s,n,f"선택지{i}",h,round(cov(h,whole),2)))
print(f"원문에 아예 없는 표현 {len(zero)}건 / 다른 위치에는 있는 표현 {len(part)}건\n")
print("--- 원문 어디에도 없는 힌트 ---")
for x in zero: print("  ",x)
