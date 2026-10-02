"""Apply reviewed keyword-only changes with durable review history and atomic-file rollback.
Run without --apply to stage and validate; --apply publishes the validated files.
"""
import csv,copy,datetime,hashlib,json,os,sqlite3,sys,tempfile,shutil
from pathlib import Path
P=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(P/'analysis/scripts'))
from review_edits import apply_edits,FIELDS,identity
pairs=[('22담로','22담로 왕족 파견'),('간경도감','간경도감 설치'),('집현전','집현전 설치'),('비변사','비변사 처음 설치'),('신문고','신문고 처음 설치'),('호패법','호패법 재실시'),('경국대전','경국대전 완성·반포'),('건원중보','건원중보 주조'),('계미자','계미자 주조'),('광평성','광평성 설치'),('국학','국학 설치'),('금위영','금위영 창설'),('남경','한양의 남경 승격'),('대보단','대보단 설치'),('독서삼품과','독서삼품과 시행'),('별무반','별무반 편성'),('과거제','고려 과거제 도입'),('노비안검법','노비안검법 실시'),('동시전','동시전 설치'),('진대법','진대법 실시'),('직전법','직전법 도입'),('초계문신제','초계문신제 시행'),('태학','태학 설립'),('화통도감','화통도감 설치')]
pairs += [('상평창','상평창 설치'),('역분전','역분전 지급'),('영정법','영정법 제정'),('청연각·보문각','청연각·보문각 설립')]
pairs += [('대전통편','대전통편 편찬'),('대전회통','대전회통 편찬'),('속대전','속대전 편찬'),('시정 전시과','시정 전시과 제정'),('정계·계백료서','정계·계백료서 저술'),('지계아문','지계아문 설치')]
pairs += [('계해약조','계해약조 체결'),('기유약조','기유약조 체결'),('경기도한정 대동법','경기도 대동법 시행'),('상수리 제도','상수리 제도 시행'),('훈련도감','훈련도감 창설')]
pairs += [('국가 인권 위원회','국가 인권 위원회 설립','해당 시대'),('농지 개혁법','농지 개혁법 제정','해당 시대'),('반민족 행위 처벌법','반민족 행위 처벌법 제정','해당 시대'),('토지 조사령','토지 조사령 제정','해당 시대')]
pairs += [('거창 사건 특별 조치법','거창 사건 특별 조치법 제정','해당 시대'),('진실·화해를 위한 과거사 정리 기본법','진실·화해를 위한 과거사 정리 기본법 제정','해당 시대'),('친일 반민족 행위 진상 규명 위원회','친일 반민족 행위 진상 규명 위원회 출범','해당 시대'),('호포제','호포제 시행','해당 시대')]
names=['sources/original/all.csv','sources/original/all_wrong.csv','analysis/review_edits.json','analysis/distractors.json','output/historyk.db','analysis/types_hand.json','analysis/req_hand.json']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def connect(p):
 c=sqlite3.connect(p);c.row_factory=sqlite3.Row;return c
now=datetime.datetime.now().isoformat(timespec='seconds')
original={n:sha(P/n) for n in names}
db=connect(f'file:{P}/output/historyk.db?mode=ro')
allcards=[dict(r) for r in db.execute('select * from cards')]
store=json.loads((P/'analysis/review_edits.json').read_text());oldstore=copy.deepcopy(store)
changes=[];edits={}
for item in pairs:
 old,new,*requirements=item
 req= requirements[0] if requirements else '실시한 국왕'
 found=[r for r in allcards if r['keyword']==old and r['req']==req and not r['excluded']]
 if not found:
  assert any(r['keyword']==new and r['req']==req for r in allcards),(old,'missing')
  continue
 assert len(found)==1
 r=found[0];before=dict(zip(FIELDS,[old,'>'.join(filter(None,[r['type'],r['type_sub']])),r['req'],r['sub'] or '-',r['answer'],r['date'] or '']))
 after=dict(before,키워드=new);newid=hashlib.sha1('|'.join(identity(after)).encode()).hexdigest()[:12]
 assert not any(x['card_id']==newid for x in allcards),(new,'duplicate')
 matches=[(k,v) for k,v in store['entries'].items() if identity(v['after'])==identity(before)]
 assert len(matches)<=1
 key,entry=matches[0] if matches else (r['card_id'],{'before':before,'after':before,'maps':[x[0] for x in db.execute('select map_id from card_sources where card_id=?',(r['card_id'],))],'history':[],'status':'미검토','note':''})
 entry=copy.deepcopy(entry)
 assert not entry.get('note'),(old,'requires note review',entry.get('note'))
 actualmaps={x[0] for x in db.execute('select map_id from card_sources where card_id=?',(r['card_id'],))}
 assert set(entry['maps'])==actualmaps,(old,'mapping changed')
 entry['history'].append({'at':now,'before':before,'after':after,'status':entry.get('status','미검토'),'note':entry.get('note',''),'reason':'원문 대조 후 핵심 행위 보완. 정답·요구조건·검토 상태·메모 보존.','old_card_id':r['card_id'],'new_card_id':newid})
 entry['after']=after;store['entries'][key]=entry
 edits[key]=dict(entry,before=before)
 changes.append((r,newid,before,after,key))
if not changes: print('Already applied');sys.exit()
with tempfile.TemporaryDirectory(prefix='historyk-keyword-') as tmp:
 stage=Path(tmp)
 for n in names:
  (stage/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(P/n,stage/n)
 apply_edits(stage,edits)
 (stage/'analysis/review_edits.json').write_text(json.dumps(store,ensure_ascii=False,indent=2)+'\n')
 pools=json.loads((stage/'analysis/distractors.json').read_text())
 th=json.loads((stage/'analysis/types_hand.json').read_text());rh=json.loads((stage/'analysis/req_hand.json').read_text())
 stagedb=connect(stage/'output/historyk.db')
 for r,newid,b,a,key in changes:
  oldkey='|'.join(identity(b));newkey='|'.join(identity(a))
  if oldkey in pools:
   assert newkey not in pools;pools[newkey]=pools.pop(oldkey)
  if b['키워드'] in th:
   assert a['키워드'] not in th or th[a['키워드']]==th[b['키워드']]
   th[a['키워드']]=th[b['키워드']]
  if oldkey in rh:
   assert newkey not in rh or rh[newkey]==rh[oldkey]
   rh[newkey]=rh[oldkey]
  stagedb.execute('update cards set card_id=?,keyword=? where card_id=?',(newid,a['키워드'],r['card_id']))
  for table in ['card_answers','card_sources','distractors']:stagedb.execute(f'update {table} set card_id=? where card_id=?',(newid,r['card_id']))
 stagedb.commit()
 for f,data in [('distractors.json',pools),('types_hand.json',th),('req_hand.json',rh)]:
  (stage/'analysis'/f).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
 # Compare every DB row with only the intended keyword/ID substitutions allowed.
 idmap={r['card_id']:nid for r,nid,*_ in changes};kwmap={r['card_id']:a['키워드'] for r,nid,b,a,key in changes}
 for table, in db.execute("select name from sqlite_master where type='table'"):
  expected=[]
  for rr in db.execute(f'select * from {table}'):
   rr=dict(rr);cid=rr.get('card_id')
   if cid in idmap:
    rr['card_id']=idmap[cid]
    if table=='cards':rr['keyword']=kwmap[cid]
   expected.append(rr)
  actual=[dict(rr) for rr in stagedb.execute(f'select * from {table}')]
  canon=lambda rows:sorted(json.dumps(v,sort_keys=True,ensure_ascii=False) for v in rows)
  assert canon(expected)==canon(actual),table
 assert stagedb.execute('pragma integrity_check').fetchone()[0]=='ok'
 for t in ['card_sources','card_answers','distractors']:
  assert stagedb.execute(f'select count(*) from {t} t left join cards c on c.card_id=t.card_id where c.card_id is null').fetchone()[0]==0
 stagedb.close()
 # Replay must be idempotent, as when corrections are reapplied after pipeline generation.
 csvhash={n:sha(stage/n) for n in names[:2]}
 apply_edits(stage,edits)
 assert csvhash=={n:sha(stage/n) for n in names[:2]}
 for r,nid,b,a,key in changes:
  old=oldstore['entries'].get(key)
  if old:
   assert store['entries'][key]['history'][:-1]==old['history']
   assert store['entries'][key].get('note')==old.get('note')
   assert store['entries'][key].get('status')==old.get('status')
 assert original=={n:sha(P/n) for n in names},'Concurrent edit; stopped'
 print('Validated',len(changes),'changes; full DB comparison, mappings, history, integrity, replay passed')
 if '--apply' not in sys.argv:sys.exit()
 backup=P/'analysis/review_backups'/('keyword-actions-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S'))
 backup.mkdir(parents=True)
 for n in names:
  (backup/n).parent.mkdir(parents=True,exist_ok=True);shutil.copy2(P/n,backup/n)
 (backup/'manifest.json').write_text(json.dumps({n:True for n in names}))
 journal=P/'analysis/review_pending.json'
 assert not journal.exists(),'Existing pending transaction'
 journal.write_text(json.dumps({'backup':str(backup)}))
 try:
  for n in names:
   target=P/n;temp=target.with_suffix(target.suffix+'.action-tmp');shutil.copy2(stage/n,temp);os.replace(temp,target)
 except BaseException:
  for n in names:shutil.copy2(backup/n,P/n)
  raise
 finally:journal.unlink()
 log=['# 핵심 행위 보완 실제 적용','','적용: '+now,'',f'{len(changes)}장 키워드만 변경. 카드 수·정답·요구조건·메모·검토 상태·학습제외·등급·출처·학습순서·오답 후보는 보존했다. 이름 기반 ID 변경은 아래 대응표와 기존 검토 이력에 기록했다.','',f'백업: `{backup}`','','| 이전 ID | 새 ID | 이전 키워드 | 적용 키워드 | 정답 |','|---|---|---|---|---|']
 for r,nid,b,a,key in changes:log.append(f'| {r["card_id"]} | {nid} | {b["키워드"]} | {a["키워드"]} | {a["정답"]} |')
 log+=['','검증: 전체 DB 행 비교(의도한 이름·ID만 변경), 연결 누락 없음, DB 무결성, CSV 수정 재적용 동일성, 사용자 이력·메모·상태 보존. 원문 JSON 및 회차별 CSV는 변경하지 않았다.','']
 with (P/'sources/original/EVENT_KEYWORD_APPLIED_2026-10-02.md').open('a') as f: f.write('\n\n'+'\n'.join(log))
 print('Applied; backup:',backup)
