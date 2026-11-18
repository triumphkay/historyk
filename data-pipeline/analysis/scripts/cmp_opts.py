# 데이터 세션 도구 (11-18). 두 빌드의 오답 보기를 견준다 — 바뀐 정답 수, 앞 4개가 바뀐 것, K 판정(확인·점검) 여부.
#   python3 data-pipeline/analysis/scripts/cmp_opts.py <전 output 폴더> <후 output 폴더> data-pipeline/hardcodes/review-decisions.json
import json,sys,collections
a=json.load(open(sys.argv[1]+'/distractors.json',encoding='utf-8'))['cards']
b=json.load(open(sys.argv[2]+'/distractors.json',encoding='utf-8'))['cards']
cards={c['card_id']:c for c in json.load(open(sys.argv[2]+'/cards.json',encoding='utf-8'))['cards']}
img={}
try:
    for c in json.load(open(sys.argv[2]+'/image_cards.json',encoding='utf-8'))['cards']: img[c['card_id']]=c
except Exception: pass
D=json.load(open(sys.argv[3],encoding='utf-8'))['판정'] if len(sys.argv)>3 else {}
def dec(c,nm):
    if not c: return ''
    if c['answers'] and isinstance(c['answers'][0],str):   # 이미지 카드
        k=(c.get('review_keys') or {}).get(nm)
        for kk in (k,f"{c['card_id']}|{nm}"):
            if kk in D: return D[kk].get('status','')
        return ''
    for a_ in c['answers']:
        if a_['name']==nm:
            k=a_.get('review_key')
            for kk in (k,f"{c['card_id']}|{nm}"):
                if kk in D: return D[kk].get('status','')
    # 복수 정답: 다른 정답 키
    for a_ in c['answers']:
        k=a_.get('review_key')
        if k in D: return D[k].get('status','')+'(다른 정답 키)'
    return ''
full=f4=0; rows=[]; P=collections.Counter()
for cid in sorted(set(a)|set(b)):
    for nm in sorted(set(a.get(cid,{}).get('answers',{}))|set(b.get(cid,{}).get('answers',{}))):
        oa=a.get(cid,{}).get('answers',{}).get(nm,{}); ob=b.get(cid,{}).get('answers',{}).get(nm,{})
        la=[(o['display'],o['source']) for o in oa.get('options',[])]; lb=[(o['display'],o['source']) for o in ob.get('options',[])]
        if oa.get('priority')!=ob.get('priority'): P[(oa.get('priority'),ob.get('priority'))]+=1
        if la!=lb:
            full+=1
            c=cards.get(cid) or img.get(cid)
            ch4=set(x for x,_ in la[:4])!=set(x for x,_ in lb[:4])
            f4+=ch4
            rows.append((ch4,(c or {}).get('front_a','?'),nm,dec(c,nm),'제외' if (c or {}).get('excluded') else '',' · '.join(f"{x}({s})" for x,s in la),' · '.join(f"{x}({s})" for x,s in lb)))
print('바뀐 정답',full,'앞 4개 바뀜',f4,'우선순위 변화',dict(P))
for r in sorted(rows,key=lambda r:(not r[0],r[1])):
    print(('[앞4]' if r[0] else '[예비]'),r[1],'→',r[2],'|',r[3] or '판정 없음',r[4])
    print('   전:',r[5]); print('   후:',r[6])
