# -*- coding: utf-8 -*-
"""카드·문제 데이터를 SQLite 한 파일로 만든다 -> data-pipeline/output/historyk.db
   원본은 파일(verified, all.csv, all_wrong.csv, distractors.json ...)이고 DB 는 매번 새로 만드는 결과물이다.
   학습 기록은 이 DB 에 넣지 않는다 (앱 쪽 DB 에서 card_id 로 연결)."""
# Final cards are authoritative after migration, including direct invocation of this old entry point.
from pathlib import Path as _Path
import os as _os, sys as _sys
_master_root = _Path(_os.environ.get('HISTORYK_PIPELINE', str(_Path(__file__).resolve().parents[2])))
if (_master_root / 'canonical/cards.sqlite3').exists():
    _sys.path.insert(0, str(_Path(__file__).resolve().parents[2] / 'canonical'))
    import store as _master
    _master.export(_master_root)
    print('카드 최종본에서 내보냈습니다. 옛 분석은 재적용하지 않았습니다.')
    raise SystemExit(0)

import sys, os, csv, json, sqlite3, hashlib, ast, re, shutil, subprocess, datetime, collections, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiz as Q
B = Q.B; D = f"{B}/sources/original"
OUT = f"{B}/output/historyk.db"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
# 마운트된 폴더에서는 sqlite 가 잠금을 못 걸어 "disk I/O error" 가 난다 -> 로컬에서 만들고 옮긴다
_fd, TMP = tempfile.mkstemp(prefix="historyk-", suffix=".db.building")
os.close(_fd)
db = sqlite3.connect(TMP)
db.executescript("""
CREATE TABLE requirements (req TEXT, sub TEXT, question TEXT, PRIMARY KEY (req, sub));
CREATE TABLE cards (
  card_id TEXT PRIMARY KEY,          -- sha1('키워드|요구조건|정답') 앞 12자리. 실행할 때마다 같다
  keyword TEXT,                      -- 실체의 이름만 (훈련도감). 카드 앞면은 keyword + act
  act TEXT,                          -- 그 카드가 묻는 행위 (창설·제정·편찬 …). 없으면 NULL. 카드 신원에는 안 들어간다
  type TEXT, type_sub TEXT,
  req TEXT, sub TEXT, answer TEXT,
  question TEXT,                     -- 글자 문제 질문 (키워드 타입 규칙 적용)
  question_image TEXT,               -- 사진 문제 질문
  date TEXT, form TEXT, image_id TEXT,
  in_answer_deck INTEGER,            -- 정답덱(지문·정답 선택지)에 있나
  in_wrong_pool INTEGER,             -- 오답풀(오답 선택지)에 있나
  exam_count INTEGER,                -- 나온 자리 수 (정답 쪽 + 오답 쪽)
  answer_count INTEGER,              -- 그중 정답 쪽
  first_session INTEGER, last_session INTEGER,
  pool_status TEXT,                  -- 오답 풀 상태: 자동 / 검토 필요 / 확인 / NULL(풀 없음)
  importance REAL,                   -- 중요도 = Σ(자리 가중치 × 최근성 × 배점) × (1 + 0.1 × 회차 수). IMPORTANCE 참고
  tier TEXT,                         -- 학습등급: 필수 / 참고 (참고 = 오답 보기에 한 문항에서만 나온 키워드)
  excluded TEXT                      -- 학습제외 사유. 값이 있으면 문제로 내지 않는다 (NULL 이면 학습 대상)
);
CREATE TABLE card_answers (card_id TEXT, part TEXT, question TEXT, PRIMARY KEY (card_id, part));
CREATE TABLE distractors (card_id TEXT, shown_answer TEXT, rank INTEGER, option TEXT, source TEXT,
  PRIMARY KEY (card_id, shown_answer, rank));
CREATE TABLE exam_questions (session INTEGER, qnum INTEGER, score INTEGER, form TEXT, asks TEXT,
  question TEXT, passage TEXT, options TEXT, answer INTEGER,   -- passage·options 는 JSON 배열
  PRIMARY KEY (session, qnum));
CREATE TABLE card_sources (card_id TEXT, map_id TEXT, session INTEGER, qnum INTEGER,
  slot INTEGER,                      -- 0 = 지문, 1~5 = 선택지 번호
  side TEXT,                         -- 정답 / 오답 (정답 선택지·지문이면 정답)
  hint TEXT, PRIMARY KEY (card_id, map_id));
CREATE TABLE images (image_id TEXT PRIMARY KEY, name TEXT, file TEXT, occurrences INTEGER);
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX idx_cards_req ON cards(req, sub);
CREATE INDEX idx_cards_imp ON cards(importance DESC);
CREATE INDEX idx_cards_tier ON cards(tier, excluded);
CREATE INDEX idx_sources_q ON card_sources(session, qnum);
""")
# 중요도 — 카드가 나온 자리마다 더한다
IMPORTANCE = {"정답": 1.0, "오답": 0.5,        # 자리 가중치: 지문·정답 선택지 / 오답 선택지
              "latest": 77, "half_life": 20,  # 최근성: 77회 1.0, 20회 전이면 0.5
              "session_bonus": 0.1}           # 회차 가점: × (1 + 0.1 × 나온 회차 수) — 여러 회차에 꾸준히 나올수록 우대
def recency(sess): return 0.5 ** ((IMPORTANCE["latest"] - sess) / IMPORTANCE["half_life"])
cid = lambda k: hashlib.sha1(k.encode("utf-8")).hexdigest()[:12]
# 요구조건 기준표
for (r, s), q in Q.ASK.items(): db.execute("INSERT INTO requirements VALUES (?,?,?)", (r, s, q))
# 사진
IMG = {}
for r in csv.DictReader(open(f"{B}/sources/images/IMAGE_MAP.csv", encoding="utf-8-sig")):
    iid = cid("img|" + r["유물명"]); IMG[r["대표파일"]] = iid
    db.execute("INSERT INTO images VALUES (?,?,?,?)", (iid, r["유물명"], r["대표파일"], int(r["출현수"] or 0)))
# 기출 문항
def lst(v):
    if isinstance(v, list): return v
    try: return ast.literal_eval(v)
    except Exception: return [str(v)]
VER = {}
for s in range(57, 78):
    raw = {str(q["number"]): q for q in json.load(open(f"{D}/{s}.json", encoding="utf-8"))}
    for v in json.load(open(f"{B}/analysis/verified/{s}.json", encoding="utf-8")):
        VER[(s, v["number"])] = v; r = raw.get(str(v["number"]), {})
        db.execute("INSERT INTO exam_questions VALUES (?,?,?,?,?,?,?,?,?)",
                   (s, v["number"], int(v.get("score") or 0), v.get("form"), v.get("asks"), r.get("question", ""),
                    json.dumps(lst(r.get("passage-origin", [])), ensure_ascii=False),
                    json.dumps(lst(r.get("options", [])), ensure_ascii=False), int(r.get("answer") or 0)))
def hint(m):
    s, q, o, p = int(m[:2]), int(m[2:4]), int(m[4]), int(m[5:7])
    v = VER.get((s, q)) or {}
    if o == 0:
        ps = v.get("passage", []); return ps[p - 1]["hint"] if 0 < p <= len(ps) else ""
    return next((x["hint"] for x in v.get("options", []) if x["n"] == o), "")
# 카드 — 정답덱과 오답풀에 같은 사실(키워드|행위|요구조건|정답)이 있으면 한 장으로 합친다
C = collections.OrderedDict()
for deck, f in (("정답", "all.csv"), ("오답", "all_wrong.csv")):
    for r in csv.DictReader(open(f"{D}/{f}", encoding="utf-8-sig")):
        k = Q.card_key(r)
        e = C.setdefault(k, {"row": r, "maps": {}, "decks": set()})
        e["decks"].add(deck)
        for m in r["매핑 ID"].split(): e["maps"].setdefault(m, deck)
SCORE = {(v["number"], s): int(v.get("score") or 1) for s in range(57, 78)
         for v in json.load(open(f"{B}/analysis/verified/{s}.json", encoding="utf-8"))}
nd = 0
for k, e in C.items():
    r = e["row"]; i = cid(k); t = r["타입"] or ""
    card = {"키워드": r["키워드"], "행위": r.get("행위") or "", "타입": t, "요구조건": r["요구조건"], "세부": r["세부"] or "-", "정답": r["정답"], "매핑 ID": " ".join(e["maps"])}
    sess = sorted(int(m[:2]) for m in e["maps"]) or [None]   # 손으로 더한 카드는 출처가 없다
    pe = Q.DIST.get(k)
    db.execute("INSERT INTO cards VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
               (i, r["키워드"], r.get("행위") or None, t.split(">")[0] if t else None, t.split(">")[1] if ">" in t else None,
                r["요구조건"], r["세부"] or "-", r["정답"], Q.ask(card, "text"), Q.ask(card, "image"),
                r["연월일"] or None, r.get("출제형태") or "텍스트만", IMG.get(r.get("이미지") or ""),
                int("정답" in e["decks"]), int("오답" in e["decks"]), len(e["maps"]),
                sum(1 for d in e["maps"].values() if d == "정답"), sess[0], sess[-1], pe["상태"] if pe else None,
                round(sum(IMPORTANCE[d] * recency(int(m[:2])) * SCORE.get((int(m[2:4]), int(m[:2])), 1)
                          for m, d in e["maps"].items()) * (1 + IMPORTANCE["session_bonus"] * len(set(sess))), 3),
                e["row"].get("학습등급") or "필수", e["row"].get("학습제외") or None))
    for part in Q.parts(r["정답"]):
        db.execute("INSERT INTO card_answers VALUES (?,?,?)", (i, part, Q.ask(card, "text", shown_ans=part)))
    for m, d in e["maps"].items():
        db.execute("INSERT INTO card_sources VALUES (?,?,?,?,?,?,?)", (i, m, int(m[:2]), int(m[2:4]), int(m[4]), d, hint(m)))
    if pe:
        nd += 1
        for a, xs in pe["보기"].items():
            for n, (x, src) in enumerate(xs, 1):
                db.execute("INSERT INTO distractors VALUES (?,?,?,?,?)", (i, a, n, x, src))
try: commit = subprocess.run(["git", "-C", f"{B}/..", "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
except Exception: commit = ""
cnt = lambda t: db.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
meta = {"built_at": datetime.datetime.now().isoformat(timespec="seconds"), "git_commit": commit, "sessions": "57-77",
        "schema_version": "4", "importance_rule": json.dumps(IMPORTANCE, ensure_ascii=False)}
for t in ("cards", "card_answers", "distractors", "exam_questions", "card_sources", "images", "requirements"): meta[f"count_{t}"] = str(cnt(t))
for kk, v in meta.items(): db.execute("INSERT INTO meta VALUES (?,?)", (kk, v))
db.commit(); db.close()
# 2026-10-19: 맨 위 가드를 못 지나오는 경우(이 파일을 모듈로 import 하면 SystemExit 가
#   삼켜질 수 있다)를 대비해 쓰기 직전에 한 번 더 막는다. 2026-10-19 에 실제로 한 번 밟았다 —
#   canonical 이 원본인데 CSV 로 다시 만든 historyk.db(카드 2,635장, 질문 옛 문구)가 덮였다.
#   canonical/cards.sqlite3 이 있으면 output/historyk.db 는 store.export() 만 만든다.
if (_master_root / 'canonical/cards.sqlite3').exists():
    os.unlink(TMP)
    raise SystemExit('카드 최종본(canonical/cards.sqlite3)이 있습니다. '
                     'output/historyk.db 는 store.export() 로만 만듭니다. 덮지 않았습니다.')
shutil.move(TMP, OUT)
a = sum(1 for e in C.values() if "정답" in e["decks"]); w = sum(1 for e in C.values() if "오답" in e["decks"])
print(f"historyk.db: 카드 {len(C)}장 (정답덱 {a} · 오답풀 {w} · 둘 다 {a + w - len(C)}) / 오답 풀 있는 카드 {nd} / "
      f"기출 {meta['count_exam_questions']}문항 / 사진 {meta['count_images']}장")
