"""Explicit user-approved notes, kept separate from historical fact approval."""
KEEP_NAMES={
 '경성·경원 무역소 설치','유엔 한국 임시 위원단','아관파천','기기창 설치','양길 격파',
 '사병 혁파','삼포 개항','만상','계해약조','회답 겸 쇄환사','중앙정보부',
 '대보단','동평관','결혼도감',
}
SEQUENCE_ERA={
 '고부 민란','황토현 전투','연개소문 정변','안승 추대','안동도호부','정방',
 '흑치상지 봉기','김흠돌의 난','견훤 경주 침입','전주 화약','보은 집회','인현황후 복위','최의 살해',
}
ERA_QUESTIONS={
 '박연':'박연이 활동한 것은 어느 왕 때인가?',
 '가례집람':'가례집람이 집필된 것은 어느 왕 때인가?',
 '동몽선습':'동몽선습이 간행된 것은 어느 왕 때인가?',
 '9재 학당':'9재 학당이 설립된 것은 어느 왕 때인가?',
}

def overlay(records,current):
    for r in records:
        if r.get('held'):continue
        name=r['before']['keyword'];c=current[r['card_id']]
        if name in KEEP_NAMES or r['category']=='사용자 현행 유지':
            candidate={k:v for k,v in r['before'].items() if k!='card_id'}
            candidate.update(question=c['question'],question_image=c['question_image'])
            r.update(after=[candidate],action='keep',ready=True,category='의견 승인 · 현행 유지',scope='사용자 승인',
                     reason='맞는 것 같다는 의견을 현행 유지 승인으로 반영합니다. 역사 사실 재검증 완료 표시는 아닙니다.',
                     decision='기존 카드 내용은 그대로 두고 승인 이력을 남깁니다.',blocked_reason='')
        elif name in SEQUENCE_ERA or name in ERA_QUESTIONS:
            candidate={k:v for k,v in r['before'].items() if k!='card_id'}
            candidate.update(req='해당 시대',sub='왕')
            question=ERA_QUESTIONS.get(name,'어느 왕 때의 일인가?')
            candidate.update(question=question,question_image=question)
            r.update(after=[candidate],action='update',ready=True,category='의견 반영 · 시대 요구조건',scope='사용자 공통 기준',
                     reason='일반 카드의 시대 요구조건을 수정합니다. 사건의 순서 구성은 별도 작업으로 이월합니다.' if name in SEQUENCE_ERA else '시행 주체가 아니라 활동·집필·간행·설립 당시 시대를 묻도록 수정합니다.',
                     decision='기존 정답을 유지하고 시대 요구조건 및 질문만 변경합니다.',blocked_reason='')
        elif name in ('금산사 유폐','고구려의 신라 구원','공산 전투'):
            candidate={k:v for k,v in r['before'].items() if k!='card_id'}
            if name=='금산사 유폐':
                candidate.update(keyword='금산사 유폐 고려 귀부',req='주도/관련 인물',sub='인물')
                question='금산사에 유폐되었다가 고려에 귀부한 인물은?'
            elif name=='고구려의 신라 구원':
                candidate.update(req='해당 시대',sub='관련 국가별 왕')
                question='고구려의 신라 구원 당시 두 나라의 왕을 모두 고르시오.'
            else:
                candidate.update(req='해당 시대',sub='고려 국왕',answer='고려 태조')
                question='공산 전투 당시 고려의 국왕은?'
            candidate.update(question=question,question_image=question)
            r.update(after=[candidate],action='update',ready=True,category='의견 반영 · 명시적 수정',scope='사용자 승인',
                     reason='최신 메모의 축약·복수 정답 또는 기존 단일 정답 지시를 반영합니다. 순서 구성은 별도입니다.',
                     decision='사용자가 지정한 카드 표현과 정답 범위를 반영합니다.',blocked_reason='')
        elif name in ('정도전 숙청','신문지법','단연보국채'):
            r.update(ready=False,blocked_reason='승인 의도는 확인했습니다. 사건 시점·정답의 사실 충돌 가능성을 먼저 확인해야 합니다.')
        if name in ('해동삼국','유교 3대문제'):
            r['decision']='분리 방향은 사용자 승인으로 확정되었습니다. 기존 카드 재사용·출처 배분 작업이 남아 있습니다. 재승인 요청이 아닙니다.'
        if name=='부여풍 추대':
            r.update(ready=False,blocked_reason='이 카드에 기이편·삼국유사 메모가 붙어 있습니다. 메모 대상 확인이 필요합니다.')
        if r['before']['req']=='대립 상대':
            r['reason']='대립 상대는 적국이 아니라 상대 국가·세력을 뜻합니다. 적대 관계가 아니라는 기존 지적은 철회합니다.'
            if name in KEEP_NAMES:
                r['decision']='상대 국가 연결을 현행 유지합니다. 시대 정보의 추가는 별도이며 현재 국가 답의 오류로 취급하지 않습니다.'
            if name=='하정사':
                r.update(ready=False,blocked_reason='상대 국가 관계의 오류 지적은 철회했습니다. 사용자 메모의 58회 18번 출처 연결 문제만 확인이 필요합니다.',
                         decision='명나라라는 상대 국가 답의 유지와 별개로, 58회 18번이 이 카드의 출처인지 확인합니다.')
        # User approval does not authorize automatic identity merging.
        if r.get('ready') and r.get('action')=='update':
            v=r['after'][0]
            if any(cid!=r['card_id'] and (x['keyword'],x['act'] or '',x['req'],x['answer'])==
                   (v['keyword'],v['act'] or '',v['req'],v['answer']) for cid,x in current.items()):
                r.update(ready=False,blocked_reason='동일 카드가 이미 있어 출처를 보존하는 병합 확인이 필요합니다.')
