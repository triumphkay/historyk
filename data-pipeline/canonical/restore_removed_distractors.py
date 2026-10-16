"""10-14 재생성이 잘못 잘라낸 기출·인접 오답 선택지를 되살린다.

   그날의 걸러내는 규칙은 문자열이 겹치기만 하면 잘랐다. 그래서 '고구려' 때문에 '고려' 가,
   같은 단서에 걸린 '신라'(해당 국가) 때문에 '신라 법흥왕' 같은 기출 오답이 통째로 사라졌다.
   규칙은 refresh_distractors.py 에서 고쳤고(낱말 경계), 이 스크립트는 그때 잘린 것을 되살린다.

   되살릴 근거는 refresh 가 edit_events 에 남긴 before 행이다. 고친 규칙으로 다시 판정해
   통과하는 것만 넣는다 — 다른 축의 실제 정답이거나 자기 정답과 굵기만 다른 것은 그대로 뺀다.
   한 카드의 선택지는 8개까지이며, 넘칠 때는 출처가 나은 쪽(기출>인접>보충>손·지정>풀>자동 후보)을 남긴다.
"""
import json, re, sqlite3, sys, time
from pathlib import Path
from collections import Counter, defaultdict
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'canonical'))
import store as master
CAP = 8
RANK = {'기출': 0, '인접': 1, '보충': 2, '손': 3, '지정': 3, '풀': 4}
def norm(s): return re.sub(r'[\s·.,()\-]', '', s or '')
from answer_parts import parts as _ap
# 2026-10-16: 이름 안의 '·' 를 쪼개지 않는다 (조·미 수호 통상 조약 등 8가지)
def parts(s): return _ap(s)
def toks(s): return [t for t in re.split(r'[\s·]+', s or '') if t]
def chain(a, b):
    x, y = toks(a), toks(b)
    if not x or not y or len(x) == len(y): return False
    short, long = (x, y) if len(x) < len(y) else (y, x)
    return long[:len(short)] == short
def prio(src): return RANK.get(src, 5)

def run(apply=False):
    with master.locked(ROOT), master.connect(ROOT) as db:
        db.execute('begin immediate')
        cards = {r['card_id']: dict(r) for r in db.execute('select * from cards')}
        banned = {norm(x['이름']) for x in json.loads((ROOT / 'analysis/ban_options.json').read_text())}
        related = defaultdict(set)
        for c in cards.values():
            if c['excluded']: continue
            k = norm(c['keyword']) if c['keyword'] != '[사진]' else 'image:' + str(c['image_id'])
            related[k].update(norm(x) for x in parts(c['answer']))
        gone = defaultdict(dict)        # card_id -> option -> source
        for cid, payload in db.execute('select card_id,payload from edit_events'):
            d = json.loads(payload)
            if d.get('operation') != 'refresh_distractor_candidates': continue
            for o in d.get('before') or []: gone[o['card_id']].setdefault(o['option'], o['source'])
        cur = defaultdict(list)
        for r in db.execute('select * from distractors order by card_id,shown_answer,rank'):
            cur[r['card_id']].append(dict(r))
        added, touched, lab = 0, 0, Counter()
        for cid, rows in cur.items():
            c = cards[cid]
            answers = parts(c['answer'])
            k = norm(c['keyword']) if c['keyword'] != '[사진]' else 'image:' + str(c['image_id'])
            deny = related[k] | {norm(c['answer'])} | banned
            have = {r['option'] for r in rows}
            keep = []
            for o in dict.fromkeys(r['option'] for r in rows):
                keep.append((prio(next(r['source'] for r in rows if r['option'] == o)), o))
            extra = []
            for option, src in gone.get(cid, {}).items():
                if option in have or src not in ('기출', '인접', '보충', '손', '지정'): continue
                n = norm(option)
                if not n or n in deny: continue
                if any(chain(option, a) for a in answers + [c['answer']]): continue
                extra.append((prio(src), option, src))
            if not extra: continue
            touched += 1; added += len(extra)
            for _, _, s in extra: lab[s] += 1
            pool = sorted(keep + [(p, o) for p, o, _ in extra], key=lambda x: x[0])[:CAP]
            if not apply: continue
            src_of = {r['option']: r['source'] for r in rows}
            src_of.update({o: s for _, o, s in extra})
            db.execute('delete from distractors where card_id=?', (cid,))
            for answer in answers or [c['answer']]:
                for rank, (_, option) in enumerate(pool, 1):
                    db.execute('insert into distractors values(?,?,?,?,?)', (cid, answer, rank, option, src_of[option]))
        if apply:
            at = time.strftime('%Y-%m-%dT%H:%M:%S')
            db.execute('insert into edit_events(card_id,at,payload) values(?,?,?)',
                       ('*', at, master.dumps(dict(operation='restore_removed_distractors', at=at,
                        cards=touched, added=added, labels=dict(lab)))))
            db.execute("update master_meta set value=cast(value as integer)+1 where key='revision'")
            db.execute('insert or replace into meta values(?,?)',
                       ('count_distractors', str(db.execute('select count(*) from distractors').fetchone()[0])))
            db.commit()
        else:
            db.rollback()
    summary = dict(cards=touched, added=added, labels=dict(lab))
    if apply:
        master.export_unlocked(ROOT)
        (ROOT / 'analysis/reports/DISTRACTOR_RESTORE_REMOVED_2026-10-15.json').write_text(
            json.dumps(summary, ensure_ascii=False, indent=2))
    print(('[적용] ' if apply else '[미리보기] ') + json.dumps(summary, ensure_ascii=False))

if __name__ == '__main__':
    run('--apply' in sys.argv)
