"""Card master. SQLite transactions own edits; CSV and application DB are exports.
Existing IDs become permanent IDs. Legacy analysis never writes this store.
"""
import argparse, csv, hashlib, io, json, os, sqlite3, tempfile, time
from pathlib import Path
from contextlib import contextmanager
import fcntl
import sys as _sys; _sys.path.insert(0, str(Path(__file__).resolve().parent))
from answer_parts import parts as _answer_parts

ROOT = Path(__file__).resolve().parents[1]
NAME = 'canonical/cards.sqlite3'
FIELDS = ['키워드','행위','타입','요구조건','세부','정답','연월일']
COLS = {'키워드':'keyword','행위':'act','요구조건':'req','세부':'sub','정답':'answer','연월일':'date'}

STATUSES = ['미검토','확인 완료','재검토','보류']   # 재검토 = 수정 필요 · 보류 = 판단 미룸
def dumps(v): return json.dumps(v,ensure_ascii=False)
def path(root): return Path(root)/NAME
def enabled(root): return path(root).exists()
@contextmanager
def connect(root):
    db=sqlite3.connect(path(root),timeout=30);db.row_factory=sqlite3.Row
    try:
        with db: yield db
    finally: db.close()

def values(c):
    return {'키워드':c['keyword'],'행위':c['act'] or '', '타입':'>'.join(filter(None,[c['type'],c['type_sub']])),
            '요구조건':c['req'],'세부':c['sub'] or '-','정답':c['answer'],'연월일':c['date'] or ''}
def ident(v): return tuple(v[k] for k in ['키워드','행위','요구조건','정답'])
def revision(root):
    with connect(root) as db:return db.execute("select value from master_meta where key='revision'").fetchone()[0]

@contextmanager
def locked(root):
    p=Path(root)/'canonical/.write.lock';p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)

def raw_questions(root):
    # One editable raw source. Preserve all original fields in the snapshot.
    keys=['number','score','question','passage-origin','statements','timeline','options','answer','actual-answer']
    out={}
    for p in sorted((Path(root)/'sources/handchecked').glob('[0-9]*.json')):
        for q in json.loads(p.read_text()):out[(int(p.stem),q['number'])]={k:q[k] for k in keys if k in q and q[k] not in (None,'',[],{})}
    if not out:raise ValueError('문제 원문 handchecked가 없습니다. 변경 검사를 중단합니다.')
    return out

def migrate(root):
    root=Path(root);p=path(root);p.parent.mkdir(parents=True,exist_ok=True)
    with locked(root):
        if p.exists():raise ValueError('최종본이 이미 있습니다. 덮어쓰지 않습니다.')
        if (root/'analysis/review_pending.json').exists():raise ValueError('기존 저장 복구를 먼저 완료하세요.')
        tmp=p.with_suffix('.migrating');tmp.unlink(missing_ok=True)
        src=sqlite3.connect(f'file:{root}/output/historyk.db?mode=ro',uri=True);db=sqlite3.connect(tmp);db.row_factory=sqlite3.Row
        src.backup(db);src.close()
        db.executescript('''
        CREATE TABLE master_meta(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE reviews(card_id TEXT PRIMARY KEY,payload TEXT NOT NULL);
        CREATE TABLE legacy_assets(path TEXT PRIMARY KEY,content BLOB NOT NULL);
        CREATE TABLE deck_rows(deck TEXT,position INTEGER,card_id TEXT,row_json TEXT,PRIMARY KEY(deck,position));
        CREATE TABLE raw_questions(session INTEGER,qnum INTEGER,payload TEXT,PRIMARY KEY(session,qnum));
        CREATE TABLE edit_events(id INTEGER PRIMARY KEY,card_id TEXT,at TEXT,payload TEXT);
        CREATE UNIQUE INDEX master_identity ON cards(keyword,ifnull(act,''),req,answer);
        ''')
        cards={ident(values(dict(c))):dict(c) for c in db.execute('select * from cards')}
        for f in sorted((root/'analysis').glob('*.json')):
            db.execute('insert into legacy_assets values (?,?)',(str(f.relative_to(root)),f.read_bytes()))
        store=json.loads((root/'analysis/review_edits.json').read_text())
        edits={ident(dict(v['after'], **({} if '행위' in v['after'] else {'행위':''}))):v for v in store['entries'].values()}
        for k,c in cards.items():
            v=values(c);e=edits.get(k,{'before':v,'after':v,'status':'미검토','note':'','maps':[],'history':[]})
            db.execute('insert into reviews values (?,?)',(c['card_id'],dumps(e)))
        for name in ['all.csv','all_wrong.csv']:
            p0=root/'sources/original'/name
            with p0.open(encoding='utf-8-sig',newline='') as f:
                reader=csv.DictReader(f); rows=list(reader)
            db.execute('insert into master_meta values (?,?)',('header:'+name,dumps(reader.fieldnames)))
            db.execute('insert into legacy_assets values (?,?)',(str(p0.relative_to(root)),p0.read_bytes()))
            for n,r in enumerate(rows):
                c=cards[ident(r)];cid=c['card_id'];r['연월일']=c['date'] or '';db.execute('insert into deck_rows values (?,?,?,?)',(name,n,cid,dumps(r)))
        raws=raw_questions(root)
        for s in range(57,78):
            expected=json.loads((root/f'sources/original/{s}.json').read_text())
            assert expected==[q for (ss,n),q in raws.items() if ss==s],f'원문 불일치 {s}'
        for (s,n),q in raws.items():db.execute('insert into raw_questions values (?,?,?)',(s,n,dumps(q)))
        db.executemany('insert into master_meta values (?,?)',[('revision','1'),('created_at',time.strftime('%Y-%m-%dT%H:%M:%S')),('format','1')])
        db.commit();assert db.execute('pragma integrity_check').fetchone()[0]=='ok';db.close();os.replace(tmp,p)
    return check(root)

def source_changes(root):
    now=raw_questions(root)
    with connect(root) as db:
        before={(r['session'],r['qnum']):json.loads(r['payload']) for r in db.execute('select * from raw_questions')}
        changed=[k for k in sorted(before.keys()|now.keys()) if before.get(k)!=now.get(k)]
        return [{'session':s,'qnum':q,'cards':[r[0] for r in db.execute('select card_id from card_sources where session=? and qnum=?',(s,q))],
                 'kind':'added' if (s,q) not in before else 'removed' if (s,q) not in now else 'changed'} for s,q in changed]

def read_store(root):
    with connect(root) as db:return {'version':2,'entries':{r['card_id']:json.loads(r['payload']) for r in db.execute('select * from reviews')}}

def export_unlocked(root):
    root=Path(root)
    with tempfile.TemporaryDirectory(prefix='historyk-export-') as t,connect(root) as db:
        t=Path(t); out=sqlite3.connect(t/'historyk.db');db.backup(out)
        # Only application tables go to the generated DB. Reviews remain in master.
        for table in ['reviews','legacy_assets','deck_rows','raw_questions','edit_events','master_meta']:out.execute('drop table '+table)
        out.commit();out.close()
        for name in ['all.csv','all_wrong.csv']:
            header=json.loads(db.execute('select value from master_meta where key=?',('header:'+name,)).fetchone()[0])
            with (t/name).open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.DictWriter(f,fieldnames=header);w.writeheader()
                w.writerows(json.loads(r[0]) for r in db.execute('select row_json from deck_rows where deck=? order by position',(name,)))
        # A failed export is recoverable: canonical transaction is authoritative; rerun export.
        for name,target in [('all.csv',root/'sources/original/all.csv'),('all_wrong.csv',root/'sources/original/all_wrong.csv'),('historyk.db',root/'output/historyk.db')]:
            target.parent.mkdir(parents=True,exist_ok=True)
            temp=target.with_suffix(target.suffix+'.master-tmp');temp.write_bytes((t/name).read_bytes());os.replace(temp,target)
        (root/'canonical/exported_revision.txt').write_text(db.execute("select value from master_meta where key='revision'").fetchone()[0])

def export(root):
    with locked(root):export_unlocked(root)

def check(root):
    with connect(root) as db:
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
        for table in ['card_answers','card_sources','distractors','reviews','deck_rows']:
            assert not db.execute(f'select 1 from {table} t left join cards c using(card_id) where c.card_id is null limit 1').fetchone(),table
        assert db.execute('select count(*) from reviews').fetchone()[0]==db.execute('select count(*) from cards').fetchone()[0]
        cards={c['card_id']:dict(c) for c in db.execute('select * from cards')}
        for r in db.execute('select * from deck_rows'):
            row=json.loads(r['row_json']);c=cards[r['card_id']]
            assert all(row[k]==v for k,v in values(c).items()),r['card_id']
        return {'cards':len(cards),'sources':db.execute('select count(*) from card_sources').fetchone()[0],
                'reviews':db.execute('select count(*) from reviews').fetchone()[0], 'revision':revision(root)}

def save(root,data,requirements,types,acts):
    root=Path(root)
    with locked(root),connect(root) as db:
        db.execute('begin immediate')
        rev=db.execute("select value from master_meta where key='revision'").fetchone()[0]
        if str(data.get('revision'))!=rev:raise ValueError('다른 화면이나 작업에서 데이터가 바뀌었습니다. 새로고침 후 다시 저장해 주세요.')
        cid=data.get('card_id');row=db.execute('select * from cards where card_id=?',(cid,)).fetchone()
        if not row:raise ValueError('카드를 찾을 수 없습니다.')
        c=dict(row);oldv=values(c);v=data.get('values',oldv)
        if set(v)!=set(FIELDS) or any(not isinstance(x,str) or len(x)>500 or '|' in x or '\n' in x for x in v.values()):raise ValueError('수정 항목의 형식이 잘못되었습니다.')
        v={k:x.strip() for k,x in v.items()};v['세부']=v['세부'] or '-'
        if any(not v[k] for k in FIELDS if k not in ['행위','연월일']):raise ValueError('필수 항목을 입력해 주세요.')
        if v['요구조건'] not in requirements or v['타입'] not in types or v['행위'] not in acts:raise ValueError('목록에 있는 분류를 선택해 주세요.')
        status=data.get('status','미검토');note=data.get('note','')
        # 2026-10-15 '보류' 추가: 판단을 미룬 것과 고쳐야 하는 것을 구분한다 (K 결정)
        if status not in STATUSES or not isinstance(note,str) or len(note)>5000:raise ValueError('검토 상태 또는 메모가 올바르지 않습니다.')
        adv=data.get('settings',{})
        allowed={'question','question_image','form','image_id','tier','excluded'}
        if not isinstance(adv,dict) or set(adv)-allowed or any(not isinstance(x,str) or len(x)>5000 for x in adv.values()):raise ValueError('카드 설정이 올바르지 않습니다.')
        for k in ['question','question_image']:
            if k in adv and not adv[k].strip():raise ValueError('질문을 입력해 주세요.')
        for k,choices in [('tier',['필수','참고']),('form',['텍스트만','이미지만','둘 다'])]:
            if k in adv and adv[k] not in choices:raise ValueError('카드 설정 값이 올바르지 않습니다.')
        iid=adv.get('image_id',c['image_id'])
        if iid and not db.execute('select 1 from images where image_id=?',(iid,)).fetchone():raise ValueError('등록된 이미지를 선택해 주세요.')
        if adv.get('form',c['form']) in ['이미지만','둘 다'] and not iid:raise ValueError('이미지를 선택해 주세요.')
        for k,col in COLS.items():c[col]=v[k] or None if k in ['행위','연월일'] else v[k]
        typ=v['타입'].split('>',1);c['type']=typ[0];c['type_sub']=typ[1] if len(typ)>1 else None
        for k,x in adv.items():c[k]=x or None if k in ['image_id','excluded'] else x
        if c['tier'] != '필수' or c['excluded']:
            c['study_order'] = None
        elif c['study_order'] is None:
            c['study_order'] = db.execute('select coalesce(max(study_order),0)+1 from cards').fetchone()[0]
        changed=oldv!=v; semantic=any(oldv[k]!=v[k] for k in ['키워드','행위','요구조건','세부','정답','타입'])
        # No guessed wording or regenerated distractors: reviewer owns the final question.
        if semantic and not {'question','question_image'}<=adv.keys():raise ValueError('학습 내용을 바꿀 때는 상세 화면에서 질문도 함께 확인해 주세요.')
        if semantic:
            # Keep candidate history in edit event, mark for deliberate review rather than regenerate.
            c['pool_status']='검토 필요'
        columns=[k for k in c if k!='card_id']
        try:db.execute('update cards set '+','.join(k+'=?' for k in columns)+' where card_id=?',[c[k] for k in columns]+[cid])
        except sqlite3.IntegrityError:raise ValueError('같은 키워드·행위·요구조건·정답의 카드가 이미 있습니다. 자동으로 합치지 않았습니다.')
        before=dict(row)
        e=json.loads(db.execute('select payload from reviews where card_id=?',(cid,)).fetchone()[0])
        event={'distractors_before':[dict(x) for x in db.execute('select * from distractors where card_id=?',(cid,))], 'at':time.strftime('%Y-%m-%dT%H:%M:%S'),'before':oldv,'after':v,'status':status,'note':note,'settings_before':{k:before[k] for k in allowed},'settings_after':{k:c[k] for k in allowed}}
        e.setdefault('history',[]).append(event);e.update(after=v,status=status,note=note)
        db.execute('update reviews set payload=? where card_id=?',(dumps(e),cid));db.execute('insert into edit_events(card_id,at,payload) values (?,?,?)',(cid,event['at'],dumps(event)))
        # Preserve original CSV order and deck-specific source lists.
        image=db.execute('select file from images where image_id=?',(c['image_id'],)).fetchone()
        for r in db.execute('select * from deck_rows where card_id=?',(cid,)).fetchall():
            item=json.loads(r['row_json']);item.update(v);item.update({'출제형태':c['form'],'이미지':image[0] if image else '', '학습등급':c['tier'],'학습제외':c['excluded'] or ''})
            db.execute('update deck_rows set row_json=? where deck=? and position=?',(dumps(item),r['deck'],r['position']))
        if v['정답']!=oldv['정답'] or c['question']!=before['question']:
            db.execute('delete from card_answers where card_id=?',(cid,))
            # 2026-10-16: 이름 안의 '·' 를 쪼개지 않도록 공통 규칙을 쓴다 (answer_parts.py)
            parts=_answer_parts(v['정답'],root)
            for part in parts:db.execute('insert into card_answers values (?,?,?)',(cid,part,c['question']))
        if v['정답']!=oldv['정답']:
            # Prior answer-dependent options are retained in legacy backup, not silently reused.
            db.execute('delete from distractors where card_id=?',(cid,))
        for table in ['card_answers','distractors']:
            db.execute('INSERT OR REPLACE INTO meta VALUES (?,?)',('count_'+table,str(db.execute('SELECT count(*) FROM '+table).fetchone()[0])))
        db.execute("update master_meta set value=? where key='revision'",(str(int(rev)+1),));db.commit()
        try:export_unlocked(root);msg='카드 최종본에 저장하고 CSV·DB에 반영했습니다.'
        except Exception as exc:msg='카드 최종본에는 저장됐습니다. 내보내기는 재실행이 필요합니다: '+str(exc)
        return {'card_id':cid,'revision':str(int(rev)+1),'message':msg}

def main():
    p=argparse.ArgumentParser();p.add_argument('command',choices=['migrate','export','check','source-changes']);p.add_argument('--root',type=Path,default=ROOT);a=p.parse_args()
    if a.command=='migrate':result=migrate(a.root)
    elif a.command=='export':export(a.root);result=check(a.root)
    elif a.command=='check':result=check(a.root)
    else:result=source_changes(a.root)
    print(dumps(result))
if __name__=='__main__':main()
