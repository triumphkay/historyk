"""Read-only pilot proposals, not canonical card changes or factual approvals."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path

# keyword, category, candidate relations (keyword, act, req, sub, answer), rationale, decision
SPECS = [
('이자겸의 난','요구조건 수정', [('이자겸의 난',None,'해당 시대','왕','고려 인종')],
 '반란 실시 주체가 아니라 발생 당시 왕을 묻는다. 76회 14번은 사건 순서 문제이고 다른 출처는 연표 경계·오답 선택지로도 사용된다.',
 '왕대 카드 유지에 동의하는지. 순서용 연도 카드는 별도 검증 후 추가할지 결정.'),
('러일 전쟁','시기 세분화', [('러일 전쟁',None,'해당 시대','연도 범위','1904~1905년')],
 '75회 30번·64회 35번은 전쟁 기간, 여러 출처는 발발 시점의 연표 경계를 사용한다. 고종이라는 답만으로 기간을 가르기 어렵다.',
 '기간 카드와 발발 연도 카드를 구분할지. 현재 왕대 카드는 대체할지 보조로 남길지 결정.'),
('관산성 전투 전사','인물 식별', [('관산성 전투에서 전사',None,'주도/관련 인물','전사한 왕','백제 성왕')],
 '67회 3번·64회 6번·59회 5번 모두 설명에서 왕을 식별한 뒤 왕의 활동을 고른다. 시대가 아니라 인물 식별 단계이다.',
 '키워드와 행위를 나눈 표현에 동의하는지.'),
('나선 정벌','관계 구분', [('나선 정벌 파병 요청',None,'해당 국가','요청국','청나라')],
 '59회 23번은 파병을 요청한 국가를 특정한다. 청을 전투의 적으로 학습시키지 않도록 관계를 명시한다. 기존 해당 국가 분류와 요청국 세부를 사용한다.',
 '요청국 관계를 채택할지. 전투 상대 러시아 카드는 별도의 학습 필요성을 확인한 후 추가.'),
('중광단','관계 구체화', [('중광단을 중심으로 조직되어 항일 독립 전쟁 참여',None,'소속 단체/부대','부대 식별','북로군정서')],
 '72회 37번·68회 40번의 선택지는 소속이 아니라 조직의 기원을 설명한다. 원문의 설명을 힌트로 삼아 부대를 식별한다.',
 '중광단 한 단어보다 조직 기원을 포함한 힌트로 바꾸는 데 동의하는지.'),
('정우회 선언','관계 구체화', [('정우회 선언의 영향으로 결성',None,'소속 단체/부대','단체 식별','신간회')],
 '75회 37번·65회 36번·61회 36번에서 같은 선택지 설명이 반복된다. 선언 자체가 신간회 소속인 것처럼 표현하지 않는다.',
 '요구조건을 단체 식별로 유지하고 힌트를 구체화할지.'),
('조선 총독부 청사','장소 관계', [('조선 총독부 청사',None,'관련 지역/장소','궁궐','경복궁')],
 '68회 27번의 선택지는 경내 건립 장소를 말한다. 문화유산 양식 관계로 저장할 이유가 없다. 이 선택지는 해당 문항에서는 오답이지만 설명의 귀속을 학습하는 카드는 별개이다.',
 '장소 식별 관계로 변경하는 데 동의하는지.'),
('해동삼국','중간 연결 보강', [('해동 삼국의 역사를 왕명으로 편찬',None,'문화유산/양식','기록물 식별','삼국사기'),('삼국사기','편찬','주도/관련 인물','대표 편찬자','김부식')],
 '66회 30번의 (가)는 편찬 서술이며 질문은 작성 인물을 묻는다. 해동삼국만으로 직접 저자를 암기하기보다 기록물 식별을 연결한다. 제안 힌트는 원문 내용을 축약한 것이다.',
 '두 연결로 분리할지. 유사한 삼국사기 카드가 있으면 새로 중복 생성하지 않고 재사용.'),
('조병갑','키워드 구체화·중간 연결', [('조병갑의 탐학에 맞선 고부 농민 봉기',None,'촉발/관련 사건','사건 식별','고부 민란')],
 '73회 31번의 (가)는 조병갑 도주가 포함된 봉기 상황이고 (나)는 전주성 함락이다. 인물 이름에서 바로 고종을 답하는 것은 시간 구간 판단의 중간 단계를 생략한다.',
 '사건 식별 카드로 교체하고 고부 민란의 시기 카드를 재사용할지.'),
('함경도','키워드 구체화', [('함경도와 황해도의 방곡령 선포',None,'해당 시대','왕','조선 고종')],
 '75회 40번 선택지 2의 의미 단위는 지명만이 아니라 방곡령 선포이다. 요구조건도 시행 주체가 아닌 발생 시기로 명료화한다.',
 '지역별 선포 시점은 같다고 단정하지 않고 연도 세분화를 추가 확인. 왕대 답만 유지할지도 결정.'),
('금산사 유폐','인물 식별', [('금산사에 유폐되었다가 탈출하여 고려에 귀부',None,'주도/관련 인물','인물 식별','후백제 견훤')],
 '66회 9번·63회 11번 모두 이 설명을 통해 인물을 특정한다. 기존 정답 인물은 유지하고 관계를 바로잡는다.',
 '축약 힌트의 범위와 인물 식별 요구조건에 동의하는지.'),
('고부 민란','순서 학습 보강', [('고부 민란',None,'해당 시대','왕','조선 고종')],
 '73회 31번·68회 31번·67회 32번·65회 31번·58회 29번을 대조했다. 왕대 자체는 배경 정보지만 같은 왕대 사건의 순서를 풀기에는 불충분하다. 58회 29번은 1894년을 명시한다.',
 '기본 왕대 카드는 요구조건만 정리. 별도 순서 묶음에서 고부 봉기·황토현/황룡촌 전투·전주성 점령·재봉기를 구분하는 방식 승인 필요. 정확한 시점·전체 순서는 추가 검증.'),
('고구려의 신라 구원','복수 정답 역할 구분', [('고구려의 신라 구원',None,'해당 시대','관련 국가별 왕','고구려 광개토대왕·신라 내물 마립간')],
 '메모의 복수 정답 허용은 유지한다. 다만 66회 4번·61회 4번 등은 구원군 파견 왕을 특정하므로 두 답을 동등한 파병 주체로 취급하면 안 된다.',
 '관련 왕 복수답 카드는 유지하되, 파병 주체 질문에는 광개토대왕만 허용하는 역할별 카드로 분리할지 결정. 내물 마립간의 역할은 기존 근거와 추가 대조 후 확정.'),
('8.15 광복','학습 제외', [],
 '사용자가 명시적으로 이 카드의 제외를 요청했다. 73회 46번·70회 42번에서는 연표 경계이다. 이 카드 제외와 광복 사건 전체를 불필요하다고 판정하는 것은 다르다.',
 '현재 카드만 학습 제외. 원문·출처·다른 광복 카드와 사건 정보는 보존.'),
('공산 전투','정답 범위 축소', [('공산 전투',None,'해당 시대','고려 국왕','고려 태조')],
 '사용자의 고려 태조 단일답 의견을 따른 초안이다. 75회 10번·70회 10번 등은 후삼국 사건 순서를 묻는다. 신라 왕을 답에서 제외하는 것은 해당 역할을 묻지 않겠다는 뜻이다.',
 '세부를 고려 국왕으로 제한하는 데 동의하는지. 순서 학습은 별도 보강.'),
]

def legacy_pilot(root, source_reader):
    imported = json.loads((root.parent / 'historyk-review-notes-2026-10-12 (2).json').read_text())
    report = json.loads((root / 'analysis/reports/parallel-facts-2026-10-08/FINAL_INTEGRATED_REVIEW_2026-10-12.json').read_text())
    ai = {r['card_id']: r for r in report['records']}
    with closing(sqlite3.connect(f'file:{root / "canonical/cards.sqlite3"}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        current = {r['card_id']:dict(r) for r in db.execute('select * from cards')}
    result = []
    for name, category, candidates, reason, decision in SPECS:
        note = next(r for r in imported['records'] if r['snapshot']['keyword']==name)
        cid = note['card_id']
        result.append({'card_id':cid,'before':note['snapshot'],'note':note.get('note',''),
            'category':category,'after':[dict(zip(('keyword','act','req','sub','answer'),c)) for c in candidates],
            'reason':reason,'decision':decision,'questions':source_reader(root,cid)['questions'],
            'prior_evidence':{k:ai[cid].get(k) for k in ('finding','evidence_detail','sources')},
            'new_fact_check':'원문 연결 검토 및 기존 근거 재사용. 전체 역사 사실 재검증 완료 표시는 아님.'})
    selected={r['card_id'] for r in result}
    exact_king_notes={
        '요구조건이 실시한 국왕이 아니라 시대를 묻는거다. 어떤 왕때인거를 묻는거다.',
        '조건이 실시한 국왕이 아니라 시대를 묻는거다. 어떤 왕때인거를 묻는거다.'}
    exact_exclude={'이거는 제외하라.','이 카드 제외','카드 제외하라.'}
    for note in imported['records']:
        cid=note['card_id']
        if cid in selected:continue
        original=note['snapshot'];message=note.get('note','').strip()
        after=[];action='pending';ready=False
        category='개별 수정안 검토 대기'
        reason='메모는 가져왔지만 개별 출처와 수정안을 아직 확정하지 않았습니다. 미검토를 채택 가능한 제안으로 표시하지 않습니다.'
        decision='출처·기존 근거를 대조한 개별 수정안이 필요합니다.'
        if message in exact_king_notes and original['req']=='실시한 국왕':
            after=[{k:v for k,v in original.items() if k!='card_id'}]
            after[0].update(req='해당 시대',sub='왕')
            action='update';ready=True;category='요구조건 수정 · 공통 메모 기준'
            reason='어느 왕 때인지를 묻는다는 동일한 사용자 메모에 따라 요구조건·세부와 질문만 변경합니다. 기존 정답은 유지하며, 역사 사실을 새로 검증 완료한 것은 아닙니다.'
            decision='시기 관계로 변경하는 제안입니다. 원래 정답의 타당성은 출처·기존 근거를 함께 확인해 주세요.'
        elif message in exact_exclude:
            action='exclude';ready=True;category='학습 제외 요청'
            reason='이 카드에 대한 명시적인 학습 제외 메모입니다. 카드·문항 기록은 삭제하지 않습니다.'
            decision='현재 카드만 학습 제외합니다. 사건 전체나 원문을 삭제하지 않습니다.'
        elif note.get('status')=='현행 유지':
            after=[{k:v for k,v in original.items() if k!='card_id'}]
            action='keep';ready=True;category='사용자 현행 유지'
            reason='사용자가 현행 유지로 표시한 카드입니다. 카드 내용은 바꾸지 않고 채택 이력만 남깁니다.'
            decision='현행 유지 결정입니다. 기존 사진·질문·정답을 그대로 둡니다.'
        result.append({'card_id':cid,'before':original,'note':message,'category':category,'after':after,
            'reason':reason,'decision':decision,'questions':source_reader(root,cid)['questions'],
            'prior_evidence':{k:ai.get(cid,{}).get(k) for k in ('finding','evidence_detail','sources')},
            'ready':ready,'action':action,'scope':'공통 메모 기준 초안' if ready else '개별 검토 대기'})
    questions={
        '관산성 전투 전사':'관산성 전투에서 전사한 왕은?',
        '나선 정벌':'나선 정벌에 조선군 파병을 요청한 국가는?',
        '중광단':'중광단을 중심으로 조직된 독립군 부대는?',
        '정우회 선언':'정우회 선언의 영향을 받아 결성된 단체는?',
        '조선 총독부 청사':'조선 총독부 청사가 경내에 세워졌던 궁궐은?',
        '조병갑':'조병갑의 탐학에 맞서 고부에서 일어난 봉기는?',
        '함경도':'함경도와 황해도에서 방곡령이 선포된 것은 어느 왕 때인가?',
        '금산사 유폐':'금산사에 유폐되었다가 탈출하여 고려에 귀부한 인물은?',
        '공산 전투':'공산 전투 당시 고려의 국왕은?',
        '러일 전쟁':'러일 전쟁이 벌어진 연도 범위는?',
    }
    for r in result:
        r.setdefault('action','exclude' if not r['after'] else 'update')
        r.setdefault('ready',len(r['after'])<=1)
        r.setdefault('scope','대표 문항 연결 대조')
        # Role-splitting and multi-card source allocation still need a concrete plan.
        if r['before']['keyword'] in ('해동삼국','고구려의 신라 구원'):
            r['ready']=False
            r['blocked_reason']='연결 분리·역할별 정답 및 출처 배분을 먼저 확정해야 합니다.'
        if not r['ready']:r.setdefault('blocked_reason','개별 수정안이 아직 확정되지 않았습니다.')
        for c in r['after']:
            if r['action']=='keep':
                c['question']=current[r['card_id']]['question']
                c['question_image']=current[r['card_id']]['question_image']
            else:
                c['question']=questions.get(r['before']['keyword'],'어느 왕 때의 일인가?')
                c['question_image']=c['question']
        if r['ready'] and r['action']=='update':
            c=r['after'][0]
            duplicate=next((x for x in current.values() if x['card_id']!=r['card_id'] and
                (x['keyword'],x['act'] or '',x['req'],x['answer'])==
                (c['keyword'],c['act'] or '',c['req'],c['answer'])),None)
            if duplicate:
                r['ready']=False;r['blocked_reason']='동일한 카드가 이미 있습니다. 병합·출처 처리를 먼저 확인해야 합니다.'
    from common_updates import overlay
    overlay(root,result,current)
    from approved_notes import overlay as approved_overlay
    approved_overlay(result,current)
    from proposal_store import decorate
    decorate(root,result)
    return {'records':result,'stage':'사용자 채택 시 실제 반영',
        'additional_sources':['https://encykorea.aks.ac.kr/Article/E0017238',
                              'https://jsg.aks.ac.kr/dir/view?catePath=주제분류/史部&dataId=JSG_K2-3']}

def pilot(root, source_reader):
    """Current request resolutions; old removed root exports are no longer required."""
    import proposal_store as store
    from latest_requests_apply import fingerprint
    path=root.parent/'historyk-proposal-feedback-2026-10-13 (2).json'
    if not path.exists():path=root/'analysis/review-inputs/latest-requests-2026-10-13.json'
    imported=json.loads(path.read_text())
    report=json.loads((root/'analysis/reports/parallel-facts-2026-10-08/FINAL_INTEGRATED_REVIEW_2026-10-12.json').read_text())
    ai={r['card_id']:r for r in report['records']}
    result=[]
    with store.master.connect(root) as db:
        for note in imported['records']:
            cid=note['card_id'];c=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
            review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
            resolution=review.get('latest_request',{})
            matches=resolution.get('fingerprint')==fingerprint(note)
            status=resolution.get('status') if matches else 'needs_review'
            target=resolution.get('target_card_id') if matches else None
            shown=dict(db.execute('select * from cards where card_id=?',(target,)).fetchone()) if target else c
            done=status in ('update','keep','exclude','already_applied','merged')
            held=c['tier']!='필수' or status=='held'
            deferred=status=='sequence_deferred' or '순서' in (note.get('original_note','')+' '+note.get('note',''))
            r={'card_id':cid,'before':note['before'],'current':shown,'note':note.get('original_note',''),
               'latest_note':note.get('note',''),'tier':shown['tier'],'held':held,'adopted':done,
               'sequence_deferred':deferred,'ready':False,'action':'keep' if done else 'pending',
               'locked_applied':done,'conflict':False,'after':[shown] if done else [],
               'category':'요청 반영 완료' if done else '학습 보류' if held else '추가 검토 필요',
               'scope':'최신 JSON 요청 대조','reason':resolution.get('reason','현재 요청 내용과 출처를 대조해야 합니다.'),
               'decision':resolution.get('reason','확정된 수정안 또는 근거 확인이 필요합니다.'),
               'blocked_reason':'분리·통합을 포함한 일괄 반영 이력입니다. 이전 토글로 자동 복원하지 않습니다.' if done else resolution.get('reason','추가 확인 필요'),
               'questions':source_reader(root,target or cid)['questions'],
               'prior_evidence':{k:ai.get(cid,{}).get(k) for k in ('finding','evidence_detail','sources')},
               'etag':store.state(db,cid)['etag'],'proposal_signature':fingerprint(note)}
            result.append(r)
    return {'records':result,'stage':'최신 요청 반영 결과','input_file':path.name,'additional_sources':[]}
