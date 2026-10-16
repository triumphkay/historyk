"""Refresh candidate pools from current cards; semantic review is still required."""
import json,re,sqlite3,sys,time
from pathlib import Path
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'review-web'))
import proposal_store as ps
ROOT=Path(__file__).resolve().parents[1]
def norm(s):return re.sub(r'[\s·.,()\-]','',s or '')
from answer_parts import parts as _ap
# 2026-10-16: 이름 안의 '·' 를 쪼개지 않는다 (조·미 수호 통상 조약 등 8가지)
def parts(s): return _ap(s)
def toks(s):return [t for t in re.split(r'[\s·]+',s or '') if t]
def chain(a,b):
 """한쪽이 다른 쪽의 앞토막이면 같은 줄기의 굵기 차이다 (고려 / 고려 태조).
    낱말 경계로 보므로 고려 와 고구려, 신라 와 신라 법흥왕 은 걸리지 않는다."""
 x,y=toks(a),toks(b)
 if not x or not y or len(x)==len(y):return False
 short,long=(x,y) if len(x)<len(y) else (y,x)
 return long[:len(short)]==short
def run():
 at=time.strftime('%Y-%m-%dT%H:%M:%S');report=[]
 banned={norm(x['이름']) for x in json.loads((ROOT/'analysis/ban_options.json').read_text())}
 with ps.master.locked(ROOT):
  backup=ROOT/'canonical/proposal-backups/before-distractor-refresh-2026-10-14.sqlite3'
  if backup.exists():raise ValueError('Already run')
  with sqlite3.connect(f'file:{ps.master.path(ROOT)}?mode=ro',uri=True) as src:
   with sqlite3.connect(backup) as dst:src.backup(dst)
  with ps.master.connect(ROOT) as db:
   db.execute('begin immediate')
   allcards=[dict(r) for r in db.execute('select * from cards')]
   cards=[c for c in allcards if c['tier']=='필수' and not c['excluded']]
   groups=defaultdict(Counter);related=defaultdict(set)
   for c in allcards:
    if not c['excluded']:
     # Conservatively exclude answers associated with the same clue, even across requirements.
     key=norm(c['keyword']) if c['keyword']!='[사진]' else 'image:'+str(c['image_id'])
     related[key].update(norm(x) for x in parts(c['answer']))
   for c in cards:
    groups[c['req'],c['sub']].update(parts(c['answer']))
   for c in cards:
    cid=c['card_id'];old=[dict(r) for r in db.execute('select * from distractors where card_id=? order by rank',(cid,))]
    key=norm(c['keyword']) if c['keyword']!='[사진]' else 'image:'+str(c['image_id'])
    # 2026-10-16 고침: 단서 자신도 막는다. 전에는 '같은 단서에 딸린 정답' 만 막아서
    # '3.1 운동의 원인은?' 의 보기에 3.1 운동 이, '아관파천의 원인은?' 에 아관파천 이 들어갔다 (5장).
    answers=parts(c['answer']);deny=related[key]|{norm(c['answer']),norm(c['keyword'])}|banned
    candidates=[];seen=set();removed=[]
    def accept(option):
     # 2026-10-15 고침: 전에는 문자열이 겹치기만 하면 잘랐다. 그래서 '고구려' 때문에 '고려' 가,
     # 같은 단서의 '신라'(해당 국가) 때문에 '신라 법흥왕' 같은 기출 오답이 통째로 사라졌다
     # (기출 185 · 인접 56건). 이제 답 전체가 같을 때, 그리고 자기 정답과 굵기만 다를 때만 자른다.
     n=norm(option)
     if not n or n in seen or n in deny:return False
     if any(chain(option,a) for a in answers+[c['answer']]):return False
     seen.add(n);candidates.append(option);return True
    valid_shown={norm(x) for x in answers}|{norm(c['answer'])}
    for o in old:
     if norm(o['shown_answer']) not in valid_shown:removed.append(dict(option=o['option'],reason='정답 변경 전 선택지'));continue
     if norm(o['option']) in seen:continue
     if not accept(o['option']):removed.append(dict(option=o['option'],reason='정답·관련 답·금지어와 충돌'))
    for option,_ in sorted(groups[c['req'],c['sub']].items(),key=lambda x:(-x[1],x[0])):
     if len(candidates)>=8:break
     accept(option)
    candidates=candidates[:8]
    db.execute('delete from distractors where card_id=?',(cid,))
    # One identical pool per correct answer; every valid answer is excluded from that pool.
    for answer in answers:
     for rank,option in enumerate(candidates,1):db.execute('insert into distractors values(?,?,?,?,?)',(cid,answer,rank,option,'현재 카드 기반 후보 · 의미 검토 필요'))
    db.execute("update cards set pool_status='검토 필요' where card_id=?",(cid,))
    db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',(cid,at,ps.master.dumps(dict(operation='refresh_distractor_candidates',before=old,previous_pool_status=c['pool_status'],options=candidates,backup=str(backup)))))
    report.append(dict(card_id=cid,keyword=c['keyword'],answer=c['answer'],previous_count=len(old),options=candidates,removed=removed,status='candidate' if len(candidates)>=4 else 'insufficient'))
   db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
   db.execute('insert or replace into meta values(?,?)',('count_distractors',str(db.execute('select count(*) from distractors').fetchone()[0])))
  ps.master.export_unlocked(ROOT)
 summary=dict(total=len(report),previously_empty=sum(not r['previous_count'] for r in report),now_empty=sum(not r['options'] for r in report),under_four=sum(len(r['options'])<4 for r in report),removed=sum(len(r['removed']) for r in report))
 (ROOT/'analysis/reports/DISTRACTOR_CANDIDATES_2026-10-14.json').write_text(json.dumps(dict(summary=summary,records=report),ensure_ascii=False,indent=2))
 print(summary)
if __name__=='__main__':run()
