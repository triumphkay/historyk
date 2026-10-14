"""Split four explicitly reviewed establishment/operation source groups."""
from pathlib import Path
import hashlib
import json
import sqlite3
import store
from finish_batch01 import put, source_stats

ROOT=Path(__file__).resolve().parents[1]
REPORT=ROOT/'analysis/reports'
OUTPUT=REPORT/'RISK_BATCH02_SPLIT_2026-10-08.json'
AUDIT=REPORT/'RISK_BATCH02_REVIEW_2026-10-08.json'
LABEL='2차'
SPLITS={
 'a196ecf0abec': (
  dict(question='토지 조사 사업이 실시된 일제의 통치 시기는?'),
  ['6542501','7443301'],
  dict(keyword='임시 토지 조사국',act='설립',type='단체',type_sub='기관',date=None,
       question='토지 조사 사업을 담당한 임시 토지 조사국이 설립된 일제의 통치 시기는?'),
  '토지 조사 사업 실시와 임시 토지 조사국 설립의 서로 다른 행위를 분리했다. 시대 답은 모두 무단통치기로 유지한다.'),
 '9c727b0b5196': (
  dict(act='정비',question='9주 5소경 체제를 갖추어 지방 행정 구역을 정비한 신라의 왕은?'),
  ['5807001','6305002','6908001'],
  dict(keyword='9주 5소경 운영',act=None,type='설명',type_sub=None,req='해당 시대',sub='시대',
       answer='통일신라',date=None,question='9주 5소경 체제가 운영되고 서원경 주변 촌락이 조사되던 신라의 시기는?'),
  '정비한 왕은 신문왕으로 유지하고 교역·촌락 문서에 나타난 체제의 존속은 통일신라로 분리했다. 서원경이라는 말만으로 신문왕 재위를 단정하지 않는다.'),
 'e9e1934a5314': (
  dict(act='창립',question='백정의 신분 해방을 위해 조선 형평사가 창립된 일제의 통치 시기는?'),
  ['7440201'],
  dict(keyword='조선 형평사',act=None,req='설명',sub='-',answer='백정의 신분 해방과 사회적 차별 철폐',
       date=None,question='조선 형평사가 추구한 사회적 목표는?'),
  '창립 대회·결성은 문화통치기로 유지했다. 1930년대까지 이어진 활동 일반 출처는 단체의 목표를 묻는 설명 카드로 분리하여 1920년대에만 제한하지 않는다.'),
 '8d9668f57502': (
  dict(act='설치',answer='대한민국 최규하 정부',date='1980',
       question='1980년 8월 초 국보위가 삼청 교육대를 처음 설치할 당시 재임 중이던 대통령의 정부는?'),
  ['6846003'],
  dict(keyword='삼청 교육대 불법 연행·순화교육',act=None,type='설명',type_sub=None,
       answer='대한민국 최규하 정부·대한민국 전두환 정부',date=None,
       question='1980년 8월부터 1981년 1월까지 삼청 교육대 불법 연행·순화교육이 진행된 기간에 걸친 정부를 모두 고르면?'),
  '국보위 주도의 설치는 1980년 8월 초, 전두환 대통령 취임은 같은 해 9월이다. 설치 당시 형식상 정부와 실제 주도 세력을 구별하고, 연행·교육 운영 기간은 두 정부에 걸친 복수 답으로 분리했다. 새 군정기 분류를 만들지 않았다.'),
}

def main():
 if OUTPUT.exists():raise RuntimeError('중복 적용 금지')
 audit=json.loads(AUDIT.read_text())
 audited={r['card_id']:r for r in audit['records']};records=[]
 backup=ROOT.parent/'backups'/('before-'+OUTPUT.stem.lower()+'.sqlite3')
 with store.locked(ROOT),store.connect(ROOT) as db:
  db.execute('begin immediate')
  if backup.exists():raise RuntimeError('백업 덮어쓰기 금지')
  src=sqlite3.connect(f'file:{store.path(ROOT)}?mode=ro',uri=True)
  dst=sqlite3.connect(backup);src.backup(dst);dst.close();src.close()
  total_sources=db.execute('select count(*) from card_sources').fetchone()[0]
  for cid,(parent_change,maps,child_change,finding) in SPLITS.items():
   old=dict(db.execute('select * from cards where card_id=?',(cid,)).fetchone())
   assert old==audited[cid]['after'],cid
   ss=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(cid,))]
   assert ss==audited[cid]['sources'],cid
   rows=[dict(r) for r in db.execute('select * from deck_rows where card_id=?',(cid,))]
   moved=[s for s in ss if s['map_id'] in maps];kept=[s for s in ss if s['map_id'] not in maps]
   assert len(moved)==len(maps) and kept
   child=dict(old);child.update(child_change)
   child['card_id']=hashlib.sha1((LABEL+'|'+cid+'|'+' '.join(sorted(maps))).encode()).hexdigest()[:12]
   parent=dict(old);parent.update(parent_change)
   for card,links in [(parent,kept),(child,moved)]:
    card['question_image']=card['question'];card['pool_status']='검토 필요'
    source_stats(card,links,len(ss))
   child['study_order']=None
   db.execute('update card_sources set card_id=? where card_id=? and map_id in ('+','.join('?' for _ in maps)+')',[child['card_id'],cid]+maps)
   rev=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
   childrev=dict(before=store.values(child),after=store.values(child),note='',history=[])
   put(db,parent,old,rev,finding,ss,operation=LABEL+'_split',label=LABEL+' 출처 분리 완료')
   put(db,child,dict(child),childrev,finding,ss,operation=LABEL+'_split',label=LABEL+' 출처 분리 완료')
   for row in rows:
    data=json.loads(row['row_json']);original_maps=set(data['매핑 ID'].split())
    for card,links,is_child in [(parent,kept,False),(child,moved,True)]:
     subset=original_maps & {s['map_id'] for s in links}
     if not subset:
      if not is_child:db.execute('delete from deck_rows where deck=? and position=?',(row['deck'],row['position']))
      continue
     item=dict(data);item.update(store.values(card));item['매핑 ID']=' '.join(sorted(subset))
     if is_child:
      item['고유넘버']='S'+card['card_id']
      pos=db.execute('select coalesce(max(position),-1)+1 from deck_rows where deck=?',(row['deck'],)).fetchone()[0]
      db.execute('insert into deck_rows values(?,?,?,?)',(row['deck'],pos,card['card_id'],store.dumps(item)))
     else:db.execute('update deck_rows set row_json=? where deck=? and position=?',(store.dumps(item),row['deck'],row['position']))
   for card in [parent,child]:
    links=[dict(s) for s in db.execute('select * from card_sources where card_id=?',(card['card_id'],))]
    records.append(dict(parent_id=cid,card_id=card['card_id'],after=card,sources=links,finding=finding))
  assert db.execute('select count(*) from card_sources').fetchone()[0]==total_sources
  for table in ['cards','card_answers','card_sources','distractors']:
   db.execute('insert or replace into meta values(?,?)',('count_'+table,str(db.execute('select count(*) from '+table).fetchone()[0])))
  db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
  db.commit();store.export_unlocked(ROOT)
 OUTPUT.write_text(json.dumps(dict(records=records),ensure_ascii=False,indent=2)+'\n')
 ledger_path=REPORT/'coverage_evidence_2026-10-08.json';ledger=json.loads(ledger_path.read_text())
 existing={r['card_id']:r for r in ledger['records']}
 text=f'# {LABEL} 출처 분리 완료 — 2026-10-08\n\n{len(SPLITS)}장을 {len(records)}장으로 분리했다. 출처 손실 없음. 부모의 중요도 합을 분배하여 보존했다. 기존 제외 카드·사용자 메모·원본 문제는 변경하지 않았다. 변경 카드의 오답 보기 재구성과 학습 순서 재계산은 하지 않았다.\n\n'
 for r in records:
  a=r['after'];sessions={f"{s['session']:02}" for s in r['sources']}
  existing[r['card_id']]=dict(card_id=r['card_id'],identity=[a[k] or '' for k in ['keyword','act','req','answer']],
   card_values={k:a[k] for k in ['keyword','act','type','type_sub','req','sub','answer','question','question_image','date','form','image_id']},
   map_ids=[s['map_id'] for s in r['sources']],raw_file_sha256={s:hashlib.sha256((ROOT/f'sources/original/{s}.json').read_bytes()).hexdigest() for s in sessions},
   report='../../../analysis/reports/'+OUTPUT.with_suffix('.md').name)
  text+=f"## {a['keyword']} {a['act'] or ''}\n\nID: `{r['card_id']}`\n\n{a['question']} → {a['answer']}\n\n출처: {', '.join(s['map_id'] for s in r['sources'])}\n\n{r['finding']}\n\n"
 ledger['records']=list(existing.values());ledger_path.write_text(json.dumps(ledger,ensure_ascii=False,indent=2)+'\n')
 OUTPUT.with_suffix('.md').write_text(text)
 print(json.dumps(store.check(ROOT),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
