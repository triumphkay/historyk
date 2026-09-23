# -*- coding: utf-8 -*-
"""연월일이 아무 일도 안 하는 카드에서 날짜를 뺀다.
   남기는 경우: ① 답이 국가·시대까지만이라 날짜가 시기를 좁혀 줄 때
               ② 같은 답을 쓰는 날짜 붙은 키워드가 여럿이라 선후를 가려야 할 때"""
import csv, os, sys, collections
sys.path.insert(0, os.path.expanduser("~/hk"))
from norm import AGE, STATES
B=os.path.expanduser("~/hk")
S=list(range(57,78))
def ruler(a):
    """답이 왕·집정자까지 짚었는가"""
    t=a.split()
    if not t or t[0] not in STATES: return False
    return any((t[0], " ".join(t[i:])) in AGE for i in range(1, len(t)))
for suf,name in (('','정답'),('_오답','오답')):
    files={s:list(csv.DictReader(open(f"{B}/{s}{suf}.csv",encoding="utf-8-sig"))) for s in S}
    allr=[r for s in S for r in files[s]]
    share=collections.defaultdict(set)
    for r in allr:
        if r['연월일'].strip(): share[r['정답']].add(r['고유 키워드'])
    n=0
    for r in allr:
        if not r['연월일'].strip(): continue
        if ruler(r['정답']) and len(share[r['정답']])==1:
            r['연월일']=''; n+=1
    for s in S:
        p=f"{B}/{s}{suf}.csv"
        with open(p,"w",encoding="utf-8-sig",newline="") as fp:
            w=csv.DictWriter(fp,fieldnames=list(files[s][0].keys())); w.writeheader()
            [w.writerow(r) for r in files[s]]
    print(f"{name}: 날짜를 뺀 행 {n}개")
