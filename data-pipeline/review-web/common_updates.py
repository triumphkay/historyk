"""Explicit common corrections; no speculative splitting or source changes."""
import json

# Year, event qualifier, checked institutional source.
YEAR_FACTS = {
 '러일 전쟁': ('1904', '발발', 'https://encykorea.aks.ac.kr/Article/E0042956'),
 '기유각서': ('1909', '체결', 'https://contents.history.go.kr/mobile/hm/view.do?levelId=hm_121_0110'),
 '황국 중앙 총상회': ('1898', '조직', 'https://contents.history.go.kr/front/hm/print.do?levelId=hm_129_0030'),
 '대한매일신보': ('1904', '창간', 'https://memory.library.kr/files/original/7c7f634eac396f76a7e241536e140b70.pdf'),
 '대한제국 군대 해산': ('1907', '', 'https://encykorea.aks.ac.kr/Article/E0032974'),
 '고종 강제 퇴위': ('1907', '', 'https://encykorea.aks.ac.kr/Article/E0015187'),
 '오산 학교': ('1907', '설립', 'https://encykorea.aks.ac.kr/Article/E0044964'),
 '황사영 백서 사건': ('1801', '', 'https://contents.history.go.kr/mobile/kc/view.do?code=kc_age_30&levelId=kc_i306400'),
 '경인선 개통': ('1899', '', 'https://encykorea.aks.ac.kr/Article/E0056112'),
 '거문도 점령': ('1885', '시작', 'https://encykorea.aks.ac.kr/Article/E0001825'),
 '용암포 조차 요구': ('1903', '', 'https://encykorea.aks.ac.kr/Article/E0039596'),
 '국채 보상 운동': ('1907', '시작', 'https://encykorea.aks.ac.kr/Article/E0006527'),
 '중추원 개편': ('1898', '', 'https://encykorea.aks.ac.kr/Article/E0043447'),
 '보안회': ('1904', '조직', 'https://encykorea.aks.ac.kr/Article/E0023463'),
 '신유박해': ('1801', '', 'https://encykorea.aks.ac.kr/Article/E0033249'),
 '만국 평화 회의': ('1907', '', 'https://search.i815.or.kr/publication/yeoljeon/detail.do?id=9-SS0001-000'),
 '을사늑약': ('1905', '체결', 'https://encykorea.aks.ac.kr/Article/E0042958'),
 '국권 피탈': ('1910', '', 'https://sillok.history.go.kr/popup/haejae.do?id=kzb&sillokName=%EC%88%9C%EC%A2%85%EC%8B%A4%EB%A1%9D'),
}

def overlay(root, records, current):
    path=root.parent/'historyk-proposal-feedback-2026-10-13 (1).json'
    latest={r['card_id']:r for r in json.loads(path.read_text())['records']} if path.exists() else {}
    for r in records:
        card=current[r['card_id']];feedback=latest.get(r['card_id'],{})
        original=r['note'];note=feedback.get('note','').strip()
        r['latest_note']=note
        if card['tier']!='필수':
            r.update(held=True,ready=False,scope='학습 보류',blocked_reason='필수가 아닌 카드: 이번 수정·학습 대상에서 보류합니다.')
            continue
        # Keep the exact version of an already adopted proposal for safe undo.
        if feedback.get('adopted'):continue
        name=r['before']['keyword']
        if name=='경부선 철도 개통':
            r.update(ready=False,blocked_reason='메모는 1904년이나 공식 개통 기록은 1905년입니다. 확인 후 반영합니다.')
            continue
        if any(w in note for w in ['다시 논','재논의','다시 이야기','기이편','두개로','11번 항목','서울 진공']):continue
        era_only=name in ('임술농민봉기','홍경래의 난') and bool(note)
        if name in YEAR_FACTS and not era_only:
            year,qualifier,url=YEAR_FACTS[name]
            if year not in (card['date'] or ''):
                r.update(ready=False,blocked_reason='검증한 연도와 저장 연도가 달라 개별 대조가 필요합니다.');continue
            candidate={k:v for k,v in r['before'].items() if k!='card_id'}
            candidate.update(req='해당 시대',sub='왕·연도',answer=r['before']['answer']+' '+year+'년')
            label=' '.join(filter(None,[name,card['act'] or qualifier]))
            question=label+': 어느 왕 때이며 몇 년인가?'
            if name=='러일 전쟁':
                candidate.update(sub='발발 연도',answer=year+'년')
                question='러일 전쟁이 발발한 연도는?'
            candidate.update(question=question,question_image=question)
            r.update(after=[candidate],action='update',ready=True,category='연도 필수 · 확인된 연도',
                     scope='사용자 공통 기준',reason='연도를 질문과 정답에 반드시 포함합니다. '+url,
                     decision='왕대만 답하는 방식이 아닌 연도 필수 학습으로 반영합니다.',blocked_reason='')
            r['year_source']=url
        elif r['before']['req']=='실시한 국왕' and (
            (('실시한 국왕이 아니라 시대' in original or '실시한 국왕이 아니라 시대' in note)
             and '순서' not in original and '특히나 왕도' not in original)
            or era_only):
            candidate={k:v for k,v in r['before'].items() if k!='card_id'}
            candidate.update(req='해당 시대',sub='왕',question='어느 왕 때의 일인가?',question_image='어느 왕 때의 일인가?')
            r.update(after=[candidate],action='update',ready=True,category='요구조건 공통 수정',scope='사용자 공통 기준',
                     reason='시대를 묻는다는 사용자 메모에 따라 요구조건만 바로잡고 기존 정답은 유지합니다.',
                     decision='실시한 국왕 → 해당 시대 / 왕',blocked_reason='')
