# 데이터 세션 도구 (11-18). 빌드 결과 점검 — 보기 중복·보기=정답·상하위 오답·나라 질문·질문 낱말·판정 짝·DB review 상태.
#   python3 data-pipeline/analysis/scripts/audit_cards.py <data-pipeline 경로>
import json,csv,re,collections,sqlite3,glob,sys,os
B=sys.argv[1]; os.chdir(B)
L=lambda p:(lambda d:(d['cards'] if isinstance(d,dict) and 'cards' in d else d))(json.load(open(p,encoding='utf-8')))
cl=L('output/cards.json'); cl=cl if isinstance(cl,list) else list(cl.values())
ic=L('output/image_cards.json'); ic=ic if isinstance(ic,list) else list(ic.values())
D=L('output/distractors.json'); Q=L('output/questions.json')
R={r[0]:r[1] for r in csv.reader(open('analysis/keyword-registry-draft.tsv',encoding='utf-8'),delimiter='\t') if len(r)>1}
QN=json.load(open('hardcodes/question-names.json',encoding='utf-8'))
ACT={l.strip() for l in open('hardcodes/actions.txt',encoding='utf-8') if l.strip() and not l.startswith('#')}
def noun(c):
    p=(c or '').split(' > ')
    for i in range(len(p),0,-1):
        if ' > '.join(p[:i]) in QN['분류']: return QN['분류'][' > '.join(p[:i])]
    return None
out=collections.OrderedDict(); ex=collections.defaultdict(list)
def chk(name,cond,e=None):
    out[name]=out.get(name,0)+(0 if cond else 1)
    if not cond and e is not None and len(ex[name])<5: ex[name].append(e)
ids=collections.Counter(c['card_id'] for c in cl+ic); chk('card_id 중복',all(v==1 for v in ids.values()))
rks=[a['review_key'] for c in cl for a in c['answers']]+[k for c in ic for k in c.get('review_keys',{}).values()]
out['review_key 수']=len(rks); chk('review_key 중복',len(rks)==len(set(rks)))
chk('review_key 빠진 정답',all(a.get('review_key') for c in cl for a in c['answers']))
# [] · [@분류] 줄에서 카드가 나오지 않는다
JL={}
for f in glob.glob('sources/handchecked/*.json'):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        for i,l in enumerate(q.get('passage-analyze') or []): JL[(rd,q['number'],'지문',i+1)]=l
        for i,l in enumerate(q.get('analyze') or []): JL[(rd,q['number'],f'선택지{i+1}',i+1)]=l
for c in cl:
    for s in c['sources']:
        l=JL.get((s['exam'],s['no'],s['place'],s['line']))
        if l is None: continue
        m=re.search(r'\[([^\]]*)\]\s*-',l)
        chk('[]·[@분류] 줄에서 나온 카드', not (m and not re.split(r'[:@]',m.group(1))[0].strip() and s.get('how')!='2단 A'), (c['front_a'],l[:60]))
multi=[c for c in cl if c.get('multi')]; out['복수 정답 카드']=len(multi)
for c in multi:
    a0=c['answers'][0]['name']; x=D[c['card_id']]['answers'][a0]; need=5-len(c['answers'])
    chk('복수 정답: 1형이거나 6조 직계제',c['form']=='1형' or c['keyword']=='6조 직계제',c['keyword'])
    chk('복수 정답: 오답 수',len(x['options'])>=need,c['keyword'])
    chk('복수 정답: 질문 (모두 고르시오)',Q[c['card_id']][a0]['question'].endswith('(모두 고르시오)'),c['keyword'])
    chk('복수 정답: 오답에 정답 없음',not ({o['name'] for o in x['options']}&{a['name'] for a in c['answers']}),c['keyword'])
# 보기 점검 (글·이미지)
CAT={c['card_id']:c['category'] for c in cl}; CAT.update({c['card_id']:c['category'] for c in ic})
nat=0
for cid,c in D.items():
    card=next((x for x in cl if x['card_id']==cid),None)
    acc=set()
    if card:
        for a in card['answers']: acc|=set(a.get('accept',[a['name']]))|{a['name'],a.get('display',a['name'])}
    for a,x in c['answers'].items():
        ds=[o['display'] for o in x['options']]
        chk('보기 표시 중복',len(ds)==len(set(ds)),(cid,a,ds))
        chk('보기 = 정답(받는 값)',not (set(ds)|{o['name'] for o in x['options']})&(acc|{a}),(a,ds))
        chk('앞 4개 오답끼리 상하위 사유',not any(r.startswith('오답끼리 상하위') for r in x['review']),a)
        q=Q.get(cid,{}).get(a,{}).get('question','')
        if re.search(r'(어느 나라|관련된 나라는|나라는\?)',q):
            nat+=1
            chk('나라 질문에 나라 아닌 오답',all(R.get(o['name']) in ('단체 > 국가',None) for o in x['options']),(q[-20:],[o['name'] for o in x['options'] if R.get(o['name']) not in ('단체 > 국가',None)]))
        cat=CAT.get(cid) or ''
        if cat and not cat.startswith(('사건','고유키워드')):
            for o in x['options']:
                t=o['display'].split(' ')
                chk('사건 아닌 카드 보기에 행위 붙은 이름',not(len(t)>=2 and t[-1] in ACT and R.get(o['name'],'')!='제도 > 정책' and not (R.get(o['name'],'') or '').startswith('사건')),(q[-20:],o['display']))
out['나라 질문 정답']=nat
# 대한제국 2형 질문
for cid,qq in Q.items():
    for a,v in qq.items():
        if a=='대한제국': chk('대한제국을 나라로 묻는 질문','어느 나라' not in v['question'],v['question'])
# 1형 질문 낱말 = 분류 낱말
for c in cl:
    if c['form']!='1형' or not c['category'] or c['category'].startswith('고유키워드'): continue
    nn=noun(c['category'])
    for a in c['answers']:
        v=Q[c['card_id']][a['name']]
        nns=[nn]+(['운동','난','사화','전투'] if c['category'].startswith('사건') else [])   # K 11-18 끝말 규칙
        rel=bool(re.match(r'^.+의 (손자|아들|딸|스승|제자|전신|후신|동생|아버지|어머니|왕비)(은|는)\?',v['question']))   # 관계 제시 (4-3)
        if v['source'].startswith('생성') and nn: chk('1형 질문 낱말 ≠ 분류',rel or any((w+'은?') in v['question'] or (w+'는?') in v['question'] or ('어느 '+w) in v['question'] or v['source']=='생성 (복수 정답)' and w in v['question'] for w in nns),(v['question'],c['category']))
# 판정
dec=json.load(open('hardcodes/review-decisions.json',encoding='utf-8'))['판정']
allk=set(rks)|{f"{c['card_id']}|{a['name']}" for c in cl for a in c['answers']}|{f"{c['card_id']}|{n}" for c in ic for n in c['answers']}
out['K 판정']=len(dec); chk('판정 짝 없음',all(k in allk for k in dec),[k for k in dec if k not in allk][:3])
db=sqlite3.connect('file:output/historyk.db?mode=ro',uri=True)
out['DB review 우선순위(정답)']=dict(db.execute("select priority,count(distinct card_id||'|'||answer) from review group by priority").fetchall())
out['DB review status(정답)']=dict(db.execute("select status,count(distinct card_id||'|'||answer) from review group by status").fetchall())
decided={k for k,v in dec.items() if v.get('status') in ('확인','수정')}
rk2={a['review_key']:(c['card_id'],a['name']) for c in cl for a in c['answers']}
miss=[k for k in decided if k in rk2 and D[rk2[k][0]]['answers'][rk2[k][1]].get('review_all') and not db.execute("select 1 from review where card_id=? and answer=?",rk2[k]).fetchone()]
chk('확인·수정한 검토 대상의 review 줄 빠짐',not miss,miss[:3])
out['K 확인 카드 중 판정 뒤 앞 4개 오답이 바뀐 것']='(판정 때 보기를 저장하지 않아 알 수 없음)'
for k,v in out.items(): print(f"{k}: {v}"+(f"   예: {ex[k]}" if ex.get(k) else ''))
