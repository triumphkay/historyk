# D-10 앱 DB (PROJECT.md 8장 D-10). json 에서 세운 카드 → output/historyk.db (SQLite 한 파일)
#  읽는 것: output/cards.json · image_cards.json · distractors.json · questions.json · hardcodes/keyword-groups.json
#           · hardcodes/timetable.json · hardcodes/categories.json · hardcodes/question-names.json · sources/handchecked/*.json
#  옛 DB(canonical/cards.sqlite3 에서 내보낸 것)는 지우지 않고 backups/before-D10-<날짜>/ 로 옮긴다.
#  표 설명은 각 CREATE 문의 주석과 meta 표에 있다. 보고: analysis/_scratch/db-report.txt
import json,glob,re,os,sys,sqlite3,shutil,datetime,collections,tempfile
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import assign_cond as AC
os.chdir(AC.ROOT)
L=lambda p:json.load(open(p,encoding='utf-8'))
CJ=L('output/cards.json'); cards=CJ['cards']; icards=L('output/image_cards.json')['cards']
DIS=L('output/distractors.json')['cards']; QS=L('output/questions.json')['cards']
KG=L('hardcodes/keyword-groups.json'); TT=L('hardcodes/timetable.json'); QN=L('hardcodes/question-names.json')
today=datetime.date.today().isoformat()
TMP=os.path.join(tempfile.mkdtemp(prefix='historyk-db-'),'historyk.db')   # 작업 폴더 밖에서 만든 뒤 복사한다 (SQLite 임시 파일 때문)
db=sqlite3.connect(TMP); x=db.execute
J=lambda v:json.dumps(v,ensure_ascii=False)
db.executescript("""
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE cards (                 -- 학습 카드 한 장 = 질문 하나 (복수 정답 카드는 정답을 모두 고르는 문제 하나, 5.1)
  card_id TEXT PRIMARY KEY,          -- 글: sha1(대표|행위|조건|분류) 앞 12 · 이미지: sha1(img|이름|물음)
  kind TEXT,                         -- 글 / 이미지
  form TEXT,                         -- 1형(대상 추론) / 2형(시기) / 3형(이미지)
  keyword TEXT, act TEXT,            -- 대표 키워드·행위 (이미지 카드는 이미지 이름, 행위 없음)
  front_a TEXT,                      -- 앞면 A = 제시 키워드 (이미지 카드는 NULL — 그림을 보인다)
  cond TEXT,                         -- 조건 8종 (이미지: 이름·국가·시대·인물)
  ask TEXT,                          -- 문구를 고른 원래 조건 (2형의 주체·관련·시기)
  category TEXT,                     -- 정답 분류 (2형은 NULL)
  image_order INTEGER,               -- 이미지 카드: 이름(1) 다음에 국가·시대·인물(2)
  text_card TEXT,                    -- 이미지 카드가 정답을 가져온 글 카드
  excluded TEXT,                     -- 학습 제외 사유 (NULL 이면 학습 대상). 제외 카드도 오답 보기로는 쓴다
  no_quiz TEXT,                      -- 출제하지 않는 사유 (정답 분류 고유키워드)
  importance REAL,                   -- 중요도 (가중치)
  exam_count INTEGER, slot_count INTEGER,
  multi INTEGER);                   -- 1 = 복수 정답 카드: 보기 5개에 정답 모두, 모두 골라야 맞음. 오답(distractors)은 모든 정답 줄에 같은 것, 검토 사유는 첫 정답 줄에만 (PROJECT.md 5.1, K 11-17)
CREATE TABLE card_front_b (card_id TEXT, ord INTEGER, text TEXT, PRIMARY KEY (card_id, ord));   -- 앞면 B = 실제 문구
CREATE TABLE card_answers (          -- 카드의 정답 (복수 정답이면 여러 줄)
  card_id TEXT, ord INTEGER, answer TEXT,
  display TEXT,                      -- 보이는 값 (합친 값 `조선 후기 숙종`)
  question TEXT, question_source TEXT,   -- 질문 문구와 출처 (옛 문구 / 생성 / 생성 (기준 나라) / 생성 (이미지))
  asked INTEGER,                     -- 1 문제로 낸다 / 0 내지 않는다 (양쪽 당사자 카드의 적게 나온 쪽 — 답 확인에 덧붙인다, D-11)
  year_only INTEGER,                 -- 1 = 연도만 묻는다 (K 12-02): year_questions 의 연도 문제만 내고 question(왕·시기 질문)은 내지 않는다 — 정답은 답 확인에 보인다
  dates TEXT,                        -- JSON 배열 (연도를 묻는 줄의 날짜)
  sources TEXT,                      -- JSON 배열 `회차-번호`
  review_key TEXT,                   -- K 판정 키 (hardcodes/review-decisions.json). `제시|조건|정답`, 이미지 `img|그림|묻는 것|정답` — 분류가 바뀌어 card_id 가 바뀌어도 그대로 (K 11-17)
  PRIMARY KEY (card_id, answer));
CREATE TABLE card_accept (card_id TEXT, answer TEXT, accept TEXT, PRIMARY KEY (card_id, answer, accept));   -- 채점에서 정답으로 받는 값
CREATE TABLE card_exclude_options (card_id TEXT, name TEXT, PRIMARY KEY (card_id, name));   -- 오답에 내면 안 되는 이름 (같은 제시 키워드의 다른 카드 정답)
CREATE TABLE card_sources (          -- 카드가 나온 자리
  card_id TEXT, exam INTEGER, no INTEGER, place TEXT, line INTEGER, step INTEGER,
  side TEXT, score INTEGER, how TEXT);
CREATE TABLE card_images (card_id TEXT, file TEXT, PRIMARY KEY (card_id, file));   -- sources/images/ 의 파일
CREATE TABLE distractors (           -- 오답 보기 (D-7). rank 순서대로 앞의 4개를 기본으로 쓴다
  card_id TEXT, answer TEXT, rank INTEGER, option TEXT, display TEXT,
  source TEXT,                       -- 기출 / 손 지정 / 보충 / 분류 / 상위 분류 / 인접 / 선사 / K 지정(검토 판정)
  PRIMARY KEY (card_id, answer, rank));
CREATE TABLE year_questions (card_id TEXT, answer TEXT, question TEXT, date TEXT, display TEXT, PRIMARY KEY (card_id, answer));   -- 연도 문제 (json 줄 끝에 날짜가 있는 정답만). 그 정답은 이 문제만 낸다 (card_answers.year_only, K 12-02)
CREATE TABLE year_options (card_id TEXT, answer TEXT, rank INTEGER, date TEXT, display TEXT, source TEXT, PRIMARY KEY (card_id, answer, rank));   -- 연도를 물을 때의 오답 연도 (기출 연도 / 연도 자동)
CREATE TABLE review (card_id TEXT, answer TEXT, reason TEXT, status TEXT, note TEXT, priority INTEGER);   -- priority: 1 K 가 직접 확인(모자람·의심) / 2 AI 가 채운 오답·모호한 기출 (K 11-17) —   -- K 검토(D-8) 대상. status: 대기 / 점검 / 확인 / 수정 — 확인·수정한 정답도 판정 전 사유와 우선순위로 남는다 (11-17). 판정 내용은 hardcodes/review-decisions.json
CREATE TABLE exam_questions (exam INTEGER, no INTEGER, form TEXT, score INTEGER, type TEXT, req TEXT,
  question TEXT, passage TEXT, options TEXT, answer INTEGER, actual_answer TEXT, timeline TEXT, statements TEXT,   -- 배열은 JSON
  PRIMARY KEY (exam, no));
CREATE TABLE range_questions (exam INTEGER, no INTEGER, kind TEXT, PRIMARY KEY (exam, no));   -- 2형 유형 2 (연표 · 사이 · 이후·이전) — 문항 그대로 낸다
CREATE TABLE order_questions (exam INTEGER, no INTEGER, answer INTEGER, items TEXT, PRIMARY KEY (exam, no));   -- 2형 유형 3 문항 묶음 (순서형식 문항 그대로)
CREATE TABLE flow_groups (flow_id INTEGER PRIMARY KEY, topic TEXT, sequence TEXT, evidence TEXT, draft INTEGER);   -- 2형 유형 3 흐름 묶음. draft=1 이면 주제가 (제안)
CREATE TABLE flow_steps (flow_id INTEGER, ord INTEGER, keyword TEXT, aliases TEXT, date TEXT, date_source TEXT, exams TEXT, PRIMARY KEY (flow_id, ord));
CREATE TABLE timevalues (name TEXT, kind TEXT, top TEXT, age TEXT, date_from TEXT, date_to TEXT, ord INTEGER, PRIMARY KEY (name, date_from));   -- 시대값 (timetable.json). kind: PRE / TOP / AGE / RULER. 같은 이름의 여러 임기(이승만 정부 3번 등)는 임기마다 한 줄 (K 11-18)
CREATE TABLE categories (path TEXT PRIMARY KEY, noun TEXT);   -- 분류 트리와 질문에 쓰는 이름
CREATE TABLE crosscheck (review_key TEXT PRIMARY KEY, rank INTEGER, who TEXT, astra TEXT, claude TEXT, qids TEXT);   -- 교차 검증 (analysis/crosscheck/triage.json, K 11-18). rank 1 큰 문제 / 2 한쪽이라도 문제를 적음 / 3 astra·Claude 모두 문제 없음 — 검토 웹 `후순위` 빠른 확인. who: astra / Claude / 둘 다
""")
# 카드
R=collections.Counter()
def put_answers(cid,answers):
    for i,a in enumerate(answers):
        q=QS.get(cid,{}).get(a['name'],{})
        x('INSERT INTO card_answers VALUES (?,?,?,?,?,?,?,?,?,?,?)',(cid,i+1,a['name'],a.get('display',a['name']),q.get('question'),q.get('source'),1 if q.get('asked',True) else 0,1 if q.get('year_only') else 0,J(a.get('dates',[])),J(a.get('sources',[])),a.get('review_key')))
        for v in a.get('accept',[a['name']]): x('INSERT OR IGNORE INTO card_accept VALUES (?,?,?)',(cid,a['name'],v))
        d=DIS.get(cid,{}).get('answers',{}).get(a['name'],{})
        for r,o in enumerate(d.get('options',[])): x('INSERT INTO distractors VALUES (?,?,?,?,?,?)',(cid,a['name'],r+1,o['name'],o['display'],o['source'])); R['오답']+=1
        for r,o in enumerate(d.get('year_options',[])): x('INSERT INTO year_options VALUES (?,?,?,?,?,?)',(cid,a['name'],r+1,o['date'],o['display'],o['source']))
        if q.get('year'): x('INSERT INTO year_questions VALUES (?,?,?,?,?)',(cid,a['name'],q['year']['question'],q['year']['date'],q['year']['display']))
        for w in d.get('review_all',d.get('review',[])): x('INSERT INTO review VALUES (?,?,?,?,?,?)',(cid,a['name'],w,d.get('decision') or '대기',d.get('note') or None,d.get('priority'))); R['검토']+=1   # 확인·수정한 정답도 판정 전 사유로 남는다 (status 확인·수정, 11-17)
for c in cards:
    x('INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(c['card_id'],'글',c['form'],c['keyword'],c['act'] or None,c['front_a'],c['cond'],c['ask'],c['category'],None,None,
        c['excluded'] or None,c['no_quiz'] or None,c['importance'],c['exam_count'],c['slot_count'],1 if c.get('multi') else 0))
    for i,t in enumerate(c['front_b']): x('INSERT INTO card_front_b VALUES (?,?,?)',(c['card_id'],i+1,t))
    for n in c['exclude_options']: x('INSERT OR IGNORE INTO card_exclude_options VALUES (?,?)',(c['card_id'],n))
    for s in c['sources']: x('INSERT INTO card_sources VALUES (?,?,?,?,?,?,?,?,?)',(c['card_id'],s['exam'],s['no'],s['place'],s['line'],s['step'],s['side'],s['score'],s['how']))
    put_answers(c['card_id'],c['answers'])
for c in icards:
    x('INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(c['card_id'],'이미지','3형',c['image'],None,None,c['ask'],c['ask'],c['category'],c['order'],c.get('text_card'),
        c['excluded'] or None,None,c['importance'],len({s['exam'] for s in c['sources']}),len(c['sources']),0))
    for f in c['files']: x('INSERT OR IGNORE INTO card_images VALUES (?,?)',(c['card_id'],f))
    for s in c['sources']: x('INSERT INTO card_sources VALUES (?,?,?,?,?,?,?,?,?)',(c['card_id'],s['exam'],s['no'],f"선택지{s['option']}",s['option'],1,s['side'],s['score'],'이미지'))
    put_answers(c['card_id'],[dict(name=n,accept=c.get('accept',[n]),review_key=c.get('review_keys',{}).get(n)) for n in c['answers']])
# 문항
for f in sorted(glob.glob('sources/handchecked/*.json')):
    rd=int(re.search(r'(\d+)\.json$',f).group(1))
    for q in L(f):
        if not q.get('type') or q.get('type')=='수집 제외': continue  # type 없음 = 분석 전 골조 (K 11-20)
        x('INSERT INTO exam_questions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)',(rd,q['number'],q['form'],q.get('score'),q.get('type'),q.get('req'),q['question'],J(q['passage']),J(q['options']),q.get('answer'),
            J(q.get('actual-answer')) if q.get('actual-answer') else None,J(q.get('timeline')) if q.get('timeline') else None,J(q.get('statements')) if q.get('statements') else None))
        t=q['question']
        kind='연표' if q['form']=='연표형식' else '사이' if '사이' in t else '이후·이전' if re.search('이후|이전',t) else None
        if kind: x('INSERT INTO range_questions VALUES (?,?,?)',(rd,q['number'],kind)); R['유형 2']+=1
for g in KG['문항 묶음']:
    e,n=map(int,g['문항'].split('-')); x('INSERT INTO order_questions VALUES (?,?,?,?)',(e,n,g.get('정답'),J(g['항목'])))
for i,g in enumerate(KG['흐름 묶음']):
    x('INSERT INTO flow_groups VALUES (?,?,?,?,?)',(i+1,g['주제'].replace('(제안) ',''),g.get('키워드 순서'),J(g.get('근거 문항',[])),1 if g['주제'].startswith('(제안)') else 0))
    for j,s in enumerate(g['단계']): x('INSERT INTO flow_steps VALUES (?,?,?,?,?,?,?)',(i+1,j+1,s['키워드'],J(s.get('같은 표기',[])),s.get('날짜'),s.get('날짜 출처'),J(s.get('나온 문항',[]))))
# 시대값·분류
o=0
for ep in TT:
    for g in ep.get('group',[]):
        X=g['item']; o+=1
        if ep.get('epic')=='선사시대': x('INSERT INTO timevalues VALUES (?,?,?,?,?,?,?)',(X,'PRE',None,None,None,None,o)); continue
        x('INSERT OR IGNORE INTO timevalues VALUES (?,?,?,?,?,?,?)',(X,'TOP',X,None,g.get('from') or (g.get('period') or [{}])[0].get('from'),g.get('to') or (g.get('period') or [{}])[-1].get('to'),o))
        for s in (g.get('sub') or []):
            o+=1; nm=s['name'] if isinstance(s,dict) else s
            x('INSERT OR IGNORE INTO timevalues VALUES (?,?,?,?,?,?,?)',(nm,'TOP',X,None,s.get('from') if isinstance(s,dict) else None,s.get('to') if isinstance(s,dict) else None,o))
        for per in (g.get('period') or []):
            A=per.get('age','')
            if A: o+=1; x('INSERT OR IGNORE INTO timevalues VALUES (?,?,?,?,?,?,?)',(f'{X} {A}','AGE',X,f'{X} {A}',per.get('from'),per.get('to'),o))
            for k in per.get('list',[]):
                o+=1; x('INSERT OR IGNORE INTO timevalues VALUES (?,?,?,?,?,?,?)',(f"{X} {k['name']}",'RULER',X,f'{X} {A}' if A else None,k.get('from'),k.get('to'),o))
def walk(node,path):
    if isinstance(node,str): p=' > '.join(path+[node]); x('INSERT OR IGNORE INTO categories VALUES (?,?)',(p,QN['분류'].get(p))); return
    for k,v in node.items():
        p=' > '.join(path+[k]); x('INSERT OR IGNORE INTO categories VALUES (?,?)',(p,QN['분류'].get(p)))
        for ch in v: walk(ch,path+[k])
for top,v in L('hardcodes/categories.json')['트리'].items(): walk(v,[])
if os.path.exists('analysis/crosscheck/triage.json'):
    for k,e in L('analysis/crosscheck/triage.json')['카드'].items(): x('INSERT INTO crosscheck VALUES (?,?,?,?,?,?)',(k,e['순위'],e['누가'] or None,e.get('astra'),e.get('Claude'),','.join(e['문항'])))
M=dict(built=today,source='json(sources/handchecked) → build_cards · build_image_cards · build_distractors · build_questions → build_app_db',
  cards_text=len(cards),cards_image=len(icards),note='K 검토 전 초안: 오답(review 표) · 질문 문구(생성분) · 흐름 묶음 주제(draft) · question-names.json')
for k,v in M.items(): x('INSERT INTO meta VALUES (?,?)',(k,str(v)))
db.commit()
# 검사
chk=[]
for q,msg in [("SELECT count(*) FROM cards c WHERE NOT EXISTS (SELECT 1 FROM card_answers a WHERE a.card_id=c.card_id)",'정답 없는 카드'),
              ("SELECT count(*) FROM card_answers WHERE question IS NULL",'질문 없는 정답'),
              ("SELECT count(*) FROM card_answers a WHERE (SELECT count(*) FROM distractors d WHERE d.card_id=a.card_id AND d.answer=a.answer)<3",'오답 3개 미만 정답'),
              ("SELECT count(*) FROM crosscheck k WHERE NOT EXISTS (SELECT 1 FROM card_answers a WHERE a.review_key=k.review_key)",'교차 검증 짝 없음')]:
    chk.append(f"{msg} {db.execute(q).fetchone()[0]}")
tabs={t:db.execute(f'SELECT count(*) FROM "{t}"').fetchone()[0] for (t,) in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
db.close()
OUT='output/historyk.db'
def old_schema(p):   # 옛 DB(canonical 에서 내보낸 것)만 옮겨 둔다. 이 스크립트가 만든 DB 는 그 자리에 덮어쓴다
    try: return bool(sqlite3.connect(p).execute("SELECT 1 FROM sqlite_master WHERE name='requirements'").fetchone())
    except Exception: return False
if os.path.exists(OUT) and old_schema(OUT):
    bk=f'../backups/before-D10-{today}'; os.makedirs(bk,exist_ok=True)
    dst=os.path.join(bk,'historyk.db')
    if not os.path.exists(dst): shutil.move(OUT,dst)
    else: shutil.move(OUT,os.path.join(bk,f'historyk-{datetime.datetime.now():%H%M%S}.db'))
shutil.copyfile(TMP,OUT)
lines=[f"historyk.db {today}: "+' · '.join(f'{k} {v}' for k,v in tabs.items())]+chk
open('analysis/_scratch/db-report.txt','w',encoding='utf-8').write('\n'.join(lines)+'\n'); print('\n'.join(lines))
