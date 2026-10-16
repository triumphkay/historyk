# -*- coding: utf-8 -*-
"""정답을 복수 정답으로 쪼갤 때 쓰는 공통 규칙 (2026-10-16).

   '·' 를 복수 정답 구분자로도 쓰고 이름 안에서도 쓴다. 그래서 '조·미 수호 통상 조약' 이
   '조' 와 '미 수호 통상 조약' 으로 잘려 오답 보기에 없는 이름이 떴다 (18장).
   아래는 '·' 가 이름의 일부라 쪼개면 안 되는 값이다. 새 값이 생기면 여기에 더한다."""
import json, os
from pathlib import Path

ATOMIC_FILE = 'analysis/atomic_answers.json'

def atomic(root=None):
    """쪼개면 안 되는 정답 이름들."""
    if root is None:
        root = Path(__file__).resolve().parents[1]
    p = Path(root) / ATOMIC_FILE
    try:
        return set(json.loads(p.read_text(encoding='utf-8'))['names'])
    except (OSError, ValueError, KeyError):
        return set()

def parts(answer, root=None):
    """정답을 조각으로 나눈다. 이름 안의 '·' 는 건드리지 않는다."""
    a = (answer or '').strip()
    if not a or a in atomic(root):
        return [a] if a else []
    xs = [x.strip() for x in a.split('·') if x.strip()]
    # 한 글자 조각이 나오면 이름 안의 구분점이다 (6·10 만세 운동)
    if len(xs) < 2 or any(len(x) < 2 for x in xs):
        return [a]
    return xs
