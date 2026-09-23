# -*- coding: utf-8 -*-
"""키워드 합치기: 가급적 하나로 모으되, 같은 요구조건에서 답이 갈리면 합치지 않는다."""
import csv, os, re, sys, collections, itertools
H=os.path.expanduser
B=H("~/hk")
S=list(range(57,78))
DRY = '--apply' not in sys.argv
rows=[]
for s in S:
    for suf in ('','_오답'):
        for r in csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding="utf-8-sig")):
            r['_s']=s; r['_w']=suf; rows.append(r)
def nm(t): return re.sub(r'[^가-힣A-Za-z0-9]','',t)
def tok(t): return {x for x in re.split(r'[\s·,]+',t) if len(x)>=2}
import evt
BLOCK=evt.blocker(rows)
cnt=collections.Counter(r['고유 키워드'] for r in rows)
def build(rs):
    d=collections.defaultdict(set)
    for r in rs: d[(r['고유 키워드'],r['표준 요구조건'])].add(r['정답'])
    return d
def conflicts(d): return {k for k,v in d.items() if len(v)>1}
base=conflicts(build(rows))
KW=[k for k in sorted(cnt, key=lambda k:(-cnt[k], len(k))) if len(nm(k))>=2]
cand=[]
# A) 긴 쪽이 짧은 쪽 + 일반적인 동작어 꼬리일 때만 — 뜻이 바뀌는 꼬리는 떼지 않는다
# 떼도 되는 꼬리: 그 대상이 '생겨난' 순간이라 밑동과 같은 것을 가리킨다
TAIL={'설치','설립','창설','창건','건립','축조','편찬','저술','간행','발행','창간','발간',
      '제정','반포','공포','시행','실시','조직','결성','작성','체결','조인','선포','수립',
      '도입','제작','조성','개설','설정','완성','개최','파견','지급','운영','달성','발발'}
# 떼면 안 되는 꼬리: 없어지거나 바뀌거나 되돌아간 '별개의 사건'이라 타입도 사건/활동이 된다
#   청해진 설치(828) vs 청해진 폐지(851),  동북 9성 축조(1107) vs 동북 9성 반환(1109)
EVENT={'폐지','혁파','해산','해체','반환','환수','철폐','개편','진압','수복','탄압',
       '함락','점령','승전','항전','교유','유배','처형','축출','몰락','멸망'}
for a,b in itertools.combinations(KW,2):
    na,nb=nm(a),nm(b)
    if na==nb: continue
    lo,hi=(a,b) if nb.startswith(na) else ((b,a) if na.startswith(nb) else (None,None))
    if not lo: continue
    extra=[t for t in re.split(r'[\s·,]+',hi) if t and t not in tok(lo)]
    if extra and all(t in TAIL for t in extra) and not BLOCK(hi,lo): cand.append((hi,lo))
# B) 낱말이 겹치고 (요구조건,답) 구성이 같은 경우 — 드문 쪽을 잦은 쪽으로
pair=collections.defaultdict(set)
for r in rows: pair[r['고유 키워드']].add((r['표준 요구조건'],r['정답']))
idx=collections.defaultdict(set)
for k in KW:
    for t in tok(k): idx[t].add(k)
for t,ks in idx.items():
    if len(ks)>60: continue
    for a,b in itertools.combinations(sorted(ks),2):
        # 한쪽 낱말이 다른 쪽에 모두 들어 있어야 한다.
        # 낱말 하나만 겹치는 것으로는 부족하다 — '진주 대첩'과 '명량 대첩'은 서로 다른 사실이다.
        if pair[a]==pair[b] and (tok(a)<=tok(b) or tok(b)<=tok(a)):
            lo,hi=(a,b) if cnt[a]<cnt[b] else (b,a)
            cand.append((lo,hi))
ren={}; ok=[]
for src,dst in cand:
    s0=ren.get(src,src); d0=ren.get(dst,dst)
    if s0==d0: continue
    def res0(k):
        seen=set()
        while k in ren and ren[k]!=k and k not in seen: seen.add(k); k=ren[k]
        return k
    trial={**ren, src:d0}
    def res(k):
        seen=set()
        while k in trial and trial[k]!=k and k not in seen: seen.add(k); k=trial[k]
        return k
    tmp=[{**r,'고유 키워드':res(r['고유 키워드'])} for r in rows]
    if conflicts(build(tmp))-base: continue        # 새 충돌이 생기면 합치지 않는다
    # 연쇄로 끌려오는 키워드까지 최종 목적지와 낱말 포함 관계여야 한다
    moved=[src]+[k for k in ren if res0(k)==s0]
    def rel(a,b): return tok(a)<=tok(b) or tok(b)<=tok(a) or nm(a).startswith(nm(b)) or nm(b).startswith(nm(a))
    if not all(rel(k,d0) for k in moved): continue
    ren[src]=d0; ok.append((src,d0))
odd=[(a,b) for a,b in ok if not (tok(a)<=tok(b) or tok(b)<=tok(a) or nm(a).startswith(nm(b)) or nm(b).startswith(nm(a)))]
if odd:
    print(f"  ! 낱말 포함 관계가 아닌 병합 {len(odd)}쌍 (연쇄로 생긴 것):")
    for a,b in odd: print(f"    {a}  →  {b}")
print(f"합칠 수 있는 키워드: {len(ok)}쌍")
before=len(cnt)
after=len({ren.get(k,k) for k in cnt})
print(f"고유 키워드 {before} → {after} ({before-after}개 감소)\n")
for a,b in ok[:50]: print(f"   {a}  →  {b}")
if not DRY:
    for s in S:
        for suf in ('','_오답'):
            p=f"{B}/{s}{suf}.csv"; rs=list(csv.DictReader(open(p,encoding="utf-8-sig")))
            for r in rs:
                k=r['고유 키워드']
                while k in ren and ren[k]!=k: k=ren[k]
                r['고유 키워드']=k
            with open(p,"w",encoding="utf-8-sig",newline="") as fp:
                w=csv.DictWriter(fp,fieldnames=list(rs[0].keys())); w.writeheader(); [w.writerow(r) for r in rs]
    import json
    json.dump(ren, open(H("~/hk/kwmerge.json"),"w"), ensure_ascii=False, indent=1)
    print("\n적용 완료 (kwmerge.json 에 기록)")
