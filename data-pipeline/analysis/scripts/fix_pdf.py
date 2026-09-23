# -*- coding: utf-8 -*-
import json, os, re
H = os.path.expanduser
def load(s): return json.load(open(H(f"~/hk/conv_{s}.json"), encoding="utf-8"))
def save(s, d): json.dump(d, open(H(f"~/hk/conv_{s}.json"), "w"), ensure_ascii=False, indent=1)
def byn(d, n): return next(q for q in d if q['number'] == n)

# 74회 19번: '한구단' 오타 -> '환구단'
d = load(74); o = byn(d, 19)['options'][4]; o['hint'] = o['answer'] = '환구단'; save(74, d)
# 65회 22번: '옥순봉도로' 오타 -> '옥순봉도'
d = load(65); o = byn(d, 22)['options'][2]; o['hint'] = o['answer'] = '옥순봉도'; save(65, d)
# 69회 6번 ③: 이미지는 좌상 (K 확인) -> '구황동 금제여래좌상'
d = load(69); o = byn(d, 6)['options'][2]; o['hint'] = o['answer'] = '구황동 금제여래좌상'; save(69, d)
# 77회 18번: 연표 뒤쪽 3개 답 누락 보충
d = load(77); q = byn(d, 18)
for t in q['timeline']:
    if t.get('hint') == '삼별초 항쟁 진압': t['answer'] = '고려 원종'
    if t.get('hint') == '공민왕 즉위': t['answer'] = '고려 공민왕'
    if t.get('hint') == '고려 멸망': t['answer'] = '고려 공양왕'
save(77, d)
# 표기 통일: '금동 연가7년명' -> '금동 연가 7년명'
n = 0
for s in range(57, 78):
    d = load(s); t = json.dumps(d, ensure_ascii=False)
    t2 = t.replace('금동 연가7년명', '금동 연가 7년명')
    if t2 != t: n += 1; save(s, json.loads(t2))
print(f"수정 완료 (연가7년명 표기 통일 {n}개 회차)")

# 77회 13번 ④: 바닥 명문 사진 -> 별도 키워드 (K 지시)
d = load(77); o = byn(d, 13)['options'][3]; o['hint'] = '호우총 청동 그릇 바닥면'; save(77, d)
