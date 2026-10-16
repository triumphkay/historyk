"""오답 선택지가 없는(또는 4개 미만인) 카드를 채운다. 2026-10-15

   10-13 이후 작업에서 정답·세부가 바뀌며 선택지가 지워진 카드가 생겼다. 세부가 1장짜리로
   갈라진 카드는 뽑을 집단조차 없었다. 세부는 submerge 로 합쳤고, 이 스크립트가 선택지를 채운다.

   채우는 순서
     1. 그 카드의 edit_events 에 남아 있던 기출·인접·보충·손·지정 선택지 (오래된 것부터 모은다)
     2. 모자라면 같은 (요구조건, 세부) 집단의 다른 답에서 자동 후보로 채운다
   둘 다 고친 걸러내기(refresh_distractors 의 chain)를 통과해야 한다.
   이미 선택지가 있는 카드는 건드리지 않는다.
"""
import json, re, sqlite3, sys, time
from pathlib import Path
from collections import Counter, defaultdict
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'canonical'))
import store as master
CAP, MIN = 8, 4
AUTO = '자동 후보 · 의미 검토 필요'
GOOD = ('기출', '인접', '보충', '손', '지정')
RANK = {'기출': 0, '인접': 1, '보충': 2, '손': 3, '지정': 3}
# 왕·연도 는 왕 과 같은 종류의 답이다 — 뽑을 집단을 합쳐 쓴다
SIB = {'왕·연도': '왕', '정부·날짜': '정부'}
def norm(s): return re.sub(r'[\s·.,()\-]', '', s or '')
def head(s):
    t = toks(s)
    return t[0] if t else ''
from answer_parts import parts as _ap
# 2026-10-16: 이름 안의 '·' 를 쪼개지 않는다 (조·미 수호 통상 조약 등 8가지)
def parts(s): return _ap(s)
def toks(s): return [t for t in re.split(r'[\s·]+', s or '') if t]
def chain(a, b):
    x, y = toks(a), toks(b)
    if not x or not y or len(x) == len(y): return False
    short, long = (x, y) if len(x) < len(y) else (y, x)
    return long[:len(short)] == short

def run(apply=False):
    with master.locked(ROOT), master.connect(ROOT) as db:
        db.execute('begin immediate')
        cards = {r['card_id']: dict(r) for r in db.execute('select * from cards')}
        banned = {norm(x['이름']) for x in json.loads((ROOT / 'analysis/ban_options.json').read_text())}
        related, groups = defaultdict(set), defaultdict(Counter)
        for c in cards.values():
            if c['excluded']: continue
            k = norm(c['keyword']) if c['keyword'] != '[사진]' else 'image:' + str(c['image_id'])
            related[k].update(norm(x) for x in parts(c['answer']))
            if c['tier'] == '필수': groups[c['req'], SIB.get(c['sub'], c['sub'])].update(parts(c['answer']))
        past = defaultdict(list)       # card_id -> [(at, option, source)] 오래된 것부터
        for cid, at, payload in db.execute('select card_id,at,payload from edit_events order by at'):
            d = json.loads(payload)
            for key in ('distractors_before', 'before'):
                v = d.get(key)
                if not isinstance(v, list): continue
                for o in v:
                    if isinstance(o, dict) and o.get('source') in GOOD:
                        past[cid].append((at, o['option'], o['source']))
        cur = defaultdict(set)
        for r in db.execute('select card_id,option from distractors'): cur[r['card_id']].add(r['option'])
        done, lab = [], Counter()
        for cid, c in cards.items():
            if c['excluded'] or c['tier'] != '필수': continue
            if len(cur[cid]) >= MIN: continue
            answers = parts(c['answer'])
            k = norm(c['keyword']) if c['keyword'] != '[사진]' else 'image:' + str(c['image_id'])
            deny = related[k] | {norm(c['answer'])} | banned
            seen, picked = {norm(o) for o in cur[cid]}, []
            def accept(option, source):
                n = norm(option)
                if not n or n in seen or n in deny: return
                if any(chain(option, a) for a in answers + [c['answer']]): return
                seen.add(n); picked.append((RANK.get(source, 5), option, source))
            for _, option, source in past.get(cid, []): accept(option, source)
            if len(cur[cid]) + len(picked) < CAP:
                # 같은 나라·정부의 답을 먼저 쓴다. '고려 태조' 의 오답으로 '조선 고종' 이 붙지 않도록.
                pool = groups[c['req'], SIB.get(c['sub'], c['sub'])]
                hs = {head(a) for a in answers}
                near = sorted((o for o in pool if head(o) in hs), key=lambda o: (-pool[o], o))
                far = sorted((o for o in pool if head(o) not in hs), key=lambda o: (-pool[o], o))
                for option in near + far:
                    if len(cur[cid]) + len(picked) >= CAP: break
                    accept(option, AUTO)
            if not picked: continue
            for _, _, s in picked: lab[s] += 1
            done.append(dict(card_id=cid, keyword=c['keyword'], answer=c['answer'],
                             had=len(cur[cid]), added=[(o, s) for _, o, s in picked]))
            if not apply: continue
            keep = [(RANK.get(r['source'], 5 if r['source'] != AUTO else 6), r['option'], r['source'])
                    for r in db.execute('select * from distractors where card_id=?', (cid,))]
            keep = list(dict.fromkeys(keep))
            pool = sorted(keep + picked, key=lambda x: x[0])[:CAP]
            db.execute('delete from distractors where card_id=?', (cid,))
            for answer in answers or [c['answer']]:
                for rank, (_, option, source) in enumerate(pool, 1):
                    db.execute('insert into distractors values(?,?,?,?,?)', (cid, answer, rank, option, source))
            db.execute("update cards set pool_status='검토 필요' where card_id=?", (cid,))
        if apply:
            at = time.strftime('%Y-%m-%dT%H:%M:%S')
            db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                       ('*', at, master.dumps(dict(operation='fill_empty_distractors', at=at,
                        cards=len(done), labels=dict(lab)))))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            db.execute('insert or replace into meta values(?,?)',
                       ('count_distractors', str(db.execute('select count(*) from distractors').fetchone()[0])))
            db.commit()
        else:
            db.rollback()
    summary = dict(cards=len(done), labels=dict(lab))
    if apply:
        master.export_unlocked(ROOT)
        (ROOT / 'analysis/reports/DISTRACTOR_FILL_2026-10-15.json').write_text(
            json.dumps(dict(summary=summary, records=done), ensure_ascii=False, indent=2))
    print(('[적용] ' if apply else '[미리보기] ') + json.dumps(summary, ensure_ascii=False))
    for d in done[:6]:
        print(f"   {d['keyword'][:26]:28} 정답 {d['answer'][:20]:22} 기존 {d['had']} + {len(d['added'])}개  {d['added'][:3]}")

if __name__ == '__main__':
    run('--apply' in sys.argv)
