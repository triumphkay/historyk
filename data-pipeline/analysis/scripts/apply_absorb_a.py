# -*- coding: utf-8 -*-
"""A 묶음(요구조건·정답 모두 같음) 중 78·79 초안 CSV 와 handchecked json 을 고친다.
   77회 카드는 canonical 쪽에서 합쳤다 (merge_cards). 2026-10-22."""
import csv, json, re
from pathlib import Path
R = Path(__file__).resolve().parents[2]

MAP = {  # 신규 키워드 → 기존 키워드
 '78': {'화통도감 설치 건의':'화통도감','김종서 6진 개척':'김종서','추사체 창안':'추사',
        '외국 상인의 내지 통상권 최초 규정':'내지 통상권','데라우치 초대 총독 부임':'초대 총독 부임',
        '최초 순한글 신문':'순한글','신한 민주당 제1야당':'신한 민주당',
        '야당 총재 국회의원직 제명 반대':'야당 총재 국회의원직 제명','신립 배수진':'신립'},
 '79': {'영고·흰옷·형사취수':'영고','낙랑·왜에 철 수출':'낙랑에 철 수출',
        '김지정의 난·혜공왕 피살':'혜공왕 피살','보현원 무신정변':'무신정변','최우 정방':'정방',
        '일연·왕력편·기이편·흥법편':'일연','남북국 용어 사용':'남북국','주자소·계미자':'계미자',
        '서북민 차별·정주성 진압':'정주성','허정 과도 정부':'허정 과도 정부 출범 원인'},
}

def main():
    for S, m in MAP.items():
        for f in (f'{S}.csv', f'{S}_오답.csv', f'{S}_제외.csv'):
            p = R/'sources/original'/f
            if not p.exists(): continue
            rows = list(csv.DictReader(p.open(encoding='utf-8-sig'))); hit = 0
            for r in rows:
                if r['고유 키워드'] in m:
                    r['비고'] = (r['비고'] + '; ' if r['비고'] else '') + \
                        f"키워드 흡수 2026-10-22: {r['고유 키워드']} → {m[r['고유 키워드']]}"
                    r['고유 키워드'] = m[r['고유 키워드']]; hit += 1
            if hit:
                with p.open('w', encoding='utf-8-sig', newline='') as fh:
                    w = csv.DictWriter(fh, list(rows[0])); w.writeheader(); w.writerows(rows)
                print(f'  {f}  {hit}줄')
        # json 은 대괄호 안 키워드만 바꾼다. 본문 인용은 시험 원문이라 건드리지 않는다.
        p = R/'sources/handchecked'/f'{S}.json'
        d = json.loads(p.read_text(encoding='utf-8')); hit = 0
        for q in d:
            for key in ('passage-analyze', 'analyze'):
                if key not in q: continue
                out = []
                for l in q[key]:
                    def sub(mo):
                        nonlocal hit
                        parts = [x.strip() for x in mo.group(1).split('>')]
                        new = []
                        for x in parts:
                            base, _, typ = x.partition(':')
                            if base.strip() in m:
                                hit += 1; base = m[base.strip()]
                                print(f"  {S}회 {q['number']}번  [{x}] → [{base}{':'+typ if typ else ''}]")
                            new.append(base + (':' + typ if typ else ''))
                        return '[' + ' > '.join(new) + ']'
                    out.append(re.sub(r'\[([^\[\]]*)\]', sub, l))
                q[key] = out
        if hit:
            p.write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
            print(f'  handchecked/{S}.json  {hit}곳')

main()
