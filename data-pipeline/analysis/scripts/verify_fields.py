# 6.1 값 제약 검사 (PROJECT.md). 타입·개수·범위를 벗어난 것만 잡는다. 결과: analysis/_scratch/field-errors.tsv
import json,glob,re,os,sys,collections
os.chdir(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
cat=json.load(open('hardcodes/categories.json',encoding='utf-8'))
COND={c['이름'] for c in cat['조건']['목록']}
FORMS={'지문형식','이미지형식','연표형식','순서형식','보기형식'}
# 분류 이름: 트리의 모든 노드 (`A`, `A > B`, `문화 > 유산 > 탑`). 트리 뿌리 `고유키워드` 는 이름에 넣지 않는다
names=set()
def walk(node,path):
    if isinstance(node,dict):
        for k,v in node.items():
            p=path+[k]; names.add(' > '.join(p)); walk(v,p)
    elif isinstance(node,list):
        for x in node:
            if isinstance(x,str): names.add(' > '.join(path+[x]))
            else: walk(x,path)
walk(cat['트리']['고유키워드'],[])
# 시대값: `시대`, `시대 > 국가·왕·정권`, `선사시대`
for k,v in cat['시대값'].items():
    if k=='안내': continue
    names.add(k)
    for x in v: names.add(f'{k} > {x}')
names|={'수집 제외','고유키워드'}
E=[]
def err(qid,f,msg): E.append((qid,f,msg))
TAIL=re.compile(r'[:@]([^:@\]>,]+)')
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=os.path.basename(f)[:-5]
    qs=json.load(open(f,encoding='utf-8'))
    nums=[q.get('number') for q in qs]
    if len(set(nums))!=len(nums): err(rd,'number','중복')
    if sum(q.get('score',0) for q in qs)!=100: err(rd,'score',f'합계 {sum(q.get("score",0) for q in qs)}')
    qs=[q for q in qs if q.get('type')]  # type 없는 문항 = 분석 전 골조 — 번호·배점 합만 보고 나머지는 건너뜀 (K 11-20)
    for q in qs:
        qid=f"{rd}-{q.get('number')}"
        if not isinstance(q.get('number'),int) or not 1<=q['number']<=50: err(qid,'number','범위')
        if q.get('score') not in (1,2,3): err(qid,'score',repr(q.get('score')))
        if not q.get('question'): err(qid,'question','빈 값')
        if q.get('form') not in FORMS: err(qid,'form',repr(q.get('form')))
        t=q.get('type')
        if t not in names: err(qid,'type',f'목록 밖: {t}')
        if t!='수집 제외':
            if 'req' not in q: err(qid,'req','없음')
            elif q['req'] not in COND: err(qid,'req',f'목록 밖: {q["req"]}')
        opts=q.get('options')
        if not isinstance(opts,list) or len(opts)!=5: err(qid,'options',f'{len(opts) if isinstance(opts,list) else type(opts).__name__}개')
        az=q.get('analyze')
        if not isinstance(az,list): err(qid,'analyze','없음')
        elif q.get('form')=='연표형식':
            if len(az)!=11 and t!='수집 제외': err(qid,'analyze',f'연표 {len(az)}줄')
        elif q.get('form')=='순서형식' and az==['-']: pass   # 순서형식: 선택지는 순서 조합이라 analyze 는 `["-"]`, 분석은 passage-analyze 에 (6.1)
        elif q.get('form')!='보기형식' and isinstance(opts,list) and len(az)!=len(opts) and t!='수집 제외': err(qid,'analyze',f'{len(az)}줄 ≠ options {len(opts)}')
        elif q.get('form')=='보기형식' and isinstance(q.get('statements'),list) and len(az)!=len(q['statements']) and t!='수집 제외': err(qid,'analyze',f'{len(az)}줄 ≠ statements {len(q["statements"])}')
        a=q.get('answer')
        if not isinstance(a,int) or not 0<=a<=5: err(qid,'answer',repr(a))
        if q.get('form')=='연표형식':
            tl=q.get('timeline')
            if not isinstance(tl,list) or len(tl)!=11: err(qid,'timeline',f'{len(tl) if isinstance(tl,list) else "없음"}개')
        if q.get('form')=='보기형식':
            st=q.get('statements')
            if not isinstance(st,list) or len(st)!=4: err(qid,'statements',f'{len(st) if isinstance(st,list) else "없음"}개')
            aa=q.get('actual-answer')
            if not isinstance(aa,list) or not aa or any(not isinstance(x,int) or not 1<=x<=4 for x in aa): err(qid,'actual-answer',repr(aa))
        if 'years' in q: err(qid,'years','필드 없앰 (11-05) — 날짜는 분석 줄 끝에만')
        ck=q.get('check')
        if not isinstance(ck,dict) or not {'at','scope','result','issues'}<=set(ck) or set(ck)-{'at','scope','result','issues','note'}: err(qid,'check','필드')
        elif ck['result'] not in ('ok','의심','수정 필요','나중'): err(qid,'check',f'result {ck["result"]}')
        elif 'note' in ck and (not isinstance(ck['note'],list) or len(ck['note'])!=len(ck['issues'])): err(qid,'check','note 길이 ≠ issues')
        # 분석 줄 문법: 꼬리는 조건 6종 또는 @분류, 대괄호 짝, ' - ' 구분
        for k in ('passage-analyze','analyze'):
            for i,s in enumerate(q.get(k) or []):
                s=str(s)
                if s in ('','-'): continue
                if ' - ' not in s: err(qid,f'{k[:2].upper()}{i+1}',f"' - ' 없음: {s[:40]}"); continue
                if s.count('[')!=s.count(']'): err(qid,f'{k[:2].upper()}{i+1}',f'대괄호 짝: {s[:40]}')
                head=s.rsplit(' - ',1)[0]
                mb=re.search(r'\[([^\]]*)\]\s*$',head); body=mb.group(1) if mb else head   # 꼬리는 대괄호 안(또는 대괄호 없는 제시)에서만 본다
                for m in re.finditer(r'([:@])([^:@\]>,]+)',body):
                    v=m.group(2).strip()
                    if m.group(1)==':' and v not in COND: err(qid,f'{k[:2].upper()}{i+1}',f'꼬리 조건 목록 밖: :{v}')
                    if m.group(1)=='@' and v not in names and not any(n.endswith(' > '+v) or n==v for n in names): err(qid,f'{k[:2].upper()}{i+1}',f'꼬리 분류 목록 밖: @{v}')
print('값 제약 오류',len(E))
with open('analysis/_scratch/field-errors.tsv','w',encoding='utf-8') as w:
    w.write('문항\t필드\t내용\n')
    for e in E: w.write('\t'.join(map(str,e))+'\n')
if '-v' in sys.argv or len(E)<=60:
    for e in E: print(' ',*e)
