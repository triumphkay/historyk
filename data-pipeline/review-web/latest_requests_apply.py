"""Transactional latest-request application. Preview first; preserves notes and source history."""
import argparse,copy,hashlib,json,sqlite3,time
from pathlib import Path
import proposal_store as ps

ROOT=Path(__file__).resolve().parents[1]
INPUT='historyk-proposal-feedback-2026-10-13 (2).json'
FIELDS=('keyword','act','req','sub','answer','question','question_image','date','excluded','type','type_sub')
KEEP={'하정사','호우총 청동그릇','하사창동 철조석가여래좌상','소 이용 깊이갈이','도평의사사','박문국','영국 상인 100리 활동 제약','일본 육군 대장 저격','한성 은행·대한 천일 은행 설립','학도·유학생 시험을 통한 관리 임용'}
ERA={'최충헌 집권','서경 천도 주장','탄금대 전투','태인 의병 봉기','발해 멸망','재정 고문 부임','보장왕 항복','불씨잡변','대문예'}

def input_records(root):return json.loads((root.parent/INPUT).read_text())['records']
def fingerprint(r):return ps.signature({k:r.get(k) for k in ('card_id','note','status','original_note')})
def plan(db,root):
    cards={r['card_id']:dict(r) for r in db.execute('select * from cards')};items=[]
    for r in input_records(root):
        cid=r['card_id'];c=cards[cid];name=r['before']['keyword'];note=r.get('note','').strip()
        review=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
        if review.get('latest_request',{}).get('fingerprint')==fingerprint(r) and review['latest_request'].get('status')!='needs_review':continue
        v={};status='unresolved';reason=''
        if c['tier']!='필수':status='held';reason='비필수 카드 보류; 요청 내용은 보존'
        elif name in ERA:
            v.update(req='해당 시대',sub='왕');status='update'
        elif name=='경부선 철도 개통':
            v.update(req='해당 시대',sub='왕·연도',answer='대한제국 고종 1905년',date='1905');status='update'
        elif name=='제국 대장 공주':
            v.update(req='해당 시대',sub='시대',answer='고려 원간섭기');status='update'
        elif name=='중종반정으로 폐위':
            v.update(req='해당 주체',sub='왕');status='update'
        elif name in ('금석과안록','해인사 묘길상탑기'):
            v.update(excluded='사용자 최신 메모에 따른 학습 제외');status='exclude'
        elif name=='동북항일연군':v.update(keyword='동북항일연군 개편');status='update'
        elif name=='강홍립':v.update(keyword='강홍립 출전',req='해당 시대',sub='왕');status='update'
        elif name=='통리기무아문':v.update(keyword='통리기무아문 설치',req='촉발/관련 사건',sub='원인');status='update'
        elif name=='왕실 외척 다툼':v.update(keyword='왕실 외척 다툼으로 윤임 제거',req='해당 시대',sub='왕');status='update'
        elif name=='여권통문':v.update(keyword='여권통문 발표');status='update'
        elif name=='미륵불':v.update(keyword='미륵불 자처',req='해당 주체',sub='인물');status='update'
        elif name=='정도전 숙청':v.update(keyword='민무구·민무질 제거',req='해당 시대',sub='왕');status='update'
        elif name=='조선 독립 동맹':v.update(keyword='조선 독립 동맹 산하 군사 조직으로 개편',req='소속 단체/부대',sub='개편 전 부대',question='조선 독립 동맹 산하 군사 조직으로 개편되기 전 부대는?');status='update'
        elif name=='국가 재건 최고 회의':v.update(act='구성',req='해당 시대',sub='연도',answer='1961년',date='1961-05-19',question='국가 재건 최고 회의가 구성된 연도는?');status='update'
        elif name=='신문지법':v.update(req='해당 시대',sub='왕·연도',answer='대한제국 순종 1907년',question='신문지법이 제정·공포된 것은 어느 황제 때이며 몇 년인가?');status='update'
        elif name=='단연보국채':v.update(act='집필',req='주도/관련 인물',sub='작성자',answer='신채호',question='논설 단연보국채의 작성자는?');status='update';reason='저자 재고증 근거로 사용자 요청 반영. 기관 간 장지연 귀속 자료와의 차이는 근거 보고서에 보존.'
        elif name=='[사진]' and cid=='d57f674cba93':v.update(req='문화유산 명칭',sub='유물',answer='농경문 청동기',question='사진 속 유물의 이름은?',type='문화',type_sub='유산');status='update'
        elif name=='을사의병':v.update(keyword='민종식의 의병부대 홍주성 점령',req='설명',sub='사건',answer='을사의병',question='민종식의 의병부대가 홍주성을 점령한 것은 어떤 의병 운동인가?');status='update'
        elif name=='고려 귀부':v.update(keyword='견훤의 고려 귀부',req='해당 시대',sub='왕');status='update'
        elif name=='조선책략 소개':v.update(req='해당 시대',sub='왕',answer='조선 고종');status='update';reason='1880년 고종 때 소개: https://sillok.history.go.kr/id/kza_11709008_002'
        elif name=='허적':v.update(keyword='허적 제거',req='해당 시대',sub='왕');status='update'
        elif name=='금나라 사대 요구':v.update(keyword='금나라 사대 요구 수용',req='해당 시대',sub='왕');status='update'
        elif name=='정여립':v.update(keyword='정여립 모반 사건',req='해당 시대',sub='왕');status='update'
        elif name=='결혼도감':v.update(req='상대 국가',sub='국가');status='update'
        elif name=='부여풍 추대':status='sequence_deferred';reason='기이편 메모는 오기라는 사용자 확인에 따라 미적용. 순서 작업은 별도.'
        elif name=='조병갑':
            v.update(keyword='군수 조병갑의 탐학에 맞선 농민 봉기',req='촉발/관련 사건',sub='사건 식별',answer='고부 민란',question='군수 조병갑의 탐학에 맞서 일어난 농민 봉기는?');status='update'
        elif name=='[사진]' and c['answer'] in KEEP:status='keep'
        elif name in KEEP:status='keep'
        # A previously adopted card is not automatically a resolution of a NEW request.
        elif ps.state(db,cid)['adopted'] and not note:status='already_applied'
        elif ps.state(db,cid)['adopted'] and name not in ('조광조 신원 복구','신문지법','단연보국채'):status='already_applied'
        if status=='update':
            after={**c,**v}
            if 'question' not in v:
                if after['req']=='해당 시대':q=after['keyword']+': '+('어느 시대인가?' if after['sub']=='시대' else '어느 왕 때의 일인가?')
                elif name=='중종반정으로 폐위':q='중종반정으로 폐위된 왕은?'
                elif name=='결혼도감':q='고려에 공녀를 요구한 상대 국가는?'
                elif name=='통리기무아문':q='통리기무아문 설치의 배경이 된 조약은?'
                elif name=='동북항일연군':q='동북항일연군으로 개편되기 전 조직은?'
                elif name=='미륵불':q='미륵불을 자처한 인물은?'
                elif name=='여권통문':q='여권통문 발표와 관련된 여성 단체는?'
                else:q=c['question']
                v.update(question=q)
            if name=='경부선 철도 개통':v['question']='경부선 철도 개통은 어느 왕 때이며 몇 년인가?'
            v['question_image']=v['question']
        if status=='unresolved':reason='추가 자료 대조·분리 또는 요청 대상별 처리 필요'
        if cid=='3165a45f810c':reason='원문은 1197년 명종 폐위, 최충헌 집권은 1196년의 별도 사건입니다. 같은 사건으로 덮어쓰면 출처 의미가 달라집니다.'
        if cid=='1d0687d27204':reason='현재 연결 원문은 인종의 조광조 신원 복구 유언입니다. 선조의 후대 복구와 구분해야 하므로 정답을 일괄 치환하지 않았습니다.'
        items.append({'card_id':cid,'name':name,'status':status,'changes':v,'reason':reason,'request':r,'fingerprint':fingerprint(r),'expected':ps.signature(ps.snapshot(db,cid))})
    return items

def set_card(db,cid,changes):
    c=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone());c.update(changes)
    if c.get('excluded'):c['study_order']=None
    cols=[k for k in c if k!='card_id']
    db.execute('update cards set '+','.join(k+'=?' for k in cols)+' where card_id=?',[c[k] for k in cols]+[cid])
    db.execute('delete from card_answers where card_id=?',(cid,))
    for part in c['answer'].split('·'):db.execute('insert into card_answers values(?,?,?)',(cid,part,c['question']))
    db.execute('delete from distractors where card_id=?',(cid,))
    ps.sync_deck(db,c)
    if c['req'] and c['sub']:
        db.execute('insert or ignore into requirements values(?,?,?)',(c['req'],c['sub'],c['question']))
    return c

def resolve(db,item,at,status=None):
    cid=item['card_id'];r=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
    old=r.get('latest_request')
    r['latest_request']={'fingerprint':item['fingerprint'],'at':at,'status':status or item['status'],'note':item['request'].get('note',''),'reason':item['reason']}
    r.setdefault('history',[]).append({'operation':'latest_request_resolution_v2','at':at,'previous_resolution':old,'resolution':r['latest_request']})
    r['after']=ps.master.values(dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone()))
    db.execute('update reviews set payload=? where card_id=?',(ps.master.dumps(r),cid))

def apply(root,items,backup_name='before-latest-requests-2026-10-13.sqlite3'):
    at=time.strftime('%Y-%m-%dT%H:%M:%S');events=[]
    with ps.master.locked(root):
        backup=root/'canonical/proposal-backups'/backup_name;backup.parent.mkdir(parents=True,exist_ok=True)
        if backup.exists():raise ValueError('같은 배치의 백업이 이미 있습니다.')
        with sqlite3.connect(f'file:{ps.master.path(root)}?mode=ro',uri=True) as src:
            with sqlite3.connect(backup) as dst:src.backup(dst)
        with ps.master.connect(root) as db:
            db.execute('begin immediate')
            for item in items:
                cid=item['card_id'];before=ps.snapshot(db,cid)
                if ps.signature(before)!=item['expected']:raise ValueError('계획 이후 변경된 카드: '+cid)
                if item['status']=='unresolved':
                    resolve(db,item,at,'needs_review');continue
                if item['changes']:
                    candidate={**before['cards'][0],**item['changes']}
                    dup=db.execute("select card_id from cards where card_id!=? and keyword=? and ifnull(act,'')=? and req=? and answer=?",(cid,candidate['keyword'],candidate['act'] or '',candidate['req'],candidate['answer'])).fetchone()
                    if dup:
                        item['reason']='기존 동일 카드와 통합 필요: '+dup[0];item['status']='unresolved';continue
                    set_card(db,cid,item['changes'])
                resolve(db,item,at)
                after=ps.snapshot(db,cid)
                event={'operation':'latest_request_apply_v2','at':at,'before':before,'after':after,'request':item['request'],'resolution':item['status'],'backup':str(backup)}
                db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps(event)));events.append({'card_id':cid,'name':item['name'],'status':item['status'],'changes':item['changes']})
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            for table in ('cards','card_answers','card_sources','distractors'):db.execute('insert or replace into meta values(?,?)',('count_'+table,str(db.execute('select count(*) from '+table).fetchone()[0])))
        ps.master.export_unlocked(root)
    return {'at':at,'applied':events,'unresolved':[{'card_id':i['card_id'],'name':i['name'],'reason':i['reason']} for i in items if i['status']=='unresolved'],'check':ps.master.check(root)}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--apply',action='store_true');a=p.parse_args()
    with ps.master.connect(ROOT) as db:items=plan(db,ROOT)
    result=apply(ROOT,items) if a.apply else [{k:v for k,v in i.items() if k not in ('request','expected','fingerprint')} for i in items]
    print(json.dumps(result,ensure_ascii=False))
