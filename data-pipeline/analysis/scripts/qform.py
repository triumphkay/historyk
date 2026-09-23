# -*- coding: utf-8 -*-
"""'(가) 왕의 재위 시기에 있었던 사실은?' 형태를 가려낸다.
   이런 문항은 지문과 선택지가 서로 다른 것을 묻는다.
     지문   — 이 힌트가 가리키는 왕은 누구인가   -> 실시한 국왕
     선택지 — 이 사건은 언제 일어났는가         -> 해당 시대/국가
   문항 하나에 요구조건을 하나만 붙이면 둘이 뒤섞인다."""
import json, os, re
PAT = re.compile(r'재위\s*(시기|기간)')
def reign_time(S):
    """{(회차, 문항)} — 선택지 쪽을 '시기' 로 봐야 하는 문항"""
    out = set()
    for s in S:
        V = {q['number']: q for q in json.load(open(os.path.expanduser(
            f"~/mnt/historyk/data-pipeline/analysis/verified/{s}.json"), encoding="utf-8"))}
        for q in json.load(open(os.path.expanduser(
            f"~/mnt/historyk/data-pipeline/sources/original/{s}.json"), encoding="utf-8")):
            v = V.get(q['number'])
            if not v or v.get('asks') != '왕': continue
            if PAT.search(q.get('question', '')): out.add((s, q['number']))
    return out
