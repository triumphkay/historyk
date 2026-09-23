# -*- coding: utf-8 -*-
import json, os
H = os.path.expanduser
def load(s): return json.load(open(H(f"~/hk/conv_{s}.json"), encoding="utf-8"))
def save(s, d): json.dump(d, open(H(f"~/hk/conv_{s}.json"), "w"), ensure_ascii=False, indent=1)
def q(d, n): return next(x for x in d if x['number'] == n)
def seth(x, hint=None, ans=None):
    if hint is not None: x['hint'] = hint
    if ans is not None: x['answer'] = ans

# (가) 답이 틀린 것
d = load(66); Q = q(d, 36)                      # 한국대독립당·지청천·딩차오 → 한국 독립군
seth(Q['passage'][0], ans='한국 독립군')
for o in Q['options']:
    if o.get('hint') == '대전자령 전투': seth(o, ans='한국 독립군')
save(66, d)

d = load(76); Q = q(d, 28)                      # 러일 전쟁 1904 → 대한제국
for t in Q['passage']:
    if t.get('hint') == '러일 전쟁': seth(t, ans='대한제국 고종')
save(76, d)

for s, n in [(71, 39), (77, 39)]:               # 농촌 진흥 운동 시대 표기 통일
    d = load(s); Q = q(d, n)
    for x in Q.get('passage', []) + Q['options']:
        if x.get('answer') in ('일제강점기 1930년대', '일제강점기 문화통치기') and \
           (x.get('hint') in ('농촌 진흥 운동', '대공황 이후 남면북양 정책')):
            seth(x, ans='일제강점기 민족말살기')
    save(s, d)

# (나) 키워드를 원문대로 좁혀 분리
d = load(57); seth(q(d, 17)['passage'][0], hint='제2차 왕자의 난'); save(57, d)
for s, n in [(62, 19), (70, 17)]:
    d = load(s)
    for x in q(d, n)['passage']:
        if x.get('hint') == '왕자의 난': seth(x, hint='두 차례 왕자의 난')
    save(s, d)

d = load(71); Q = q(d, 35)                      # 원문: "재정 고문으로 임명된 메가타 다네타로"
seth(Q['passage'][0], hint='메가타 재정 고문'); Q['asks'] = '배경'; save(71, d)

d = load(58); Q = q(d, 46)                      # 원문: "중종반정으로 폐위되었어요"
for o in Q['options']:
    if o.get('hint') == '중종반정': seth(o, hint='중종반정으로 폐위')
save(58, d)

d = load(64); q(d, 21)['asks'] = '배경'; save(64, d)   # 삼정이정청 설치의 '배경'을 묻는 문항
print("수정 완료")
