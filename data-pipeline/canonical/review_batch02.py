"""Apply explicit source-reviewed decisions; never auto-confirm screened cards."""
from pathlib import Path
import ast
import hashlib
import json
import sqlite3
import store

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / 'analysis/reports'
OUTPUT = REPORTS / 'RISK_BATCH02_REVIEW_2026-10-08.json'
LABEL = '2차'
# Each tuple is (question, editorial finding, changed Korean fields, status).
DECISIONS = {
 'f9b0a5e32fe2': ('헌병이 일반 경찰 업무를 맡는 헌병 경찰제가 시행된 일제의 통치 시기는?', '제복·칼·태형 및 헌병의 일반 경찰 업무는 무단통치의 단서다. 오답 출처의 전시 동원 지문 시기를 이 카드 답으로 옮기지 않는다.', {}, '확인 완료'),
 '49746ab76b21': ('쌍기의 건의를 받아 고려에서 과거제를 처음 도입한 왕은?', '도입과 후대 과거 운영을 구분한다. 모든 출처에 최초 시행 또는 쌍기의 건의가 있다.', {}, '확인 완료'),
 '04c805b0bfbe': ('회사 설립에 총독의 허가를 받도록 하는 회사령이 공포·시행된 일제의 통치 시기는?', '허가제 회사령의 공포·시행을 묻는다. 회사령 폐지·신고제 전환을 같은 관계로 묶지 않는다.', {}, '확인 완료'),
 'a196ecf0abec': (None, '사업 실시·조사 문서와 담당 기관 설립을 구분해야 한다. 6542501·7443301은 임시 토지 조사국 설립 자체를 말하므로 출처 분리 대상이다. 역사적 시대 답 자체는 무단통치기로 타당하다.', {}, '재검토'),
 'cf92ea2990b4': ('한미 상호 방위 조약이 체결된 당시 대한민국 정부는?', '연표의 체결 표지를 포함하여 체결 당시 정부를 묻는다. 이승만을 조약의 서명자로 표현하지 않는다.', {'행위':'체결'}, '확인 완료'),
 '136df220b3b7': ('조선인에게만 태형을 적용한 조선 태형령이 시행된 일제의 통치 시기는?', '공포·시행·적용 사례를 공통 시행 시기로 묶는다. 통치기의 교육상 구분과 폐지 시점은 구분한다.', {}, '확인 완료'),
 '9c727b0b5196': (None, '5807001은 설치 이후의 교역이고 6305002·6908001은 5소경 소재 촌락 문서이다. 이 세 출처는 신문왕 재위만으로 제한할 수 없다. 설치·정비 7건과 존속·운영 3건의 분리가 필요하다.', {}, '재검토'),
 'e00d3b44b65b': ('과전법을 고쳐 현직 관리에게만 수조지를 지급하는 직전법을 도입한 왕은?', '도입 행위로 제한한다. 수신전·휼양전 폐지와 현직 관리 지급이라는 제도 변경의 주체는 세조다.', {}, '확인 완료'),
 'f7abed8f8e19': ('2007년 한미 자유 무역 협정(FTA) 체결 당시 대한민국 정부는?', '10개 출처는 체결 표지 또는 체결 반대 시위이며 발효 출처는 없다. 체결과 발효의 정부를 혼동하지 않도록 질문에 2007년 체결을 명시했다.', {}, '확인 완료'),
 '33d0e0e7bcb9': ('1953년 6.25 전쟁의 정전 협정이 체결될 당시 대한민국 정부는?', '정전 체결 당시 정부는 이승만 정부이나 대한민국은 협정 서명 당사자가 아니다. 다수 본문 출처는 정전이라는 말 없이 6.25 전쟁에서 파생된 학습 관계다. 원문에 정전이 직접 등장한 것으로 집계하지 않는다.', {}, '확인 완료'),
 '383f9a9f627a': ('정계와 계백료서를 지어 관리가 지켜야 할 규범을 제시한 고려의 왕은?', '모든 연결 출처가 저술·반포와 관리 규범을 말하며 태조라는 관계를 유지한다.', {}, '확인 완료'),
 '6f1ac708237e': ('호족을 견제하고 재정을 확충하기 위해 노비안검법을 실시한 고려의 왕은?', '실시·목적·재정 확충의 동일 정책 관계다. 순서형 자료의 노비 문서 소각 등 다른 왕의 정책과 구분했다.', {}, '확인 완료'),
 '6047a74635b9': ('고구려가 신라에 침입한 왜를 격퇴한 400년 당시 두 나라의 왕을 모두 고르면?', '복수 답을 허용하되 원정 지휘자와 신라 재위 왕을 혼동하지 않도록 두 나라의 재위 왕이라는 질문으로 명시했다.', {}, '확인 완료'),
 'db3e71f30cae': ('청과의 경계를 정하는 백두산정계비가 건립된 당시 조선의 왕은?', '7개 출처가 건립·국경 획정이다. 방문·보존 등 후대 활용을 건립 시기로 단정한 출처는 없다.', {}, '확인 완료'),
 '030aaa5b959a': ('최저임금법을 제정하고 최저임금위원회를 설치한 대한민국 정부는?', '6개 출처는 법 제정·위원회 설치·제정 이후 심의이다. 임금 지급 운영 전체를 전두환 정부만의 일로 제한하지 않도록 질문을 좁혔다.', {}, '확인 완료'),
 '6d780dc64881': ('국가의 의례를 정리한 국조오례의를 완성한 조선의 왕은?', '세종의 시작·예종의 계승과 성종의 완성을 구별한다. 6개 출처 모두 완성을 설명한다.', {}, '확인 완료'),
 '76ddaacb774e': ('최충헌이 봉사 10조를 올려 시정 개혁을 건의한 당시 고려의 왕은?', '건의한 인물은 최충헌, 받은 왕은 명종이다. 왕을 저자로 묻지 않는다.', {}, '확인 완료'),
 '809e6c92ecc4': ('조선 민립 대학 기성회 창립·조직이 추진된 일제의 통치 시기는?', '설립 운동·준비회·기성회 창립이라는 문맥을 함께 확인했다. 민립 대학이 실제 개교한 것으로 표현하지 않는다.', {}, '확인 완료'),
 'ae0c434465de': ('송시열·이완 등을 중심으로 어영청을 강화하며 북벌을 추진한 조선의 왕은?', '송시열·이완·어영청을 중심으로 한 북벌을 명시해 후대의 북벌론 일반과 구분했다.', {}, '확인 완료'),
 'e9e1934a5314': (None, '창립 대회·결성은 1923년 문화통치기에 해당한다. 그러나 7440201은 단체의 차별 철폐 활동 일반이고 형평사는 1930년대에도 활동했다. 창립과 활동 범위는 분리 검토해야 한다.', {}, '재검토'),
 '1d345ebb5321': ('조의제문을 구실로 김일손 등 사림을 탄압한 무오사화가 일어난 조선의 왕은?', '7개 원문은 조의제문 작성이 아니라 무오사화의 탄압 문맥이다. 작성은 세조 때이므로 원래의 "어느 왕 때의 것인가"는 모호했다. 원문에 있는 탄압 행위를 키워드로 명시했다.', {'키워드':'조의제문을 구실로 사림 탄압','타입':'설명'}, '확인 완료'),
 '8d9668f57502': (None, '4개 출처는 설치, 6846003은 불법 연행·운영이다. 삼청작전은 1980년 8월 전두환 대통령 취임 전에 시작하여 취임 후에도 이어졌다. 설치를 전두환 정부의 일로만 채점하면 엄밀하지 않다. 설치 시점과 신군부의 주도·운영을 분리해야 한다.', {}, '재검토'),
}

URLS = [
 'https://dh.aks.ac.kr/sillokwiki/index.php/조의제문(弔義帝文)',
 'https://encykorea.aks.ac.kr/Article/E0036803',
 'https://encykorea.aks.ac.kr/Article/E0066508',
 'https://archives.kdemo.or.kr/contents/view/168',
 'https://www.korea.kr/news/policyNewsView.do?newsId=148728179',
 'https://encykorea.aks.ac.kr/Article/E0063567',
 'https://encykorea.aks.ac.kr/Article/E0047318',
]

def main():
    if OUTPUT.exists():
        raise RuntimeError('이미 적용된 대장입니다. 중복 적용하지 않습니다.')
    constants = {}
    tree = ast.parse((ROOT/'review-web/server.py').read_text())
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ['ACTS','TYPES','REQUIREMENTS']:
                    constants[target.id] = ast.literal_eval(node.value)
    # Backup before the first edit. save() independently checks revisions on each edit.
    backup = ROOT.parent/'backups'/('before-'+OUTPUT.stem.lower()+'.sqlite3')
    with store.locked(ROOT):
        if backup.exists(): raise RuntimeError('이미 존재하는 백업을 덮어쓰지 않습니다.')
        backup.parent.mkdir(exist_ok=True)
        src = sqlite3.connect(f'file:{store.path(ROOT)}?mode=ro', uri=True)
        dst = sqlite3.connect(backup); src.backup(dst); dst.close(); src.close()
    records = []
    for cid, (question, finding, changes, status) in DECISIONS.items():
        with store.connect(ROOT) as db:
            before = dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
            sources = [dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))]
            review = json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
            rev = db.execute("select value from master_meta where key='revision'").fetchone()[0]
        assert not before['excluded']
        values = store.values(before); values.update(changes)
        note = (review.get('note','') + f'\n\n[2026-10-08 {LABEL} 원문 대조] ' + finding).strip()
        settings = dict(question=question,question_image=question) if question else {}
        store.save(ROOT, dict(card_id=cid,revision=rev,values=values,status=status,note=note,settings=settings),
                   constants['REQUIREMENTS'],constants['TYPES'],constants['ACTS'])
        with store.connect(ROOT) as db:
            after = dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
            assert sources == [dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))]
        records.append(dict(card_id=cid,before=before,after=after,sources=sources,status=status,finding=finding))
    OUTPUT.write_text(json.dumps(dict(records=records,fact_sources=URLS),ensure_ascii=False,indent=2)+'\n')
    ledger_path=REPORTS/'coverage_evidence_2026-10-08.json'
    ledger=json.loads(ledger_path.read_text());existing={r['card_id']:r for r in ledger['records']}
    for r in records:
        a=r['after']; sessions={f"{s['session']:02}" for s in r['sources']}
        existing[r['card_id']]=dict(card_id=r['card_id'],identity=[a[k] or '' for k in ['keyword','act','req','answer']],
            card_values={k:a[k] for k in ['keyword','act','type','type_sub','req','sub','answer','question','question_image','date','form','image_id']},
            map_ids=[s['map_id'] for s in r['sources']],
            raw_file_sha256={s:hashlib.sha256((ROOT/f'sources/original/{s}.json').read_bytes()).hexdigest() for s in sessions},
            report='../../../analysis/reports/'+OUTPUT.with_suffix('.md').name)
    ledger['records']=list(existing.values());ledger_path.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
    text=f'# {LABEL} 카드 원문 대조 — 2026-10-08\n\n'
    passed=sum(r['status']=='확인 완료' for r in records)
    text+=f'{len(records)}장: 관계 확인·질문 보완 {passed}장, 재검토 {len(records)-passed}장. 전체 검토 완료를 뜻하지 않는다. 기존 메모와 모든 출처를 보존했다. 재검토는 미해결 상태이며 검증 통과 장수에 포함하지 않는다.\n\n'
    for r in records:
        a=r['after'];text+=f"## {a['keyword']} — {r['status']}\n\n- ID: `{r['card_id']}`\n- 질문: {a['question']}\n- 답: {a['answer']}\n- 출처: {', '.join(s['map_id'] for s in r['sources'])}\n\n{r['finding']}\n\n"
    text+='## 역사적 사실 교차 확인\n\n'+'\n'.join('- '+u for u in URLS)+'\n'
    OUTPUT.with_suffix('.md').write_text(text)
    print(json.dumps(store.check(ROOT),ensure_ascii=False,indent=2))

if __name__=='__main__': main()
