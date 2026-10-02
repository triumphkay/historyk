# -*- coding: utf-8 -*-
"""회차별 CSV 를 하나로 합쳐 카드 단위로 정리한다.
   같은 (키워드, 요구조건, 정답) 은 한 줄로 모으고 출처 매핑 ID 를 모두 적는다."""
import csv, os, collections
H=os.path.expanduser
B=H("~/mnt/historyk/data-pipeline/sources/original")
OUT=B   # sources/original 에 함께 둔다
FN=['고유넘버','키워드','행위','타입','요구조건','세부','정답','연월일','매핑 ID']

def build(suf, name, prefix):
    g=collections.OrderedDict()
    for s in range(57,78):
        for r in csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding="utf-8-sig")):
            k=(r['고유 키워드'], r.get('행위') or '', r['표준 요구조건'], r['정답'])
            e=g.setdefault(k, {'타입':collections.Counter(),'세부':collections.Counter(),'연월일':collections.Counter(),'ids':[]})
            e['타입'][r['키워드 타입']]+=1
            e['세부'][r.get('세부','')]+=1
            if r['연월일'].strip(): e['연월일'][r['연월일'].strip()]+=1
            e['ids'].append(r['매핑 ID'])
    rows=[]
    for i,((kw,act,req,ans),e) in enumerate(sorted(g.items(), key=lambda x:(x[0][0], x[0][2], x[0][3], x[0][1])), 1):
        rows.append({'고유넘버':f"{prefix}{i:04d}", '키워드':kw, '행위':act,
                     '타입':e['타입'].most_common(1)[0][0], '요구조건':req, '세부':e['세부'].most_common(1)[0][0], '정답':ans,
                     '연월일':'/'.join(d for d,_ in e['연월일'].most_common()),
                     '매핑 ID':' '.join(e['ids'])})
    p=f"{OUT}/{name}"
    with open(p,"w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=FN); w.writeheader(); [w.writerow(r) for r in rows]
    src=sum(len(e['ids']) for e in g.values())
    print(f"{name}: 원본 {src}행 → 카드 {len(rows)}장 (키워드 {len({k[0] for k in g})}개)")
    return rows
build('', 'all.csv', 'K')
build('_오답', 'all_wrong.csv', 'W')
