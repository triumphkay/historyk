import json,os,re,collections,calendar,sys
H=os.path.expanduser
S=int(sys.argv[1])
raw={q['number']:q for q in json.load(open(H(f"~/mnt/historyk/data-pipeline/sources/original/{S}.json")))}
old={q['number']:q for q in json.load(open(H(f"~/mnt/historyk/data-pipeline/sources/{S}.json")))}
YEAR=re.compile(r'\s*(\d{1,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
def parse(e):
    e=(e or '').strip()
    if not e or e=='-': return None
    e=re.sub(r'\]\s*-\s*','] - ',e)
    if ' - ' not in e:
        e2=re.sub(r'(?<=[^\s-])\s*-\s+',' - ',e,count=1)
        if ' - ' not in e2: return None
        e=e2
    left,right=e.rsplit(' - ',1)
    m=re.search(r'^(.*?)\[(.*)\]$',left.strip())
    surface,inner=(m.group(1).strip(),m.group(2)) if m else (left.strip(),left.strip())
    kws=[re.split(r'[:@]',k)[0].strip() for k in (inner or surface).split(', ') if k.strip()]
    if not kws: kws=[surface] if surface else []
    tgt=right.split(', ')[0].strip()
    mm=YEAR.search(tgt); date=None
    if mm:
        y=int(mm.group(1)); date=f"{y:04d}"
        if mm.group(2): date+=f"-{int(mm.group(2)):02d}"
        if mm.group(3): date+=f"-{int(mm.group(3)):02d}"
        tgt=tgt[:mm.start()].strip()
    tgt=re.sub(r'\s*>.*$','',tgt).strip()
    return kws,tgt,date
def form_of(q):
    s=q['question']
    if re.search(r'옳지 않은|적절하지 않은|해당하지 않는|아닌 것',s): return '부정형'
    if re.search(r'순서대로|순서로 옳게',s): return '순서형'
    if q.get('timeline') or '연표에서' in s: return '연표형'
    if re.search(r'사이의? 시기|\(가\), ?\(나\) 사이',s): return '기간형'
    if re.search(r'이후에?\s*(있었던|전개된|일어난)|이후의 사실',s): return '이후형'
    if re.search(r'배경으로',s): return '이전형'
    return '지목형'
out=[]
for n in sorted(raw):
    r=raw[n]; o=old[n]; f=form_of(r)
    pa=[parse(x) for x in (o.get('passage-analyze') or [])]
    an=[parse(x) for x in (o.get('analyze') or [])]
    P=[]
    for p in pa:
        if not p: continue
        for k in p[0]: P.append({'hint':k,'answer':p[1],**({'date':p[2]} if p[2] else {})})
    LAB=['(가)','(나)','(다)','(라)','(마)']
    rec={'number':n,'score':r['score'],'form':f,'asks':o.get('type')}
    tl=r.get('timeline') or []
    if f=='연표형' and tl and len(an)==len(tl):
        # analyze 가 연표와 짝을 이룬다
        T=[];labs=0
        for i,t in enumerate(tl):
            if t.strip() in LAB:
                T.append({'label':t.strip()}); labs+=1
            else:
                a=an[i]
                T.append({'hint':(a[0][0] if a and a[0] else t.strip()),
                          'answer':(a[1] if a else ''),**({'date':a[2]} if a and a[2] else {})})
        rec['timeline']=T; rec['passage']=P
        rec['options']=[{'n':i+1,'label':l} for i,l in enumerate(LAB[:labs])]
        out.append(rec); continue
    if f=='순서형':
        for i,x in enumerate(P):
            if i<len(LAB): x['label']=LAB[i]
        rec['passage']=P; rec['options']=[{'n':i+1,'label':t.strip()} for i,t in enumerate(r['options'])]
        out.append(rec); continue
    O=[]
    pool=r.get('statements') or r['options']
    for i,a in enumerate(an,1):
        if not a or i>len(pool): continue
        h=a[0][0] if a[0] and a[0][0] else a[1]      # 이미지형: 빈 대괄호면 답을 힌트로
        O.append({'n':i,'hint':h,'answer':a[1],**({'date':a[2]} if a[2] else {})})
    rec['passage']=P; rec['options']=O
    out.append(rec)
json.dump(out,open(H(f"~/hk/conv_{S}.json"),"w"),ensure_ascii=False,indent=1)
print(f"{S}회 변환: {len(out)}문항 / 지문항목 {sum(len(q['passage']) for q in out)} / 선택지항목 {sum(len(q['options']) for q in out)}")
print("form:",dict(collections.Counter(q['form'] for q in out)))
