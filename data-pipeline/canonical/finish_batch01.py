"""Apply the human-reviewed batch-01 decisions atomically, preserving provenance.

Existing IDs are retained; split children get stable IDs. The input audit is a
snapshot, so this refuses to apply if its source links have changed.
"""
from pathlib import Path
import copy
import hashlib
import json
import sqlite3
import time
import sys
import store

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / 'analysis/reports'
AUDIT = REPORT / 'RISK_BATCH01_REVIEW_2026-10-08.json'
OUTPUT = REPORT / 'RISK_BATCH01_FINISHED_2026-10-08.json'

# Values below are editorial decisions, not keyword heuristics.
CHANGES = {
 '168bd2b8eded': dict(type='제도',type_sub='기구'),
 'c8392a68ab1b': dict(keyword='실록 편찬·보관 관리',type='설명',type_sub=None,
     question='조선에서 역사 기록과 실록의 편찬·보관 관리를 담당한 상설 관청은?'),
 '17e4efef7735': dict(keyword='국민 기초 생활 보장 제도',act=None,type_sub='정책',
     question='국민 기초 생활 보장 제도를 도입한 정부는?'),
 '98380c457da2': dict(keyword='육의전 제외 금난전권 폐지',
     question='육의전을 제외한 시전 상인의 금난전권을 폐지한 조치는?'),
 '0e530c35a82a': dict(keyword='과전법에 따른 수조권 지급',type='설명',
     answer='고려 말·조선 전기',
     question='과전법에 따라 관리에게 수조권을 지급한 시기를 모두 고르면?'),
 'c1dda6c7aa1c': dict(keyword='국민 방위군 소집',
     question='국민 방위군 소집이 이루어진 정부 시기는?'),
 '0fb049948b1c': dict(type_sub='기구'),
 'b8e386000fb1': dict(type='설명',type_sub=None,
     question='조선 태종 때 문하부 낭사를 분리하여 설치한 간쟁 기관은?'),
 'b0a79357a302': dict(question='지방 세력을 견제하기 위해 상수리 제도를 시행한 국가는?'),
}

# Each child receives only the stated original source links. No sources are lost.
SPLITS = {
 '24271b37a937': [(['6210301'],dict(keyword='국자감 7재 운영',type='설명',
     req='해당 국가',sub='-',answer='고려',date=None,
     question='국자감에 전문 강좌인 7재를 운영한 국가는?'))],
 '8987851811d1': [(['6249004'],dict(keyword='학도·유학생 시험을 통한 관리 임용',act=None,
     type='설명',req='해당 제도/기구',sub='개혁',answer='1차 갑오개혁',date=None,
     question='학도·외국 유학생을 시험하여 판임관으로 임용하도록 한 개혁은?'))],
 '0a43742ddabb': [(['7417201'],dict(keyword='흑창에서 곡식 대여',act=None,type='설명',
     type_sub=None,req='해당 시대',sub='시대',answer='고려 전기',date=None,
     question='흑창에서 곡식을 빌리는 장면이 나타나는 시기는?'))],
 '46bea1b28f92': [
     (['6126002'],dict(keyword='화성·장용영 운영용 둔전 조성',act=None,type='사건',
       type_sub=None,date=None,question='수원 화성과 장용영 운영을 위한 둔전을 조성한 왕은?')),
     (['7228002'],dict(keyword='장용영 훈련 교재',act=None,type='설명',type_sub=None,
       req='문화유산/양식',sub='기록',answer='무예도보통지',date=None,
       question='장용영의 훈련 교재로 사용된 무예서는?')),
     (['7525001'],dict(keyword='장용영이 표시된 도성도',act=None,type='설명',type_sub=None,
       req='해당 시대',sub='시대',answer='조선 후기',date=None,
       question='장용영의 존재로 판단할 수 있는 도성도의 시대는?'))],
 'be9e3b0b8838': [(['6109401','6510401','6809301'],dict(keyword='양현고 운영·재정 관리',
     act=None,type='설명',type_sub=None,req='설명',sub='-',answer='관학 교육의 재정 지원',
     date=None,question='양현고가 담당한 교육상의 역할은?'))],
 'aedbc5912060': [(['6114301'],dict(keyword='정동행성 관리의 회의',act=None,type='설명',
     type_sub=None,req='해당 시대',sub='시대',answer='고려 원간섭기',date=None,
     question='원에 공녀를 보내고 정동행성에서 관리가 회의하던 고려의 시기는?'))],
 '6ce51909b667': [(['7434101'],dict(keyword='대한매일신보 구독',act=None,type='설명',
     type_sub=None,req='해당 시대',sub='시대',answer='대한제국',date=None,
     question='1905년 경부선·관부 연락선 개통 당시 대한매일신보를 구독하던 시기는?'))],
 'c7c7f6f7537b': [(['6433101'],dict(keyword='길모어 육영공원 교사 초빙',act=None,
     type='사건',type_sub=None,date=None,question='길모어 등이 육영공원 교사로 초빙된 당시 왕은?'))],
}

FINDINGS = {
 'c8392a68ab1b':'춘추관은 편찬과 보관 관리를 담당한 상설 관청이다. 실록청은 임시 편찬 기구, 사고는 보관 장소이므로 질문에 상설 관청을 명시했다.',
 '24271b37a937':'7재 개설은 예종, 운영은 개설 이후 여러 왕에게 걸친다. 운영 출처는 시행 국가인 고려를 묻는 카드로 분리했다. 74회 첫 자료의 설치와 뒤 자료의 인종 때 무학재 폐지는 구분한다.',
 '17e4efef7735':'검색어와 법 시행 선택지의 공통 사실인 제도 도입으로 질문을 정리했다. 1999년 법 제정과 2000년 시행 모두 김대중 정부다.',
 '8987851811d1':'관리 임용 시험 규정은 과거제 폐지를 직접 서술하지 않는다. 원문 규정대로 별도 개혁 식별 카드로 옮기고 직접 폐지 진술만 기존 카드에 남겼다.',
 '98380c457da2':'육의전의 예외를 명시했다. 신해통공 이름을 제시하는 탐구 주제 출처도 보존하지만 독립적인 정답 추론 단서로 점수를 과대평가하지 않는다.',
 '0a43742ddabb':'설치와 곡식 대여 장면을 분리했다. 흑창은 태조 설치 후 성종 때 의창으로 개편되므로 대여 장면을 태조 한 왕에 제한하지 않는다.',
 '46bea1b28f92':'설치, 둔전 조성, 훈련 교재, 도성도 시기를 분리했다. 장용영은 정조 때 설치되어 순조 초까지 존속하므로 지도만으로 정조를 단정하지 않는다.',
 'be9e3b0b8838':'설치는 고려 예종으로 유지하고 운영·재정 관리 출처는 교육 재정 지원의 기능 카드로 분리했다. 고려뿐 아니라 조선에도 같은 이름의 기구가 있었다.',
 'aedbc5912060':'설치한 왕과 원간섭기의 활동 장면을 분리했다. 정동행성 전체와 공민왕 때 폐지된 이문소도 구분한다.',
 '6ce51909b667':'창간은 대한제국 고종으로 유지하고 1905년 구독 장면은 대한제국 시기로 분리했다. 구독만으로 고종 한 왕을 특정하지 않는다.',
 'c7c7f6f7537b':'설립과 길모어 교사 초빙을 분리했다. 각각 조선 고종이라는 시기 답은 유지한다.',
 '0e530c35a82a':'1391년 고려 말부터 조선 전기로 이어진 과전법의 시기 범위를 복수 답으로 보완했다. 연도 하나나 조선 전기만 유일 정답으로 채점하지 않는다.',
 'c1dda6c7aa1c':'원문의 소집을 설치로 바꾸지 않았다. 1950~1951년 이승만 정부라는 답은 유지한다.',
 '168bd2b8eded':'7재 자체는 개설 사건이 아니라 국자감 전문 강좌이므로 제도>기구로 보완했다.',
 '0fb049948b1c':'광평성은 정치 기구이므로 정책에서 기구로 타입을 보완했다. 궁예라는 답은 유지한다.',
 'b8e386000fb1':'기구를 유도하는 문구는 설명이며 답은 사간원이다. 태종의 개편과 자료 뒤의 성현 활동을 동일 왕의 사건으로 합치지 않는다.',
}

URLS = {
 '춘추관':'https://theme.archives.go.kr/next/sillok/sub2_2.do',
 '칠재':'https://encykorea.aks.ac.kr/Article/E0058531',
 '양현고(고려)':'https://encykorea.aks.ac.kr/Article/E0035854',
 '양현고(고려·조선)':'https://encykorea.aks.ac.kr/Article/E0035855',
 '장용영':'https://encykorea.aks.ac.kr/Article/E0048705',
 '흑창':'https://encykorea.aks.ac.kr/Article/E0065912',
 '과전법':'https://encykorea.aks.ac.kr/Article/E0004611',
 '신해통공':'https://contents.history.go.kr/mobile/hm/view.do?levelId=hm_106_0080',
 '정동행성':'https://encykorea.aks.ac.kr/Article/E0050111',
 '대한매일신보':'https://encykorea.aks.ac.kr/Article/E0014992',
 '육영공원':'https://contents.history.go.kr/mobile/kc/view.do?levelId=kc_o402350',
 '역분전':'https://contents.history.go.kr/front/tg/print.do?levelId=tg_002_0860&treeId=&whereStr=',
 '상수리':'https://contents.history.go.kr/front/tg/view.do?levelId=tg_001_0730',
 '만권당':'https://contents.history.go.kr/front/km/view.do?levelId=km_024_0040_0010_0020',
 '국보위':'https://theme.archives.go.kr/next/chronology/searchArchive.do?page=474',
}

def source_stats(card, sources, original_count):
    card.update(exam_count=len(sources),answer_count=sum(s['side']=='정답' for s in sources),
        in_answer_deck=int(any(s['side']=='정답' for s in sources)),
        in_wrong_pool=int(any(s['side']=='오답' for s in sources)),
        first_session=min(s['session'] for s in sources),last_session=max(s['session'] for s in sources))
    # Preserve the parent's total score. Full global reranking is a separate task.
    card['importance']=(card['importance'] or 0)*len(sources)/original_count

def put(db,card,old,review,reason,source_before,operation='batch01_finish',label='35장 마무리'):
    cid=card['card_id'];v=store.values(card);now=time.strftime('%Y-%m-%dT%H:%M:%S')
    existing=db.execute('select 1 from cards where card_id=?',(cid,)).fetchone()
    cols=list(card)
    if existing:
        db.execute('update cards set '+','.join(k+'=?' for k in cols if k!='card_id')+' where card_id=?',
            [card[k] for k in cols if k!='card_id']+[cid])
    else:
        db.execute('insert into cards('+','.join(cols)+') values('+','.join('?' for _ in cols)+')',list(card.values()))
    options=[dict(s) for s in db.execute('select * from distractors where card_id=?',(cid,))]
    changed=old!=card
    event=dict(at=now,before=store.values(old),after=v,status='확인 완료',note=reason,
        card_before=old,card_after=card,sources_before=source_before,
        sources_after=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))],
        distractors_before=options,operation=operation)
    if changed:
        db.execute('delete from distractors where card_id=?',(cid,))
    db.execute('delete from card_answers where card_id=?',(cid,))
    parts=card['answer'].split('·')
    for part in parts:db.execute('insert into card_answers values(?,?,?)',(cid,part,card['question']))
    review=copy.deepcopy(review);review.setdefault('history',[]).append(event)
    review.update(after=v,status='확인 완료',maps=[s['map_id'] for s in event['sources_after']],note=(review.get('note','')+f'\n\n[2026-10-08 {label}] '+reason).strip())
    db.execute('insert or replace into reviews values(?,?)',(cid,store.dumps(review)))
    db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,now,store.dumps(event)))

def main():
    if OUTPUT.exists():raise ValueError('완료 대장이 이미 있습니다. 중복 적용하지 않습니다.')
    audit=json.loads(AUDIT.read_text());assert len(audit['records'])==35
    result=[];backup=ROOT.parent/'backups'/'before-batch01-finish-20261008.sqlite3'
    with store.locked(ROOT),store.connect(ROOT) as db:
        db.execute('begin immediate')
        before={r['card_id']:dict(r) for r in db.execute('select * from cards')}
        sources={r['id']:[dict(s) for s in db.execute('select * from card_sources where card_id=?',(r['id'],))] for r in audit['records']}
        for r in audit['records']:
            assert {s['map_id'] for s in sources[r['id']]}=={s['map_id'] for s in r['sources']},r['id']
            assert r['after']==[before[r['id']][k] or '' for k in ['keyword','act','req','answer']],r['id']
        backup.parent.mkdir(exist_ok=True)
        assert not backup.exists(),backup
        src=sqlite3.connect(f'file:{store.path(ROOT)}?mode=ro',uri=True)
        dst=sqlite3.connect(backup);src.backup(dst);src.close();dst.close()
        for r in audit['records']:
            cid=r['id'];old=before[cid];card=dict(old);card.update(CHANGES.get(cid,{}))
            if cid in CHANGES:card['question_image']=card['question'];card['pool_status']='검토 필요'
            rev=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
            reason=FINDINGS.get(cid,r['finding'])
            children=[];parent_sources=list(sources[cid]);orig_rows=[dict(z) for z in db.execute('select * from deck_rows where card_id=?',(cid,))]
            for maps,change in SPLITS.get(cid,[]):
                moved=[s for s in sources[cid] if s['map_id'] in maps];assert len(moved)==len(maps)
                child=dict(old);child.update(change);child['question_image']=child['question']
                new_id=hashlib.sha1(('batch01|'+cid+'|'+' '.join(sorted(maps))).encode()).hexdigest()[:12]
                child.update(card_id=new_id,pool_status='검토 필요',study_order=None)
                source_stats(child,moved,len(sources[cid]))
                db.execute('update card_sources set card_id=? where card_id=? and map_id in ('+','.join('?' for _ in maps)+')',[new_id,cid]+maps)
                parent_sources=[s for s in parent_sources if s['map_id'] not in maps]
                childrev=dict(before=store.values(child),after=store.values(child),status='미검토',note='',maps=maps,history=[])
                put(db,child,dict(child),childrev,reason,sources[cid])
                for row in orig_rows:
                    data=json.loads(row['row_json']);subset=set(data['매핑 ID'].split())&set(maps)
                    if not subset:continue
                    data.update(store.values(child));data['매핑 ID']=' '.join(sorted(subset))
                    pos=db.execute('select coalesce(max(position),-1)+1 from deck_rows where deck=?',(row['deck'],)).fetchone()[0]
                    data['고유넘버']='S'+new_id
                    db.execute('insert into deck_rows values(?,?,?,?)',(row['deck'],pos,new_id,store.dumps(data)))
                children.append(child)
            if children:
                assert parent_sources
                source_stats(card,parent_sources,len(sources[cid]));card['pool_status']='검토 필요'
            put(db,card,old,rev,reason,sources[cid])
            for row in orig_rows:
                data=json.loads(row['row_json']);data.update(store.values(card))
                data['매핑 ID']=' '.join(m for m in data['매핑 ID'].split() if m in {s['map_id'] for s in parent_sources})
                if data['매핑 ID']:
                    db.execute('update deck_rows set row_json=? where deck=? and position=?',(store.dumps(data),row['deck'],row['position']))
                else:
                    db.execute('delete from deck_rows where deck=? and position=?',(row['deck'],row['position']))
            for member in [card]+children:
                current_sources=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(member['card_id'],))]
                result.append(dict(parent_id=cid,card_id=member['card_id'],before=old,after=member,
                    finding=reason,sources=current_sources,review_scope='원문 텍스트·전체 연결 출처·관계·답 범위·타입 확인',
                    raw_file_sha256={str(s['session']):hashlib.sha256((ROOT/f"sources/original/{s['session']}.json").read_bytes()).hexdigest() for s in current_sources}))
        assert db.execute('select count(*) from card_sources').fetchone()[0]==6459
        for t in ['cards','card_answers','card_sources','distractors']:
            db.execute('insert or replace into meta values(?,?)',('count_'+t,str(db.execute('select count(*) from '+t).fetchone()[0])))
        revision=int(db.execute("select value from master_meta where key='revision'").fetchone()[0])+1
        db.execute("update master_meta set value=? where key='revision'",(str(revision),))
        db.commit()
        store.export_unlocked(ROOT)
    store.check(ROOT)
    payload=dict(original_cards=35,source_links=156,result_cards=len(result),new_cards=len(result)-35,
        backup=str(backup),revision=revision,records=result,official_sources=URLS,
        limitations=['PDF 이미지와 재대조한 검토는 아님','학습 순서의 전체 재계산은 별도 작업','변경 카드의 기존 오답 보기는 비우고 재검토 대상으로 표시'])
    OUTPUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in payload.items() if k not in ['records','official_sources']},ensure_ascii=False))

def refresh_evidence():
    """Refresh generated evidence after final edits through store.save()."""
    payload=json.loads(OUTPUT.read_text())
    original=json.loads(AUDIT.read_text())
    texts={s['map_id']:s['text'] for r in original['records'] for s in r['sources']}
    with store.connect(ROOT) as db:
        payload['revision']=int(store.revision(ROOT))
        for r in payload['records']:
            r['after']=dict(db.execute('select * from cards where card_id=?',(r['card_id'],)).fetchone())
            r['finding']=FINDINGS.get(r['parent_id'],r['finding'])
            r['source_texts']={s['map_id']:texts[s['map_id']] for s in r['sources']}
            r['original_questions']={f"{s['session']}-{s['qnum']}":json.loads(db.execute(
                'select payload from raw_questions where session=? and qnum=?',(s['session'],s['qnum'])).fetchone()[0]) for s in r['sources']}
    OUTPUT.write_text(json.dumps(payload,ensure_ascii=False,indent=2))
    evidence_path=REPORT/'coverage_evidence_2026-10-08.json'
    evidence=json.loads(evidence_path.read_text())
    ids={r['card_id'] for r in payload['records']}
    evidence['records']=[r for r in evidence['records'] if r['card_id'] not in ids]
    for r in payload['records']:
        card=r['after']
        evidence['records'].append(dict(card_id=r['card_id'],identity=[card[k] or '' for k in ['keyword','act','req','answer']],
            map_ids=[s['map_id'] for s in r['sources']],raw_file_sha256=r['raw_file_sha256'],
            report='../../../analysis/reports/RISK_BATCH01_FINISHED_2026-10-08.md'))
    evidence_path.write_text(json.dumps(evidence,ensure_ascii=False,indent=2))
    print('45개 최종 카드·원문·출처 스냅샷과 검토 근거를 갱신했습니다.')

if __name__=='__main__':
    if '--refresh' in sys.argv:refresh_evidence()
    else:main()
