import json, os
H = os.path.expanduser
def load(s): return {q['number']: q for q in json.load(open(H(f"~/hk/conv_{s}.json"), encoding="utf-8"))}
def save(s, d): json.dump([d[n] for n in sorted(d)], open(H(f"~/hk/conv_{s}.json"), "w"), ensure_ascii=False, indent=1)
def period(q, a, ad, b, bd, ah, bh):
    q['form'] = '기간형'
    q['passage'] = [{'label': '앞', 'hint': ah, 'answer': a, 'date': ad},
                    {'label': '뒤', 'hint': bh, 'answer': b, 'date': bd}]
def dates(q, ds):
    for o, dt in zip(q['options'], ds): o['date'] = dt

# 62회
d = load(62)
d[5]['options'] = [{'n': i, 'hint': h, 'answer': h} for i, h in enumerate(
    ["분황사 모전석탑", "정혜사지 십삼층석탑", "미륵사지 석탑", "발해 영광탑", "감은사지 동 삼층 석탑"], 1)]
period(d[14], '고려 성종', '0993', '고려 현종', '1010', '서희 외교 담판', '양규 무로대 전투')
d[23]['form'] = '지목형'
d[30]['form'] = '연표형'
d[30]['passage'] = [{'hint': '광성보 어재연 항전', 'answer': '조선 흥선대원군 섭정기', 'date': '1871-06-10'}]
d[30]['timeline'] = [{'date': '1811-12', 'hint': '홍경래의 난', 'answer': '조선 순조'}, {'label': '(가)'},
    {'date': '1863-12', 'hint': '고종 즉위', 'answer': '조선 흥선대원군 섭정기'}, {'label': '(나)'},
    {'date': '1866-08', 'hint': '제너럴 셔먼호 사건', 'answer': '조선 흥선대원군 섭정기'}, {'label': '(다)'},
    {'date': '1868-04', 'hint': '오페르트 도굴 사건', 'answer': '조선 흥선대원군 섭정기'}, {'label': '(라)'},
    {'date': '1871-06-20', 'hint': '척화비 건립', 'answer': '조선 흥선대원군 섭정기'}, {'label': '(마)'},
    {'date': '1876-02', 'hint': '강화도 조약', 'answer': '조선 고종'}]
d[30]['options'] = [{'n': i, 'label': l} for i, l in enumerate(['(가)', '(나)', '(다)', '(라)', '(마)'], 1)]
period(d[32], '조선 고종', '1894-06-21', '조선 고종', '1894-11', '일본군 경복궁 점령', '우금치 전투')
dates(d[32], ['1894-06-11', '1894-12', '1907-12', '1894-01', '1894-09'])
d[38]['options'] = [{'n': i, 'hint': h, 'answer': h} for i, h in enumerate(["서간도", "연해주", "상하이", "하와이", "멕시코"], 1)]
period(d[43], '대한민국 이승만 정부', '1950-06-25', '대한민국 이승만 정부', '1953-07-27', '6.25 전쟁 발발', '정전 협정')
dates(d[43], ['1964-06', '1950-01', '1966-03', '1979-10', '1950-09'])
for o in d[44]['options']:
    if '양원제' in o.get('hint', ''): o['date'] = '1960-08'
d[50]['form'] = '복수대상형'; d[50].pop('passage', None)
d[50]['targets'] = [{'label': '㉠', 'hint': '쌍기의 건의로 시행', 'answer': '과거제'},
                    {'label': '㉡', 'hint': '조광조가 현량방정과를 본떠 건의', 'answer': '현량과'}]
d[50]['options'] = [{'n': 1, 'label': '㉠', 'hint': '역분전 제정', 'answer': '고려 건국'},
    {'n': 2, 'label': '㉠', 'hint': '좌주와 문생 관계', 'answer': '과거제'},
    {'n': 3, 'label': '㉡', 'hint': '제술과·명경과·잡과·승과', 'answer': '과거제'},
    {'n': 4, 'label': '㉡', 'hint': '관시·한성시·향시', 'answer': '조선 과거제'},
    {'n': 5, 'label': '㉠', 'hint': '홍범 14조 반포 계기', 'answer': '2차 갑오개혁'}]
save(62, d)

# 63회
d = load(63)
d[3]['form'] = '복수대상형'; d[3].pop('passage', None)
d[3]['targets'] = [{'label': '(가)', 'hint': '부여씨 왕·5부 5방', 'answer': '백제'},
                   {'label': '(나)', 'hint': '욕살·처려근지', 'answer': '고구려'}]
for o, (lab, ans) in zip(d[3]['options'], [('(가)', '고조선'), ('(가)', '발해'), ('(나)', '고구려'), ('(나)', '백제'), ('(가)', '신라')]):
    o['label'] = lab; o['answer'] = ans
d[4]['passage'][0]['date'] = '0660-07-09'
for t in d[4]['timeline']:
    if t.get('hint') == '사비성 함락': t['date'] = '0660-07-18'
d[18]['passage'][0]['answer'] = '고려'; d[18]['options'][0]['answer'] = '고려'
d[34]['passage'][0]['answer'] = '스티븐스'; d[34]['options'][0]['answer'] = '스티븐스'
period(d[44], '대한민국 박정희 정부', '1969-10', '대한민국 박정희 정부', '1972-12', '3선 개헌', '유신 헌법')
dates(d[44], ['1995-06', '1948-10', '1961-05', '1972-07', '1964-06'])
save(63, d)

# 64회
d = load(64)
period(d[7], '고구려 보장왕', '0645', '고구려 보장왕', '0666', '안시성 전투', '고구려 분열')
dates(d[7], ['0373', '0562', '0612', '0648', '0371'])
d[15]['passage'][0]['date'] = '1274'
dates(d[15], ['0918', '1176', '1145', '1173', '1356'])
d[21]['passage'][0]['date'] = '1862-05'
dates(d[21], ['1881-02', '1875-09', '1892-11', '1801-09', '1862-02'])
for o, ans in zip(d[24]['options'], ['조선 세종', '임진왜란', '병자호란', '고려 우왕', '조선 광해군']): o['answer'] = ans
d[24]['passage'][0]['answer'] = '임진왜란'
period(d[42], '미군정기', '1946-06', '미군정기', '1947-05', '정읍 발언', '2차 미소 공동 위원회')
dates(d[42], ['1948-10', '1948-01', '1945-09', '1946-07', '1945-09'])
d[46]['form'] = '복수대상형'; d[46].pop('passage', None)
d[46]['targets'] = [{'label': '(가)', 'hint': '3.15 부정선거 규탄', 'answer': '4.19 혁명'},
                    {'label': '(나)', 'hint': '호헌 철폐·독재 타도', 'answer': '6월 민주 항쟁'}]
for o, (lab, ans) in zip(d[46]['options'], [('(가)', '6.3 시위'), ('(가)', '6월 민주 항쟁'), ('(나)', '6월 민주 항쟁'), ('(나)', '5.18 민주화 운동'), ('(가)', '4.19 혁명')]):
    o['label'] = lab; o['answer'] = ans
save(64, d)

# 65회
d = load(65)
d[15]['passage'][0]['answer'] = '고려 후기'; d[15]['options'][2]['answer'] = '고려 후기'
d[18]['passage'][0]['date'] = '1388-04'
dates(d[18], ['1107', '0993', '1388-05', '1270', '1232'])
for o, ans in zip(d[23]['options'], ['임진왜란', '조선 광해군', '병자호란', '조선 세종', '임진왜란']): o['answer'] = ans
d[33]['options'][4]['answer'] = '13도 창의군'
d[37]['form'] = '복수대상형'; d[37].pop('passage', None)
d[37]['targets'] = [{'label': '(가)', 'hint': '기기창', 'answer': '기기창'}, {'label': '(나)', 'hint': '제중원', 'answer': '제중원'},
    {'label': '(다)', 'hint': '박문국', 'answer': '박문국'}, {'label': '(라)', 'hint': '중명전', 'answer': '중명전'},
    {'label': '(마)', 'hint': '원각사', 'answer': '원각사'}]
for o, (lab, ans) in zip(d[37]['options'], [('(가)', '박문국'), ('(나)', '환구단'), ('(다)', '전환국'), ('(라)', '중명전'), ('(마)', '단성사')]):
    o['label'] = lab; o['answer'] = ans
d[38]['options'][4]['answer'] = '대한제국'
period(d[46], '대한민국 이승만 정부', '1950-06-25', '대한민국 이승만 정부', '1953-07-27', '6.25 전쟁 발발', '정전 협정')
dates(d[46], ['1950-01', '1950-08', '1953-10', '1968-01', '1980-05'])
save(65, d)
print("수정 완료")
