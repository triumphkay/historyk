"""Local fact review; writes only on explicit proposal adoption with CSRF protection."""
import argparse
from collections import Counter
from contextlib import closing
import json
from pathlib import Path
import re
import time
import sqlite3
import secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse, parse_qs
from proposals import pilot
from proposal_store import toggle
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'canonical'))
import store as master
import review_store

ROOT = Path(__file__).resolve().parents[1]
WEB = Path(__file__).resolve().parent
REPORT = 'analysis/reports/parallel-facts-2026-10-08/FINAL_INTEGRATED_REVIEW_2026-10-12.json'
FIELDS = ('card_id', 'keyword', 'act', 'req', 'sub', 'answer')


def catalog(root=ROOT):
    report = json.loads((root / REPORT).read_text())
    records = {r['card_id']: r for r in report['records']}
    logic_path=root/'analysis/reports/LOGIC_RECHECK_FULL_2026-10-13.json'
    logic_report=json.loads(logic_path.read_text()) if logic_path.exists() else {}
    logic={r['card_id']:r for r in logic_report.get('records',[])} if logic_report.get('complete') else {}
    note_files=list(root.parent.glob('historyk-review-notes-*.json'))
    notes_path=max(note_files,key=lambda p:p.stat().st_mtime) if note_files else root.parent/'historyk-review-notes-2026-10-14.json'
    exported_notes={r['card_id']:r for r in json.loads(notes_path.read_text()).get('records',[])} if notes_path.exists() else {}
    with closing(sqlite3.connect(f'file:{root / "canonical/cards.sqlite3"}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        reviews = {r['card_id']: json.loads(r['payload']) for r in db.execute('select * from reviews')}
        cards = [dict(r) for r in db.execute('''select c.*, i.file as image_file from cards c
            left join images i on c.image_id=i.image_id where c.excluded is null
            order by c.study_order is null, c.study_order, c.keyword, c.card_id''')]
    for c in cards:
        lr=logic.get(c['card_id'])
        c['logic']=lr if lr and all(c.get(k)==v for k,v in lr['snapshot'].items()) else None
        r = records.get(c['card_id'])
        c['ai'] = None if not r else {k: r.get(k) for k in (
            'verdict', 'finding', 'sources', 'evidence_detail', 'proposed_resolution',
            'answer_value_error_confirmed', 'photo_review')}
        c['snapshot_matches'] = bool(r and all(c.get(k) == r['snapshot'].get(k) for k in FIELDS))
        previous = reviews.get(c['card_id'], {})
        final_resolution=previous.get('final_logic_resolution',{})
        c['final_logic_resolved']=bool(final_resolution.get('snapshot') and all(c.get(k)==v for k,v in final_resolution['snapshot'].items()))
        c['final_logic_status']=final_resolution.get('status') if c['final_logic_resolved'] else None
        c['existing_note'] = previous.get('note', '')
        c['existing_status'] = previous.get('status', '미검토')
        note=exported_notes.get(c['card_id'],{})
        c['prior_comment']=note.get('note','')
        c['prior_comment_snapshot_matches']=bool(note.get('snapshot') and all(c.get(k)==v for k,v in note['snapshot'].items()))
    return {'cards': cards, 'report': Path(REPORT).name, 'recorded_at': report['recorded_at'],
            'counts': dict(Counter(c['ai']['verdict'] if c['ai'] and c['snapshot_matches'] else
                                   '변경 후 재확인' for c in cards)),
            'mismatches': sum(not c['snapshot_matches'] for c in cards),
            'logic_summary':{k:logic_report.get(k) for k in ('complete','counts','scopes','total','reviewed')}}


UNSURE = ('조건 부족으로 확정 불가', '근거 충돌로 유보')

def review_cards(root=ROOT):
    """한 장씩 보는 검토 화면의 데이터. 오답 선택지와 딱지, AI 판정, 기존 상태·메모를 함께 준다."""
    root = Path(root)
    report = json.loads((root / REPORT).read_text())
    ai = {r['card_id']: r for r in report['records']}
    with closing(sqlite3.connect(f'file:{root / "canonical/cards.sqlite3"}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        reviews = {r['card_id']: json.loads(r['payload']) for r in db.execute('select * from reviews')}
        rows = [dict(r) for r in db.execute("""select c.*, i.file as image_file from cards c
            left join images i on c.image_id=i.image_id where c.excluded is null
            order by c.study_order is null, c.study_order, c.keyword, c.card_id""")]
        opts = {}
        for r in db.execute('select card_id,option,source,min(rank) rk from distractors group by card_id,option order by rk'):
            opts.setdefault(r['card_id'], []).append({'option': r['option'], 'source': r['source']})
        srcs = {}
        for r in db.execute('select card_id,session,qnum,slot,side from card_sources order by session,qnum,slot'):
            srcs.setdefault(r['card_id'], []).append(
                {'session': r['session'], 'qnum': r['qnum'], 'slot': r['slot'], 'side': r['side']})
        revision = db.execute("select value from master_meta where key='revision'").fetchone()[0]
    cards = []
    for c in rows:
        a = ai.get(c['card_id'])
        fresh = bool(a and all(c.get(k) == a['snapshot'].get(k) for k in FIELDS[1:]))
        prev = reviews.get(c['card_id'], {})
        cards.append({
            'card_id': c['card_id'], 'keyword': c['keyword'], 'act': c['act'],
            'req': c['req'], 'sub': c['sub'], 'answer': c['answer'], 'date': c['date'],
            'type': '>'.join(filter(None, [c['type'], c['type_sub']])),
            'question': c['question'], 'tier': c['tier'], 'image': c['image_file'],
            'options': opts.get(c['card_id'], []), 'sources': srcs.get(c['card_id'], []),
            'verdict': a['verdict'] if fresh else None,
            'finding': a.get('finding') if fresh else None,
            'proposal': a.get('proposed_resolution') if fresh else None,
            'ai_stale': bool(a and not fresh),
            'status': prev.get('status', '미검토'), 'note': prev.get('note', ''),
        })
    buckets = {
        'unsure': [c['card_id'] for c in cards if c['verdict'] in UNSURE],
        'needfix': [c['card_id'] for c in cards if c['verdict'] == '수정 필요'],
        'hold': [c['card_id'] for c in cards if c['status'] == '보류'],
        'todo': [c['card_id'] for c in cards if c['status'] == '미검토'],
        'all': [c['card_id'] for c in cards],
    }
    return {'cards': cards, 'buckets': {k: len(v) for k, v in buckets.items()},
            'order': buckets, 'statuses': master.STATUSES,
            'revision': revision, 'recorded_at': report['recorded_at']}


def source_questions(root, card_id):
    with closing(sqlite3.connect(f'file:{root / "canonical/cards.sqlite3"}?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        rows = db.execute('''select s.*, q.question, q.passage, q.options, q.answer as correct,
            r.payload from card_sources s left join exam_questions q using(session,qnum)
            left join raw_questions r using(session,qnum)
            where s.card_id=? order by s.session desc,s.qnum,s.slot''', (card_id,))
        grouped = {}
        for row in rows:
            s = dict(row)
            key = (s['session'], s['qnum'])
            if key not in grouped:
                raw = json.loads(s['payload']) if s['payload'] else {}
                grouped[key] = {'session': s['session'], 'qnum': s['qnum'],
                    'question': s['question'], 'passage': raw.get('passage-origin', json.loads(s['passage'] or '[]')),
                    'statements': raw.get('statements', []), 'options': json.loads(s['options'] or '[]'),
                    'timeline': raw.get('timeline', []),
                    'answer': s['correct'], 'matches': []}
            grouped[key]['matches'].append({k: s[k] for k in ('slot', 'side', 'hint')})
        return {'questions': list(grouped.values())}


KING_FILE = 'analysis/king_order.json'


def king_order(root=ROOT):
    """왕대 순서표. 배열 순서가 곧 재위 순서이고, 오답을 앞뒤 왕에서 뽑을 때 이 순서를 쓴다."""
    return json.loads((Path(root) / KING_FILE).read_text(encoding='utf-8'))


def save_king_order(root, payload):
    """순서·재위·빼기만 받는다. 이름과 대수는 화면에서 못 바꾼다 — 바꿔야 하면 생성기를 고친다."""
    root = Path(root)
    current = king_order(root)
    want = {d['name']: d for d in payload.get('dynasties') or []}
    if set(want) != {d['name'] for d in current['dynasties']}:
        raise ValueError('왕조 목록이 맞지 않습니다. 새로고침 후 다시 저장해 주세요.')
    for d in current['dynasties']:
        old = {k['full']: k for k in d['kings']}
        rows = want[d['name']].get('kings') or []
        if sorted(r.get('full') for r in rows) != sorted(old):
            raise ValueError(f"{d['name']} 의 왕 목록이 맞지 않습니다. 새로고침 후 다시 저장해 주세요.")
        fresh = []
        for r in rows:
            k = dict(old[r['full']])
            reign = str(r.get('reign', k['reign']))[:40]
            if not re.fullmatch(r'[0-9BC년~\-·\s?]*', reign):
                raise ValueError('재위 칸에는 연도만 적어 주세요: ' + reign)
            k['reign'] = reign
            k['dropped'] = bool(r.get('dropped'))
            fresh.append(k)
        d['kings'] = fresh
    current['reviewed'] = time.strftime('%Y-%m-%dT%H:%M:%S')
    tmp = root / (KING_FILE + '.tmp')
    tmp.write_text(json.dumps(current, ensure_ascii=False, indent=1), encoding='utf-8')
    tmp.replace(root / KING_FILE)
    n = sum(len([k for k in d['kings'] if not k.get('dropped')]) for d in current['dynasties'])
    return {'message': f'저장했다 — 왕 {n}명.', 'reviewed': current['reviewed']}


class Handler(BaseHTTPRequestHandler):
    def send(self, body, mime='application/json; charset=utf-8', status=200):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host') not in (f'127.0.0.1:{self.server.server_port}', f'localhost:{self.server.server_port}'):
            return self.send({'error': '로컬 주소만 허용합니다.'}, status=403)
        path = unquote(urlparse(self.path).path)
        assets = {'/': ('facts.html', 'text/html; charset=utf-8'),
                  '/facts.js': ('facts.js', 'text/javascript; charset=utf-8'),
                  '/facts.css': ('facts.css', 'text/css; charset=utf-8')}
        assets['/facts-sources.css'] = ('facts-sources.css', 'text/css; charset=utf-8')
        assets['/proposals'] = ('proposals.html', 'text/html; charset=utf-8')
        assets['/proposals.js'] = ('proposals.js', 'text/javascript; charset=utf-8')
        assets['/review'] = ('review.html', 'text/html; charset=utf-8')
        assets['/review.js'] = ('review.js', 'text/javascript; charset=utf-8')
        assets['/review.css'] = ('review.css', 'text/css; charset=utf-8')
        assets['/kings'] = ('kings.html', 'text/html; charset=utf-8')
        assets['/kings.js'] = ('kings.js', 'text/javascript; charset=utf-8')
        assets['/kings.css'] = ('kings.css', 'text/css; charset=utf-8')
        try:
            if path == '/api/facts':
                return self.send(catalog(self.server.root))
            if path == '/api/proposals':
                return self.send({**pilot(self.server.root, source_questions), 'csrf':self.server.csrf})
            if path == '/api/kings':
                return self.send({**king_order(self.server.root), 'csrf': self.server.csrf})
            if path == '/api/review-cards':
                return self.send({**review_cards(self.server.root), 'csrf': self.server.csrf})
            if path == '/api/source-questions':
                cid = parse_qs(urlparse(self.path).query).get('card_id', [''])[0]
                return self.send(source_questions(self.server.root, cid))
            if path in assets:
                file, mime = assets[path]
                return self.send((WEB / file).read_bytes(), mime)
            if path.startswith('/images/'):
                base = (self.server.root / 'sources/images/unique').resolve()
                target = (base / path[len('/images/'):]).resolve()
                if target.parent != base or target.suffix.lower() != '.png':
                    return self.send({'error': '허용되지 않은 경로'}, status=403)
                return self.send(target.read_bytes(), 'image/png')
            return self.send({'error': '찾을 수 없습니다.'}, status=404)
        except (OSError, ValueError, sqlite3.Error) as exc:
            return self.send({'error': str(exc)}, status=500)

    def do_POST(self):
        host=self.headers.get('Host')
        if host not in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}'):
            return self.send({'error':'로컬 주소만 허용합니다.'},status=403)
        if self.headers.get('Origin')!='http://'+host or not secrets.compare_digest(self.headers.get('X-Historyk-CSRF',''),self.server.csrf):
            return self.send({'error':'이 검토 화면에서 보낸 요청만 허용합니다. 새로고침하세요.'},status=403)
        route=urlparse(self.path).path
        if route not in ('/api/proposals/adopt','/api/review/save','/api/kings/save'):
            return self.send({'error':'허용되지 않은 저장 경로입니다.'},status=405)
        try:
            length=int(self.headers.get('Content-Length','0'))
            # 왕대 순서표는 표 전체를 한 번에 보낸다 (지금 20KB쯤)
            cap=262144 if route=='/api/kings/save' else 16384
            if not 0<length<=cap or self.headers.get_content_type()!='application/json':
                return self.send({'error':'요청 형식이 올바르지 않습니다.'},status=400)
            data=json.loads(self.rfile.read(length))
            if route=='/api/kings/save':
                return self.send(save_king_order(self.server.root, data))
            if route=='/api/review/save':
                # 카드 내용은 건드리지 않는다. 상태·메모만 최종본에 저장한다.
                return self.send(review_store.set_review(self.server.root, data.get('card_id'),
                    data.get('status'), data.get('note',''), data.get('revision')))
            records=pilot(self.server.root,source_questions)['records']
            record=next((r for r in records if r['card_id']==data.get('card_id')),None)
            if not record:raise ValueError('등록된 제안이 아닙니다.')
            result=toggle(self.server.root,record,data.get('enabled'),data.get('etag'),data.get('proposal_signature'))
            return self.send(result)
        except (ValueError,TypeError,AttributeError) as exc:
            return self.send({'error':str(exc)},status=409)
        except (OSError,sqlite3.Error) as exc:
            return self.send({'error':str(exc)},status=500)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8766)
    args = parser.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.port), Handler)
    server.root = ROOT
    server.csrf = secrets.token_urlsafe(32)
    print(f'전체 카드 검토 테이블: http://127.0.0.1:{server.server_port}/', flush=True)
    print(f'한 장씩 검토:        http://127.0.0.1:{server.server_port}/review', flush=True)
    print(f'왕대 순서표:         http://127.0.0.1:{server.server_port}/kings', flush=True)
    server.serve_forever()
