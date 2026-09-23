# -*- coding: utf-8 -*-
"""지문에 있으나 힌트로 뽑히지 않았던 결정적 단서를 채운다."""
import json, os
H = os.path.expanduser
ADD = {                       # (회차, 문항): [(힌트, 답), ...]
 (58,38): [('충칭 창립','한국광복군')],
 (64,41): [('충칭 총사령부 창설','한국광복군'), ('대한민국 임시 정부 창설','한국광복군')],
 (69,41): [('조선 의용대 편입','한국광복군'), ('충칭 총사령부','한국광복군')],
 (71,43): [('충칭 총사령부 성립','한국광복군')],
 (75,43): [('충칭 창설','한국광복군')],
 (74,42): [('만주사변 이후 결성','한국 독립군')],
}
for (s,n),items in sorted(ADD.items()):
    p=H(f"~/hk/conv_{s}.json"); d=json.load(open(p,encoding="utf-8"))
    q=next(x for x in d if x['number']==n)
    have={x.get('hint') for x in q.get('passage',[])}
    for hint,ans in items:
        if hint not in have: q.setdefault('passage',[]).append({'hint':hint,'answer':ans})
    json.dump(d,open(p,"w"),ensure_ascii=False,indent=1)
    print(f"  {s}회 {n}번 +{[h for h,_ in items]}")
