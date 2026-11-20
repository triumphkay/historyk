import json,re,glob,collections,sqlite3,os
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
os.makedirs('analysis/_scratch',exist_ok=True)
dt=re.compile(r'\s(?:-\d{1,4}|\d{3,4})년(\s*\d{1,2}월)?(\s*\d{1,2}일)?$')
jkw=collections.Counter(); ar=collections.Counter(); ae=collections.Counter(); pre=set(); mid=collections.Counter()
for f in glob.glob('sources/handchecked/*.json'):
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        if q.get('type')=='수집 제외': continue   # 카드로 만들지 않는 문항
        isp=q.get('type')=='선사시대'
        for fld in ('passage-analyze','analyze'):
            for x in (q.get(fld) or []):
                l=str(x)
                if not l.strip() or l=='-': continue
                m=re.search(r'\[([^\]]*)\]',l)
                has=(m is None) or bool(re.split(r'[:@]',m.group(1))[0].strip())   # [] · [@분류] 줄은 카드가 없다 (6.2)
                body=m.group(1) if m else l.split(' - ')[0]
                for p in body.split(','):
                    for seg in p.split(' > '):
                        seg=re.split(r'[:@]',seg)[0].strip()   # :요구조건 @분류 꼬리를 뗀다
                        if not seg: continue
                        jkw[seg]+=1
                        if isp and not re.match(r'^(구석기|신석기|청동기|철기)$',seg): pre.add(seg)
                # `[A > B]` 의 B 는 A 카드의 정답이다 — 분류가 필요하다
                for p in body.split(','):            # `[A > B, C > B]` 는 2단 두 개 — 쉼표 조각마다 따로 본다
                    for sg in p.split(' > ')[1:]:
                        t=re.split(r'[:@]',sg)[0].strip()
                        if t: mid[t]+=1
                if ' - ' in l:
                    for a in l.rsplit(' - ',1)[1].split(','):
                        a=dt.sub('',a.strip()).strip()
                        if a: (ar if has else ae)[a]+=1
U=set(jkw)|set(ar)|set(ae)
# 정답으로만 쓰인 키워드(`[]` 줄의 정답)도 레지스트리에 넣는다 — 오답 풀을 가르려면 분류가 필요하다
keep=sorted(U)
json.dump({'keep':keep,'jkw':jkw,'ar':ar,'ae':ae,'mid':mid,'pre':sorted(pre)},open('analysis/_scratch/u.json','w'),ensure_ascii=False)
print('keep',len(keep),'pre',len(pre))
