# C-3 보존 이관: 옛 카드(canonical/cards.sqlite3)의 손 지정 오답(지정·보충·손)·검토 상태·질문 문구·학습 제외를 새 카드(output/cards.json)에 짝짓는다.
# 짝짓기: ① 같은 대표 키워드·행위 + 정답이 겹침(상하위 포함) + 조건이 맞음(relation-map.md: 관련 쪽은 관련·주체·대상)
#         ② ①이 없으면 같은 출제 자리(회차·문항·지문/선택지) + 정답이 겹치는 새 카드
# 결과: analysis/c3-carry.json (새 card_id → 옛 카드에서 가져온 값) · 보고 analysis/_scratch/C-run/c3-report.txt
import sqlite3,json,re,os,sys,collections
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
SPLIT=AC.split
REL={}
for l in open('analysis/relation-map.md',encoding='utf-8'):
    m=re.match(r'\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*\d+\s*\|\s*`(\S+)`',l)
    if m: REL[(m.group(1),m.group(2))]=m.group(3)
GROUP={'관련':{'관련','주체','대상'},'시기':{'시기'},'영향':{'영향'},'배경':{'배경'},'상대':{'상대'}}
DATE=re.compile(r'\s*(-?\d{1,4})년.*$')
TT=json.load(open('hardcodes/timetable.json',encoding='utf-8'))
UP={}
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']
        for s in (g.get('sub') or []): UP[s['name'] if isinstance(s,dict) else s]={X}
        for per in (g.get('period') or []):
            A=per.get('age','')
            if A: UP[f'{X} {A}']={X}
            for k in per.get('list',[]): UP[f"{X} {k['name']}"]=({f'{X} {A}'} if A else set())|{X}
TIMEV=set()
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']
        if X in ('일제강점기','미군정기') or ep.get('epic')=='선사시대': TIMEV.add(X)
        for per in (g.get('period') or []):
            if per.get('age'): TIMEV.add(f"{X} {per['age']}")
            for k in per.get('list',[]): TIMEV.add(f"{X} {k['name']}")
def kin(a,b): return a==b or a in UP.get(b,()) or b in UP.get(a,())
new=json.load(open('output/cards.json',encoding='utf-8'))['cards']
byrep=collections.defaultdict(list); bypos=collections.defaultdict(list)
for c in new:
    byrep[c['keyword']].append(c)
    for s in c['sources']:
        bypos[(s['exam'],s['no'],0 if s['place']=='지문' else int(s['place'][3:]))].append(c)
db=sqlite3.connect('canonical/cards.sqlite3'); db.row_factory=sqlite3.Row
src=collections.defaultdict(list); hints=collections.defaultdict(set)
for r in db.execute('select card_id,session,qnum,slot,hint from card_sources'):
    src[r['card_id']].append((r['session'],r['qnum'],r['slot']))
    if r['hint']: hints[r['card_id']].add(r['hint'])
STOP={'조선','고려','신라','백제','고구려','발해','대한민국','대한제국','일제강점기','정부','1차','2차','3차','4차','5차','설치','설립','시행','실시','제정','반포','조직','결성','사건','운동','전투','개혁'}
def toks(t): return {w for w in re.split(r'[\s,·:\[\]()>/\-]+',t) if len(w)>=2 and w not in STOP}
def same_text(o,c,strict=False):   # 같은 자리로 짝지을 때: 옛 키워드·힌트가 새 카드의 키워드와 낱말을 나누거나, 한 줄짜리 실제 문구에 들어 있어야 한다 (지문 한 칸에 줄이 여럿, 한 줄에 키워드가 여럿이라)
    olds=[o['keyword']]+list(hints.get(o['card_id'],()))
    nk=(c['keyword']+' '+(c['act'] or '')).strip()
    if not strict and toks(' '.join(olds))&toks(nk): return True
    N=nk.replace(' ','')
    for x in olds:
        X=x.replace(' ','')
        if len(X)>=2 and (X in N or N in X): return True
        if len(X)>=2 and any(X in e.replace(' ','') for e in c['front_b'] if ', ' not in e): return True
    return False
dist=collections.defaultdict(list)
for r in db.execute("select card_id,shown_answer,rank,option,source from distractors where source in ('지정','보충','손') order by card_id,shown_answer,rank"):
    dist[r['card_id']].append(dict(answer=r['shown_answer'],option=r['option'],source=r['source']))
rev={r['card_id']:json.loads(r['payload']) for r in db.execute('select card_id,payload from reviews')}
carry=collections.defaultdict(lambda: dict(old=[]))
stat=collections.Counter(); unmatched=[]; multi=[]; photo=[]; changed=[]
for o in db.execute('select * from cards'):
    kw=o['keyword']; rep,act=SPLIT.get(kw,(kw,''))
    if o['act']: act=o['act']
    ans=[DATE.sub('',a).strip() for a in (o['answer'] or '').split(', ') if a.strip()]
    ans=[SPLIT.get(a,(a,))[0] for a in ans]
    cond=REL.get((o['req'],o['sub'] or '-'),None)
    ok=set(GROUP.get(cond,set()))
    if ok&{'관련','주체'} and any(a in TIMEV for a in ans): ok.add('시기')   # 왕·정부·시대 정답은 시기로 통일 (K 11-13)
    def hit(c): return any(kin(a,n['name']) for a in ans for n in c['answers'])
    cand=[c for c in byrep.get(rep,[]) if hit(c) and (c['cond'] in ok or not ok)]
    if len(cand)>1:
        same=[c for c in cand if c['act']==act]
        if same: cand=same
    how='키워드'
    if not cand:
        pos=set(src.get(o['card_id'],[]))
        cand=list({c['card_id']:c for p in pos for c in bypos.get(p,[]) if hit(c) and (c['cond'] in ok or not ok) and same_text(o,c)}.values())
        how='자리'
        if len(cand)>1:
            same=[c for c in cand if c['act']==act or c['keyword'] in kw or kw in c['keyword']]
            if same: cand=same
    if not cand and o['keyword']=='[사진]':
        stat['사진 카드 — 3형(F)에서'] +=1; photo.append(o); continue
    if not cand:   # ③ 같은 자리에 조건이 맞는 새 카드가 하나뿐이면 (K 가 정답·키워드를 고친 경우)
        pos=set(src.get(o['card_id'],[]))
        c3=list({c['card_id']:c for p in pos for c in bypos.get(p,[]) if (c['cond'] in ok or not ok) and same_text(o,c,strict=True)}.values())
        if len(c3)==1: cand=c3; how='자리(정답·키워드 바뀜)'
    if not cand:
        stat['못 짝지음']+=1; unmatched.append(o); continue
    if len(cand)>1: multi.append((o,cand)); stat['여러 카드에 짝']+=1
    else: stat[f'짝 ({how})']+=1
    if how.startswith('자리(') and dist.get(o['card_id']): changed.append((o,cand))
    r=rev.get(o['card_id'],{})
    entry=dict(old_card=o['card_id'],old_keyword=kw,old_cond=f"{o['req']}/{o['sub']}",old_answer=o['answer'],match=how,
        question=o['question'],question_image=o['question_image'],review_status=r.get('status'),review_note=r.get('note') or '',
        excluded=o['excluded'],tier=o['tier'],pool_status=o['pool_status'],hand_distractors=dist.get(o['card_id'],[]))
    for c in cand: carry[c['card_id']]['old'].append(entry)
# 손 지정 오답이 들어간 옛 카드 중 못 짝지은 것
lost=[o for o in unmatched if dist.get(o['card_id'])]
json.dump(dict(built=__import__('datetime').date.today().isoformat(),note='C-3: 새 card_id → 옛 카드 값 (D 단계에서 읽는다)',count=len(carry),cards=dict(carry)),
          open('analysis/c3-carry.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
os.makedirs('analysis/_scratch/C-run',exist_ok=True)
L=[f"옛 카드 {sum(stat.values())} → {dict(stat)}",f"짝지어진 새 카드 {len(carry)} / {len(new)}",
   f"손 지정 오답(지정·보충·손) 있는 옛 카드 {len(dist)} → 못 짝지음 {len(lost)}",
   f"검토 상태 '확인 완료' 인데 못 짝지음 {sum(1 for o in unmatched if rev.get(o['card_id'],{}).get('status')=='확인 완료')}",'',
   '[손 지정 오답이 있는데 못 짝지은 옛 카드]']+[f"  {o['keyword']} | {o['req']}/{o['sub']} | {o['answer']} | 오답 {[d['option'] for d in dist[o['card_id']]]}" for o in lost]
L+=['','[정답·키워드가 바뀐 자리로 짝지었는데 손 지정 오답이 있는 것 — 오답이 지금 정답과 맞는지 D 에서 본다]']+[f"  {o['keyword']} ({o['answer']}) → {cs[0]['front_a']}/{cs[0]['cond']}/{','.join(a['name'] for a in cs[0]['answers'])} | 오답 {[d['option'] for d in dist[o['card_id']]][:6]}" for o,cs in changed]
L+=['','[여러 새 카드에 짝지어진 옛 카드] (값은 모두에 붙였다)']+[f"  {o['keyword']} → {[c['front_a']+'/'+c['cond']+'/'+','.join(a['name'] for a in c['answers']) for c in cs]}" for o,cs in multi[:80]]
L+=['','[못 짝지은 옛 카드 전체] 키워드 | 조건 | 정답 | 검토 상태']+[f"  {o['keyword']} | {o['req']}/{o['sub']} | {o['answer']} | {rev.get(o['card_id'],{}).get('status')}" for o in unmatched]
open('analysis/_scratch/C-run/c3-report.txt','w',encoding='utf-8').write('\n'.join(L)+'\n')
print('\n'.join(L[:5]))
