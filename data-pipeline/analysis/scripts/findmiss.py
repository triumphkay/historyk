# -*- coding: utf-8 -*-
"""지문 원문에 이미 우리 키워드 사전의 낱말이 들어 있는데 힌트로 뽑히지 않은 곳을 찾는다.
   그중에서도 '그 키워드의 답이 이 문항 지문의 답과 같은' 경우만 고른다 = 놓친 카드."""
import json, os, csv, re, collections
H=os.path.expanduser
B=H("~/mnt/historyk/data-pipeline/sources/original")
S=list(range(57,78))
REQ={'시대':'해당 시대/국가','시기':'해당 시대/국가','국가':'해당 시대/국가','정부':'해당 시대/국가',
 '선사시대':'해당 시대/국가','왕':'실시한 국왕','인물':'주도/관련 인물','사건':'촉발/관련 사건',
 '주제':'해당 제도/기구','기구':'해당 제도/기구','개혁':'해당 제도/기구','제도':'해당 제도/기구',
 '단체':'소속 단체/부대','군사조직':'소속 단체/부대','의병':'소속 단체/부대','사절단':'소속 단체/부대',
 '지역':'관련 지역/장소','조약':'체결 조약/법령','헌법':'체결 조약/법령','상대국가':'대립 상대',
 '문화유산':'문화유산/양식','궁궐':'문화유산/양식','역사서':'문화유산/양식','신문':'문화유산/양식',
 '종교':'종교/사상','신분':'신분/사회','세시풍속':'신분/사회','운동':'촉발/관련 사건','배경':'촉발/관련 사건'}
TIME={'기간형','기간부정형','이후형','이후부정형','이전형','이전부정형','연표형','순서형'}
def req_of(q): return '해당 시기' if q['form'] in TIME else REQ.get(q.get('asks'),'해당 시대/국가')
def nm(t): return re.sub(r'[^가-힣A-Za-z0-9]','',str(t))

vocab=collections.defaultdict(set)
for s in S:
    for suf in ('','_오답'):
        for r in csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding='utf-8-sig')):
            vocab[r['고유 키워드']].add((r['표준 요구조건'], r['정답']))
V=[(k,nm(k),v) for k,v in vocab.items() if len(nm(k))>=4]

hits=[]
for s in S:
    raw={q['number']:q for q in json.load(open(f"{B}/{s}.json"))}
    ana={q['number']:q for q in json.load(open(H(f"~/hk/conv_{s}.json"),encoding='utf-8'))}
    for n,q in ana.items():
        r=raw[n]
        if not (1<=r.get('answer',0)<=len(r['options'])): continue
        req=req_of(q)
        P=q.get('passage',[])+q.get('targets',[])
        pans={x.get('answer') for x in P if x.get('answer')}
        if not pans: continue
        used={nm(x.get('hint')) for x in P+(q.get('timeline') or [])+q['options'] if x.get('hint')}
        if len(pans)>2: continue                      # 복수대상형 등은 잡음이 많아 제외
        pansn={nm(a) for a in pans}
        txt=nm(" ".join(r.get('passage-origin',[])))
        for k,nk,pairs in V:
            if nk not in txt: continue
            if any(nk in u or u in nk for u in used): continue      # 이미 다른 힌트에 포함됨
            if any(nk in a or a in nk for a in pansn): continue     # 답과 같은 말
            if any(rq==req and a in pans for rq,a in pairs):
                hits.append((s,n,req,k,sorted(pans)))
print(f"놓친 것으로 보이는 지문 힌트: {len(hits)}건\n")
by=collections.Counter(h[3] for h in hits)
for s,n,req,k,pans in hits[:60]:
    print(f"  {s}회 {n:2d}번 [{req}]  '{k}'  (지문 답 {pans})")
print(f"\n자주 빠진 키워드: {by.most_common(12)}")
