import json,glob,re,collections,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
ACT=['설치','설립','창설','축조','편찬','제정','시행','건립','개척','창립','결성','공포','발표','파견','체결','지급','주조','창간','반포','조직','저술','실시','폐지','혁파','해산','반환','개편','진압','수복','점령','함락','시해','천도','진출','축출','탈환','선포','게재','책봉','준설','도입','주도','발발','획득','확보','건의','기용','운영','추진','간행','유통','복속','병합','멸망','침입','개설','발급','개정','창건','제작','보급','중건','철폐','구성','교환','조판','정비','수립','조성','증설']
A='|'.join(sorted(set(ACT),key=len,reverse=True))
# 붙이지 않기로 판정한 것 (행위가 주체를 바꾸는 자리)
SKIP=set()
for l in open('analysis/scripts/action_ok.tsv',encoding='utf-8').read().splitlines()[1:]:
    p2=l.split('\t')
    if len(p2)>=2: SKIP.add((p2[0],p2[1]))
hit=[]
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    for q in json.load(open(f,encoding='utf-8')):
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
                ks=[s.split(':')[0].strip() for p in body.split(',') for s in p.split(' > ') if s.split(':')[0].strip()]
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

