# -*- coding: utf-8 -*-
import json, os, re, csv, collections, sys
H=os.path.expanduser
SES=[int(x) for x in (sys.argv[1:] or range(57,78)) if str(x).isdigit()]
SRC=lambda s: H(f"~/mnt/historyk/data-pipeline/sources/original/{s}.json")
ANA=lambda s: H(f"~/hk/conv_{s}.json")
CSVP=lambda s: H(f"~/mnt/historyk/data-pipeline/sources/original/{s}.csv")
PDT=lambda s: H(f"~/hk/pdftext/{s}.txt")
def nm(t): return re.sub(r'[^가-힣A-Za-z0-9]','',str(t))
def toks(t): return [x for x in re.split(r'[\s·,]+',str(t)) if len(x)>=2]
def cover(h, src):
    tk=toks(h)
    if not tk: return 1.0
    return sum(1 for t in tk if nm(t) in src)/len(tk)
rep=collections.defaultdict(list)
for s in SES:
    raw={q['number']:q for q in json.load(open(SRC(s)))}
    ana={q['number']:q for q in json.load(open(ANA(s),encoding='utf-8'))}
    pdt=nm(open(PDT(s),encoding='utf-8').read()) if os.path.getsize(PDT(s))>1000 else None
    # 1) 문항 집합
    if sorted(raw)!=list(range(1,51)): rep['문항누락'].append((s,sorted(set(range(1,51))-set(raw))))
    if sorted(ana)!=sorted(raw): rep['분석누락'].append((s,sorted(set(raw)-set(ana))))
    tot=0
    for n in sorted(raw):
        r=raw[n]; a=ana.get(n)
        tot+=r['score']
        if not a: continue
        if a.get('score')!=r['score']: rep['배점불일치'].append((s,n,a.get('score'),r['score']))
        nopt=len(r['statements']) if r.get('statements') else len(r['options'])
        if len(a['options'])!=nopt: rep['항목수'].append((s,n,len(a['options']),nopt))
        if not (1<=r['answer']<=len(r['options'])): rep['출제 철회(제외)'].append((s,n,r['answer'])); continue
        # 힌트 근거
        psrc=nm(" ".join(r.get('passage-origin',[])+(r.get('timeline') or [])+[r.get('question','')]))
        for x in a.get('passage',[])+a.get('targets',[])+(a.get('timeline') or []):
            if x.get('hint') and cover(x['hint'],psrc)<0.5:
                rep['지문힌트근거약함'].append((s,n,x['hint']))
            if 'answer' in x and not str(x['answer']).strip(): rep['빈답'].append((s,n,'지문',x.get('hint')))
        pool=r['statements'] if r.get('statements') else r['options']
        for o in a['options']:
            i=o.get('n')
            if o.get('hint') and i and i<=len(pool) and cover(o['hint'],nm(pool[i-1]))<0.5:
                rep['선택지힌트근거약함'].append((s,n,i,o['hint']))
            if 'answer' in o and not str(o['answer']).strip(): rep['빈답'].append((s,n,i,o.get('hint')))
        # PDF 대조
        if pdt:
            if cover(r['question'],pdt)<0.7: rep['PDF발문불일치'].append((s,n,r['question'][:30]))
            for i,t in enumerate(r['options'],1):
                if len(nm(t))>4 and cover(t,pdt)<0.6: rep['PDF선택지불일치'].append((s,n,i,t[:28]))
    if tot!=100: rep['배점합계'].append((s,tot))
    # CSV
    rows=list(csv.DictReader(open(CSVP(s),encoding='utf-8-sig')))+\
         list(csv.DictReader(open(CSVP(s).replace('.csv','_오답.csv'),encoding='utf-8-sig')))
    live=[n for n in ana if 1<=raw[n].get('answer',0)<=len(raw[n]['options'])]   # 철회 문항 제외
    nh=sum(1 for n in live for x in ana[n].get('passage',[])+ana[n].get('targets',[])+(ana[n].get('timeline') or [])+ana[n]['options'] if x.get('hint'))
    if len(rows)!=nh: rep['CSV행수'].append((s,len(rows),nh))
    ids=[r['매핑 ID'] for r in rows]
    if len(set(ids))!=len(ids):
        dup=[k for k,v in collections.Counter(ids).items() if v>1]; rep['ID중복'].append((s,dup[:5]))
    for r in rows:
        if not re.fullmatch(r'\d{7}',r['매핑 ID']): rep['ID형식'].append((s,r['매핑 ID']))
        if not r['고유 키워드'].strip() or not r['정답'].strip(): rep['CSV빈값'].append((s,r['매핑 ID'],r['고유 키워드'],r['정답']))
        if not r['표준 요구조건'].strip() or not r['키워드 타입'].strip(): rep['CSV빈분류'].append((s,r['매핑 ID']))
print("===== 감사 결과 =====")
for k in ['문항누락','분석누락','배점불일치','배점합계','항목수','출제 철회(제외)','정답범위','빈답','CSV행수','ID중복','ID형식','CSV빈값','CSV빈분류','PDF발문불일치','PDF선택지불일치','지문힌트근거약함','선택지힌트근거약함']:
    v=rep.get(k,[])
    print(f"{k:16s} {len(v)}건")
    for x in v[:200]: print("    ",x)
