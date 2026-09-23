# -*- coding: utf-8 -*-
"""꼬리를 떼도 되는지 판정한다.
   '청해진 설치'(828)와 '청해진 폐지'(851)는 서로 다른 사건이므로 '청해진'으로 합치면 안 된다.
   판정 기준 두 가지
     ① 같은 밑동에 서로 다른 꼬리가 둘 이상 붙어 있으면 합치지 않는다
     ② 합쳤을 때 연도가 둘 이상 섞이면 합치지 않는다"""
import re, collections
def build(rows, kwf='고유 키워드', df='연월일'):
    yr = collections.defaultdict(set)
    for r in rows:
        d = (r.get(df) or '').strip()
        if d: yr[r[kwf]].add(d.split('-')[0])
    return yr
def tails(kws):
    t = collections.defaultdict(set)
    for k in kws:
        p = k.split()
        for i in range(1, len(p)):
            t[" ".join(p[:i])].add(" ".join(p[i:]))
    return t
def blocker(rows, kwf='고유 키워드', df='연월일'):
    yr = build(rows, kwf, df)
    tl = tails({r[kwf] for r in rows})
    def blocked(hi, lo):
        """hi(긴 쪽)를 lo(밑동)로 합쳐도 되는가 — 안 되면 True"""
        if len(tl.get(lo, ())) > 1: return True          # ① 밑동에 꼬리가 여럿
        ys = yr.get(hi, set()) | yr.get(lo, set())
        return len(ys) > 1                                # ② 연도가 섞임
    return blocked
