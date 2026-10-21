"""Local keyword review. Run: python3 data-pipeline/review-web/server.py"""
import argparse
from contextlib import contextmanager
import csv
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, unquote

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / 'analysis/scripts'
sys.path.insert(0, str(SCRIPTS))
from review_edits import FIELDS, apply_edits, identity, key_str
import actlib
sys.path.insert(0, str(ROOT / "canonical"))
import store as master

FILES = ['sources/original/all.csv', 'sources/original/all_wrong.csv',
         'analysis/distractors.json', 'analysis/review_edits.json',
         'analysis/act_hand.json', 'output/historyk.db']
# 행위는 카드 신원의 한 칸이지만(키워드|행위|요구조건|정답), 값의 기준은 review_edits 가 아니라
# analysis/act_hand.json 이다 (파이프라인은 act.py 가 회차별 CSV 단계에서 적용한다).
ACTS = ['', '창설', '설치', '설립', '제정', '편찬', '간행', '주조', '발행', '시행', '실시', '도입',
    '지급', '편성', '조직', '결성', '구성', '창립', '저술', '체결', '채택', '출범', '승격', '반포', '공포', '선포',
    '파견', '개설', '건립', '축조', '개편', '정비', '폐지', '혁파', '철폐', '해소', '창간', '개최', '완성·반포',
    '처음 설치', '재실시', '왕족 파견', '비준', '수상',
    '발표', '전개',
    '발발', '시작',
    '진압', '모의', '개봉']   # 2026-10-21 추가 — 78·79 초안에 쓰인 값 (K 결정)
# 2026-09-23 '해당 시대/국가' 를 '해당 국가'(어디) 와 '해당 시대'(언제) 로 갈랐다 — 15종
# 2026-10-15 '상대 국가'(교류·외교·무역·조약 상대. 전쟁·침입은 '대립 상대') · '설립 주체' · '해당 주체' 를 더해 18종.
#            canonical 의 requirements 표와 맞춘다 — 목록에 없으면 검토 웹에서 그 카드를 저장할 수 없다.
REQUIREMENTS = ['해당 국가','해당 시대','실시한 국왕','주도/관련 인물','촉발/관련 사건',
    '해당 제도/기구','소속 단체/부대','문화유산/양식','체결 조약/법령','관련 지역/장소',
    '종교/사상','신분/사회','대립 상대','상대 국가','문화유산 명칭','설립 주체','해당 주체','설명']
TYPES = ['인물','인물>별칭','단체','단체>국가','단체>기관','단체>신분','사건','사건>활동',
    '개혁','제도','제도>정책','제도>법령','제도>조약','제도>기구','문화','문화>유산','문화>기록',
    '문화>풍속','문화>사상','장소','장소>지역','시대','시대>왕','시대>정권','설명','설명>연호','미분류']

def read_acts(root):
    p = root / 'analysis/act_hand.json'
    return json.loads(p.read_text()) if p.exists() else {}

def read_store(root):
    if master.enabled(root): return master.read_store(root)
    p = root / 'analysis/review_edits.json'
    return json.loads(p.read_text()) if p.exists() else {'version': 1, 'entries': {}}

def revision(root):
    if master.enabled(root): return master.revision(root)
    h = hashlib.sha256()
    for name in FILES:
        p = root / name
        h.update(name.encode())
        h.update(p.read_bytes() if p.exists() else b'ABSENT')
    return h.hexdigest()

@contextmanager
def connect(root):
    dbpath = master.path(root) if master.enabled(root) else root / 'output/historyk.db'
    db = sqlite3.connect(f'file:{dbpath}?mode=ro', uri=True)
    db.row_factory = sqlite3.Row
    try:
        yield db
    finally:
        db.close()

def snapshot(card):
    return dict(zip(FIELDS, [card['keyword'], card.get('act') or '',
        '>'.join(filter(None, [card['type'], card['type_sub']])),
        card['req'], card['sub'] or '-', card['answer'], card['date'] or '']))

def write_act(stage, mids, values, act):
    """검토 웹은 ~/hk 의 회차별 CSV 가 없어 act.py 를 돌릴 수 없다.
       고친 그 카드의 행위만 임시 폴더의 all.csv 에 직접 써 넣는다.
       (전체를 다시 계산하면 act_strip.json 으로 떼어낸 행위가 날아간다)"""
    want = identity(values)
    for name in ('all.csv', 'all_wrong.csv'):
        p = stage / 'sources/original' / name
        with p.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f); fields = reader.fieldnames; rows = list(reader)
        hit = 0
        same = lambda t: (t[0], t[2], t[3])          # 행위를 뺀 신원 (키워드·요구조건·정답)
        for r in rows:
            if same(identity(r)) != same(want): continue
            if mids and not (set(r['매핑 ID'].split()) & set(mids)): continue
            if r['행위'] != act: r['행위'] = act; hit += 1
        if hit:
            with p.open('w', encoding='utf-8-sig', newline='') as f:
                w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def find_edit(store, card):
    target = identity(snapshot(card))
    return next(((k, v) for k, v in store['entries'].items() if identity(v['after']) == target), (None, None))

class Review:
    def __init__(self, root):
        self.root = root
        self.lock = threading.RLock()
        if master.enabled(root):
            master.export(root)
        else:
            self.recover()

    def recover(self):
        journal = self.root / 'analysis/review_pending.json'
        if journal.exists():
            backup = Path(json.loads(journal.read_text())['backup'])
            self.restore(backup)
            journal.unlink()

    def restore(self, backup):
        manifest = json.loads((backup / 'manifest.json').read_text())
        for name, exists in manifest.items():
            target = self.root / name
            if exists:
                tmp = target.with_suffix(target.suffix + '.restore')
                shutil.copyfile(backup / name, tmp)
                os.replace(tmp, target)
            else:
                target.unlink(missing_ok=True)

    def catalog(self):
        with self.lock, connect(self.root) as db:
            store = read_store(self.root)
            cards = [dict(r) for r in db.execute('SELECT * FROM cards ORDER BY importance DESC, keyword')]
            # 목록 카드에서 오답까지 한 번에 보려고 함께 내려보낸다 (K 요청 2026-10-20)
            pool = {}
            for r in db.execute('SELECT card_id, option FROM distractors ORDER BY card_id, shown_answer, rank'):
                seen = pool.setdefault(r['card_id'], [])
                if r['option'] not in seen: seen.append(r['option'])
            edits = {identity(v['after']): v for v in store['entries'].values()}
            for c in cards:
                e = edits.get(identity(snapshot(c)), {})
                c['status'] = e.get('status', '미검토')
                c['note'] = e.get('note', '')
                c['edited'] = bool(e and e['before'] != e['after'])
                c['options'] = pool.get(c['card_id'], [])
            return {'cards': cards, 'revision': revision(self.root), 'requirements': REQUIREMENTS,
                'types': TYPES, 'acts': ACTS, 'canonical': master.enabled(self.root),
                'images': [dict(r) for r in db.execute('SELECT image_id,name,file FROM images ORDER BY name')],
                'source_changes': master.source_changes(self.root) if master.enabled(self.root) else []}

    def detail(self, cid):
        with self.lock, connect(self.root) as db:
            row = db.execute('SELECT * FROM cards WHERE card_id=?', (cid,)).fetchone()
            if not row:
                raise ValueError('카드를 찾을 수 없습니다. 목록을 새로고침해 주세요.')
            c = dict(row)
            sources = [dict(r) for r in db.execute('''SELECT s.*,q.question,q.passage,q.options,q.answer AS correct
                FROM card_sources s JOIN exam_questions q USING(session,qnum)
                WHERE s.card_id=? ORDER BY session DESC,qnum,slot''', (cid,))]
            for s in sources:
                s['passage'] = json.loads(s['passage'])
                s['options'] = json.loads(s['options'])
                if master.enabled(self.root):
                    rawrow = db.execute('SELECT payload FROM raw_questions WHERE session=? AND qnum=?',(s['session'],s['qnum'])).fetchone()
                    question = json.loads(rawrow[0]) if rawrow else {}
                else:
                    raw = json.loads((self.root / f'sources/original/{s["session"]}.json').read_text())
                    question = next((q for q in raw if q['number'] == s['qnum']), {})
                s['statements'] = question.get('statements', [])
                s['actual_answers'] = question.get('actual-answer', [])
            _, edit = find_edit(read_store(self.root), c)
            img = db.execute('SELECT file FROM images WHERE image_id=?', (c['image_id'],)).fetchone()
            return {'card': c, 'values': snapshot(c), 'act': c.get('act') or '',
                'sources': sources, 'edit': edit,
                'image': img[0] if img else None,
                'distractors': [dict(r) for r in db.execute('SELECT * FROM distractors WHERE card_id=? ORDER BY shown_answer,rank',(cid,))],
                'revision': revision(self.root)}

    def save(self, data):
        if master.enabled(self.root):
            with self.lock: return master.save(self.root,data,REQUIREMENTS,TYPES,ACTS)
        with self.lock:
            current_revision = revision(self.root)
            if data.get('revision') != current_revision:
                raise ValueError('다른 화면이나 작업에서 데이터가 바뀌었습니다. 새로고침 후 다시 저장해 주세요.')
            detail = self.detail(data.get('card_id', ''))
            values = data.get('values') or detail['values']
            if set(values) != set(FIELDS) or any(not isinstance(v, str) or len(v) > 500 for v in values.values()):
                raise ValueError('수정 항목의 형식이 잘못되었습니다.')
            values = {k: v.strip() for k, v in values.items()}
            values['세부'] = values['세부'] or '-'
            if any(not values[k] for k in FIELDS if k not in ('연월일', '행위')):
                raise ValueError('연월일·행위를 제외한 항목을 모두 입력해 주세요.')
            if any('|' in v or '\n' in v for v in values.values()):
                raise ValueError('카드 항목에는 줄바꿈이나 | 문자를 사용할 수 없습니다.')
            if values['요구조건'] not in REQUIREMENTS or values['타입'] not in TYPES:
                raise ValueError('목록에 있는 타입과 요구조건을 선택해 주세요.')
            act = values['행위']
            if act and act not in ACTS:
                raise ValueError('목록에 있는 행위를 선택해 주세요.')
            status = data.get('status', '미검토')
            note = data.get('note', '')
            if status not in ['미검토','확인 완료','재검토'] or not isinstance(note, str) or len(note) > 5000:
                raise ValueError('검토 상태 또는 메모가 올바르지 않습니다.')
            new_id = hashlib.sha1(key_str(values).encode()).hexdigest()[:12]
            with connect(self.root) as db:
                if new_id != data['card_id'] and db.execute('SELECT 1 FROM cards WHERE card_id=?',(new_id,)).fetchone():
                    raise ValueError('같은 키워드·행위·요구조건·정답의 카드가 이미 있습니다. 자동으로 합치지 않았습니다.')
            store = read_store(self.root)
            key, old = find_edit(store, detail['card'])
            key = key or data['card_id']
            edit = dict(old or {'before': detail['values'], 'maps': [s['map_id'] for s in detail['sources']], 'history': []})
            previous_note = (old or {}).get('note', '')
            history_note = previous_note if previous_note != note else note
            edit['history'] = list(edit['history']) + [{'at': time.strftime('%Y-%m-%dT%H:%M:%S'),
                'before': detail['values'], 'after': values, 'status': status, 'note': history_note}]
            edit.update(after=values, status=status, note=note)
            store['entries'][key] = edit
            changed = values != detail['values']
            # 행위는 이 카드의 출처(매핑 ID)마다 적는다 — 같은 요구조건·정답에 행위가 갈리는 카드가
            # 있으므로(별기군 창설 / 별기군 폐지 → 둘 다 조선 고종) 키워드 단위 키로는 둘을 못 가린다.
            acts = read_acts(self.root)
            mids = [t['map_id'] for t in detail['sources']]
            acts.pop('|'.join(x for x in identity(detail['values']) if x), None)
            acts.pop(f"{detail['values']['키워드']}|{detail['values']['요구조건']}|{detail['values']['정답']}", None)
            for m in mids: acts[m] = act
            if not mids and act: acts[f"{values['키워드']}|{values['요구조건']}|{values['정답']}"] = act
            with tempfile.TemporaryDirectory(prefix='historyk-review-') as tmp:
                stage = Path(tmp)
                for directory in ['sources/original','analysis/verified','hardcodes']:
                    shutil.copytree(self.root / directory, stage / directory)
                (stage / 'sources/images').mkdir(parents=True)
                shutil.copyfile(self.root / 'sources/images/IMAGE_MAP.csv', stage / 'sources/images/IMAGE_MAP.csv')
                shutil.copyfile(self.root / 'analysis/distractors.json', stage / 'analysis/distractors.json')
                # Keep source-specific question wording during a web-triggered rebuild.
                question_rules = self.root / 'analysis/card_questions.json'
                if question_rules.exists():
                    shutil.copyfile(question_rules, stage / 'analysis/card_questions.json')
                valid_answers = self.root / 'analysis/reviewed_valid_answers.json'
                if valid_answers.exists():
                    shutil.copyfile(valid_answers, stage / 'analysis/reviewed_valid_answers.json')
                (stage / 'analysis/act_hand.json').write_text(json.dumps(acts, ensure_ascii=False, indent=1, sort_keys=True))
                (stage / 'analysis/review_edits.json').write_text(json.dumps(store, ensure_ascii=False, indent=2))
                if changed:
                    # Current exports already contain older corrections: match against their current identity.
                    single = {key: dict(edit, before=detail['values'])}
                    apply_edits(stage, single)
                    # The key may not change when only type/subcategory/date changes. Refresh its quiz choices.
                    pools_path = stage / 'analysis/distractors.json'
                    pools = json.loads(pools_path.read_text())
                    pools.pop(key_str(values), None)
                    pools_path.write_text(json.dumps(pools, ensure_ascii=False))
                    write_act(stage, mids, values, act)
                    env = dict(os.environ, HISTORYK_PIPELINE=str(stage))
                    for script in ['distpool.py', 'build_db.py']:
                        result = subprocess.run([sys.executable, str(SCRIPTS / script)], env=env,
                            capture_output=True, text=True, timeout=120)
                        if result.returncode:
                            raise RuntimeError('데이터 재생성 실패. 기존 데이터는 유지됩니다.\n' + result.stderr[-1500:])
                    with connect(stage) as db:
                        if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
                            raise RuntimeError('생성된 DB 무결성 검사 실패')
                names = FILES if changed else ['analysis/review_edits.json']
                if revision(self.root) != current_revision:
                    raise ValueError('저장 준비 중 외부 데이터가 변경되었습니다. 다시 확인해 주세요.')
                backup = self.root / 'analysis/review_backups' / (time.strftime('%Y%m%d-%H%M%S') + '-' + secrets.token_hex(3))
                backup.mkdir(parents=True)
                manifest = {}
                for name in names:
                    p = self.root / name
                    manifest[name] = p.exists()
                    if p.exists():
                        (backup / name).parent.mkdir(parents=True, exist_ok=True)
                        shutil.copyfile(p, backup / name)
                (backup / 'manifest.json').write_text(json.dumps(manifest))
                journal = self.root / 'analysis/review_pending.json'
                journal.write_text(json.dumps({'backup': str(backup)}))
                try:
                    for name in names:
                        target = self.root / name
                        temp = target.with_suffix(target.suffix + '.review-tmp')
                        shutil.copyfile(stage / name, temp)
                        os.replace(temp, target)
                except Exception:
                    self.restore(backup)
                    raise
                finally:
                    journal.unlink(missing_ok=True)
            return {'card_id': new_id, 'revision': revision(self.root), 'message': 'CSV와 DB에 적용했습니다.' if changed else '검토 기록을 저장했습니다.'}

class Handler(BaseHTTPRequestHandler):
    def send(self, body, content_type='application/json', status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)

    def valid_host(self):
        return self.headers.get('Host') in [f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}']

    def do_GET(self):
        if not self.valid_host():
            return self.send({'error':'허용되지 않은 주소입니다.'}, status=403)
        path = unquote(urlparse(self.path).path)
        try:
            if path == '/api/cards':
                return self.send(self.server.review.catalog())
            if path.startswith('/api/card/'):
                return self.send(self.server.review.detail(path.rsplit('/',1)[1]))
            if path == '/api/session':
                return self.send({'token': self.server.token})
            if path.startswith('/images/'):
                base = (self.server.review.root / 'sources/images/unique').resolve()
                target = (base / path[len('/images/'):]).resolve()
                if target.parent != base or target.suffix.lower() != '.png':
                    raise ValueError('잘못된 이미지 경로')
                return self.send(target.read_bytes(), 'image/png')
            if path in ['/', '/app.js', '/style.css']:
                file = Path(__file__).parent / ('index.html' if path == '/' else path[1:])
                return self.send(file.read_bytes(), {'/':'text/html; charset=utf-8','/app.js':'text/javascript; charset=utf-8','/style.css':'text/css; charset=utf-8'}[path])
            self.send({'error':'찾을 수 없습니다.'},status=404)
        except Exception as e:
            self.send({'error':str(e)},status=400)

    def do_POST(self):
        if not self.valid_host() or self.headers.get('X-Review-Token') != self.server.token:
            return self.send({'error':'이 화면에서 다시 시도해 주세요.'},status=403)
        if self.path != '/api/save':
            return self.send({'error':'찾을 수 없습니다.'},status=404)
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size < 30000:
                raise ValueError('요청 크기가 올바르지 않습니다.')
            data = json.loads(self.rfile.read(size))
            self.send(self.server.review.save(data))
        except ValueError as e:
            self.send({'error':str(e)},status=409)
        except Exception as e:
            self.send({'error':str(e)},status=500)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--data-root', type=Path, default=ROOT)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.review = Review(args.data_root.resolve())
    server.token = secrets.token_urlsafe(32)
    print(f'키워드 검토: http://127.0.0.1:{server.server_port}', flush=True)
    server.serve_forever()

if __name__ == '__main__':
    main()
