"""Explicit review of 36 original source positions; no automatic confirmation."""
import review_batch02 as batch

batch.OUTPUT = batch.REPORTS / 'RISK_BATCH05_REVIEW_2026-10-08.json'
batch.LABEL = '5차 — 시행·사용 및 법전·기관 구분'
batch.URLS = [
    'https://theme.archives.go.kr/next/koreaOfRecord/realFinancial.do',
    'https://www.archives.go.kr/next/newsearch/listSubjectDescription.do?id=001484&pageFlag=&sitePage=1-2-3',
    'https://jsg.aks.ac.kr/ejsg/item?id=EB_202501_04_02_01',
    'https://encykorea.aks.ac.kr/Article/E0074112',
    'https://encykorea.aks.ac.kr/Article/E0045853',
]
batch.DECISIONS = {
    'cb3fec41c007': (
        None,
        '13개 연결 문항 전체를 대조했다. 긴급 명령과 금융 실명제 실시 시점은 김영삼 정부가 맞다. 그러나 6245201·7349301·7648401은 신분증을 요구하는 은행원의 모습이다. 이는 시행 이후에도 가능한 모습으로 김영삼 정부만을 유일한 답으로 한정할 수 없다. 기존 실시 카드와 이후 적용 사례의 출처 분리 및 후자의 시기 질문 설계를 남긴다. 오답 선택지라는 이유로 원문 지문의 박정희 정부를 금융 실명제의 답으로 옮기지 않는다.',
        {}, '재검토'),
    '76449fbbdf27': (
        '세조 때 편찬을 시작한 조선의 기본 법전 경국대전을 최종 완성·반포한 왕은?',
        '12개 연결 문항 전체를 대조했다. 모두 완성·반포 관계이며 6519001은 세조의 편찬 시작과 성종의 완성을 명시적으로 구분한다. 성종 답을 유지하고 질문에도 최종 완성을 명시한다. 경국대전은 기본 법전이므로 제도>법령으로 구체화했다. 7750501의 태조와 연결된 틀린 선택지를 사실로 인정하지 않는다.',
        {'타입': '제도>법령'}, '확인 완료'),
    '5e85b0cd0986': (
        '임술 농민 봉기 이후 삼정의 문란을 시정하기 위해 삼정이정청의 설치가 건의·추진된 당시 조선의 왕은?',
        '11개 연결 문항 전체를 대조했다. 6030401은 박규수의 설치 건의이고 나머지는 설치 또는 설치 과정이다. 따라서 왕에게 건의를 한 사실까지 포괄하되 왕을 건의자로 표현하지 않는다. 철종 답은 유지한다. 삼정이정청은 관청이므로 단체>기관으로 구체화했다. 설치 건의 출처를 왕의 직접 설치 행위로 바꾸지 않기 위해 행위 필드는 공란을 유지한다.',
        {'타입': '단체>기관'}, '확인 완료'),
}

if __name__ == '__main__':
    batch.main()
