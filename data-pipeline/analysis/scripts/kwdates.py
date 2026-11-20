"""제시 키워드별 나온 문항과 줄 끝 날짜 → analysis/_scratch/kwdates.json (흐름 묶음용 참조, 11-09)
where: 키워드 → 그 키워드가 제시나 정답으로 나온 문항 / dates: 줄 끝의 날짜(2단 A 자리 제외)(YYYY[-MM[-DD]])"""
import json,glob,re,os,sys,collections
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))
sys.path.insert(0,'analysis/scripts'); import assign_cond as AC
W=collections.defaultdict(list); D=collections.defaultdict(set)
DRE=re.compile(r'(-?\d{1,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=re.search(r'(\d+)\.json$',f).group(1)
    for q in [q for q in json.load(open(f,encoding='utf-8')) if q.get('type')]:
        if q.get('type')=='수집 제외': continue
        qid=f"{rd}-{q['number']}"
        for k in ('passage-analyze','analyze'):          # `…[] - X` 줄(이름만 확인하는 줄)의 X 도 그 문항에 나온 것
            for t in q.get(k) or []:
                m=re.search(r'^(.*)\[\]\s*-\s*(.+)$',str(t))
                if not m: continue
                nm=m.group(1).strip() if (q.get('form')=='연표형식' and k=='analyze') else m.group(2).strip()   # 연표 칸 줄은 `사건[] - 시대`
                if qid not in W[nm]: W[nm].append(qid)
        for c,rel,how,cat in AC.assign(q):
            k,i,pi,j,kw,a,tail,isA=c
            for x in [kw]+([a] if isinstance(a,str) else list(a or [])):
                if qid not in W[x]: W[x].append(qid)
            if not isA:
                m=DRE.search(str(q[k][i]).rpartition(' - ')[2])
                if m: D[kw].add('-'.join([m.group(1)]+[x.zfill(2) for x in m.groups()[1:] if x]))
json.dump({"dates":{k:sorted(v) for k,v in D.items()},"where":W,"split":{k:list(AC.split.get(k,(k,"")))+([""] if len(AC.split.get(k,(k,"")))<2 else []) for k in W}},open('analysis/_scratch/kwdates.json','w',encoding='utf-8'),ensure_ascii=False,indent=0)
print(len(W),len(D))
