# -*- coding: utf-8 -*-
"""행위 값 찾기 — act.py 와 검토 웹이 똑같은 규칙을 쓰도록 한 곳에 둔다.
   키 우선순위: 매핑 ID > 키워드|요구조건|정답 > 키워드"""
import json, os

def load(root=None):
    root = root or os.environ.get("HISTORYK_PIPELINE", os.path.expanduser("~/mnt/historyk/data-pipeline"))
    p = f"{root}/analysis/act_hand.json"
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else {}

def pick(hand, maps, kw, req, ans, default=""):
    """maps: 매핑 ID 하나 또는 여러 개(공백으로 이어진 글자 / 리스트)
       손수 적은 키가 하나도 안 맞으면 default 를 쓴다 (act_strip.json 으로 떼어낸 꼬리말)."""
    if isinstance(maps, str): maps = maps.split()
    for m in maps:
        if m in hand: return hand[m]          # 빈 글자도 뜻이 있다 — 아래 기본값을 덮는다
    k = f"{kw}|{req}|{ans}"
    if k in hand: return hand[k]
    if kw in hand: return hand[kw]
    return default
