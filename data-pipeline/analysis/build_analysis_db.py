#!/usr/bin/env python3
"""sources/*.json 만을 원본으로 삼아 분석용 DB(analysis.db)를 새로 만든다.
기존 korean-history.db 는 읽지도 쓰지도 않는다.

analyze 표기 규칙
  "원문표기[키워드1, 키워드2:타입] - 답1, 답2"
  - 대괄호가 없으면 원문표기 자체가 키워드
  - 대괄호 안은 ', ' 로 여러 키워드 분리  (기존 DB는 이걸 한 덩어리로 합쳐버림)
  - 키워드 뒤 ':타입' 은 키워드 자체의 분류
  - "-" 한 글자는 미분석
"""
import json, glob, os, re, sqlite3, sys, unicodedata

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC  = os.path.join(BASE, "sources")
OUT  = os.environ.get("ANALYSIS_DB") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "analysis.db")
TT   = os.path.join(BASE, "hardcodes", "timetable.json")

# ---------- 시간 좌표 사전 ----------
def load_timetable():
    d = json.load(open(TT, encoding="utf-8"))
    states, rulers, ages, epics = set(), set(), set(), set()
    def walk(nodes, depth=0):
        if not nodes: return
        if isinstance(nodes, dict): nodes = [nodes]
        for n in nodes:
            if n.get("epic"):  epics.add(n["epic"].strip())
            if n.get("item"):  states.add(n["item"].strip())
            if n.get("age"):   ages.add(n["age"].strip())
            if n.get("name"):  rulers.add(n["name"].strip())
            for k in ("group", "period", "list"):
                walk(n.get(k), depth+1)
    walk(d)
    return states, rulers, ages, epics

STATES, RULERS, AGES, EPICS = load_timetable()
YEAR = re.compile(r'\s*(\d{1,4})년(?:\s*(\d{1,2})월)?(?:\s*(\d{1,2})일)?\s*$')

def parse_target(t):
    """'고려 무신집권기 명종 1176년' -> (국가, 시대구분, 왕, 연도, 나머지)"""
    t = t.strip()
    year = None
    m = YEAR.search(t)
    if m:
        year = int(m.group(1)); t = t[:m.start()].strip()
    toks = t.split()
    state = period = ruler = None
    rest = []
    for tok in toks:
        if state is None and (tok in STATES or tok in EPICS): state = tok
        elif period is None and tok in AGES: period = tok
        elif ruler is None and tok in RULERS: ruler = tok
        else: rest.append(tok)
    # '대한민국 이승만 정부' 같은 꼬리 처리
    if rest and rest[-1] == "정부" and len(rest) >= 2:
        period = period or " ".join(rest[-2:]); rest = rest[:-2]
    return state, period, ruler, year, " ".join(rest)

def split_entry(e):
    """analyze 한 항목 -> (원문표기, [(키워드, 키워드타입)], [답])  실패시 None"""
    e = (e or "").strip()
    if not e or e == "-": return None
    # ']-' / '가나다- 라마' 처럼 공백이 빠진 케이스 보정
    e = re.sub(r'\]\s*-\s*', '] - ', e)
    if ' - ' not in e:
        e2 = re.sub(r'(?<=[^\s-])\s*-\s+', ' - ', e, count=1)
        if ' - ' not in e2: return None
        e = e2
    left, right = e.rsplit(' - ', 1)
    m = re.search(r'^(.*?)\[(.*)\]$', left.strip())
    if m:
        surface, inner = m.group(1).strip(), m.group(2)
    else:
        surface, inner = left.strip(), left.strip()
    kws = []
    bracket_empty = bool(m) and not inner.strip()
    if bracket_empty:
        # 대괄호가 비어 있음: 원문표기가 있으면 그것을 키워드로 쓰고 출처를 표시
        inner = surface
    for k in inner.split(', '):
        k = k.strip()
        if not k: continue
        if ':' in k:
            kw, kt = k.rsplit(':', 1)
            kws.append((kw.strip(), kt.strip()))
        else:
            kws.append((k, None))
    targets = [t.strip() for t in right.split(', ') if t.strip()]
    return surface, kws, targets, ('surface' if bracket_empty else 'bracket' if m else 'plain')

def main():
    if os.path.exists(OUT): os.remove(OUT)
    db = sqlite3.connect(OUT)
    db.executescript("""
    CREATE TABLE questions(
      qid TEXT PRIMARY KEY, session TEXT, number INTEGER, score INTEGER,
      form TEXT, qtype TEXT, question TEXT, answer INTEGER, n_options INTEGER);
    CREATE TABLE facts(
      fid INTEGER PRIMARY KEY AUTOINCREMENT,
      qid TEXT, session TEXT, number INTEGER, score INTEGER, qtype TEXT,
      origin TEXT, opt_idx INTEGER, is_answer INTEGER,
      surface TEXT, clue TEXT, clue_type TEXT, clue_src TEXT,
      target_raw TEXT, target TEXT,
      t_state TEXT, t_period TEXT, t_ruler TEXT, t_year INTEGER, t_rest TEXT);
    CREATE TABLE parse_errors(session TEXT, number INTEGER, origin TEXT, idx INTEGER, raw TEXT, reason TEXT);
    CREATE TABLE unanalyzed(session TEXT, number INTEGER, qtype TEXT, origin TEXT, idx INTEGER, raw TEXT, reason TEXT);
    CREATE INDEX idx_facts_clue ON facts(clue);
    CREATE INDEX idx_facts_q ON facts(qid);
    """)
    nq = nf = 0
    for f in sorted(glob.glob(os.path.join(SRC, "*.json")),
                    key=lambda p: int(os.path.basename(p)[:-5])):
        sess = os.path.basename(f)[:-5]
        for q in json.load(open(f, encoding="utf-8")):
            qid = f"{sess}{int(q['number']):02d}"
            opts = q.get('options') or []
            db.execute("INSERT INTO questions VALUES(?,?,?,?,?,?,?,?,?)",
                (qid, sess, int(q['number']), int(q.get('score') or 0),
                 q.get('form'), q.get('type'), q.get('question'),
                 q.get('answer'), len(opts)))
            nq += 1
            groups = [('passage', q.get('passage-analyze') or []),
                      ('option',  q.get('analyze') or [])]
            for origin, arr in groups:
                for i, e in enumerate(arr):
                    raw = (e or "").strip()
                    r = split_entry(e)
                    if r is None:
                        reason = "빈 항목" if raw == "" else ("미분석(-)" if raw == "-" else "구분자 없음")
                        if reason == "구분자 없음":
                            db.execute("INSERT INTO parse_errors VALUES(?,?,?,?,?,?)",
                                       (sess, q['number'], origin, i, e, reason))
                        db.execute("INSERT INTO unanalyzed VALUES(?,?,?,?,?,?,?)",
                                   (sess, q['number'], q.get('type'), origin, i, e, reason))
                        continue
                    surface, kws, targets, csrc = r
                    if not kws or not targets:
                        db.execute("INSERT INTO unanalyzed VALUES(?,?,?,?,?,?,?)",
                                   (sess, q['number'], q.get('type'), origin, i, e,
                                    "키워드 없음" if not kws else "답 없음"))
                        continue
                    oi = (i+1) if origin == 'option' else None
                    isans = 1 if (origin == 'option' and q.get('answer') == i+1) else 0
                    for kw, kt in kws:
                        for t in targets:
                            st, pe, ru, yr, rest = parse_target(t)
                            db.execute("""INSERT INTO facts
                              (qid,session,number,score,qtype,origin,opt_idx,is_answer,
                               surface,clue,clue_type,clue_src,target_raw,target,
                               t_state,t_period,t_ruler,t_year,t_rest)
                              VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                              (qid, sess, q['number'], int(q.get('score') or 0), q.get('type'),
                               origin, oi, isans, surface, kw, kt, csrc,
                               " - ".join([surface, ", ".join(targets)]), t,
                               st, pe, ru, yr, rest or None))
                            nf += 1
    db.commit()
    print(f"questions {nq}건 / facts {nf}건")
    print("parse_errors:", db.execute("select count(*) from parse_errors").fetchone()[0])
    for reason, n in db.execute("select reason,count(*) from unanalyzed group by reason order by 2 desc"):
        print(f"  미수록 {reason}: {n}")
    db.close()
    print("->", OUT)

if __name__ == "__main__":
    main()
