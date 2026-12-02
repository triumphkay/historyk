# 검토 웹(G-2): output/historyk.db 를 읽기 전용으로 열어 카드 목록과 카드 상세를 JSON 으로 낸다.
# SQLite 는 마운트 폴더에서 임시 파일을 못 지우므로 immutable 로 연다. 판정은 웹(lib/cards.ts)이 json 에서 붙인다.
import sqlite3, json, sys, collections
db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro&immutable=1", uri=True)
db.row_factory = sqlite3.Row
Q = lambda s: [dict(r) for r in db.execute(s)]
G = collections.defaultdict
# 정답마다 한 줄. 복수 정답 카드(multi)를 한 장으로 묶는 것과 판정 키(reviewKey)는 lib/cards.ts 가 한다 (HANDOFF H-4·H-6)
rows = Q("""
SELECT c.card_id AS id, c.kind, c.form, c.keyword, c.act, c.front_a AS frontA, c.cond, c.category, c.excluded, c.no_quiz AS noQuiz,
       c.importance, c.exam_count AS examCount, c.text_card AS textCard, c.multi, a.ord, a.answer, a.display, a.question, a.question_source AS questionSource,
       a.asked, a.year_only AS yearOnly, a.dates, a.sources AS answerSources, a.review_key AS reviewKey,
       (SELECT group_concat(text, ' / ') FROM card_front_b b WHERE b.card_id = c.card_id) AS frontB,
       (SELECT json_group_array(reason) FROM review r WHERE r.card_id = c.card_id AND r.answer = a.answer) AS reasons,
       (SELECT min(priority) FROM review r WHERE r.card_id = c.card_id AND r.answer = a.answer) AS priority   -- 검토 우선순위 1·2 (H-5). 한 정답의 줄은 모두 같은 값
FROM cards c JOIN card_answers a USING (card_id) ORDER BY c.card_id, a.ord""")
# 교차 검증 (HANDOFF H-8, PROJECT.md 8장 36번): review_key 마다 rank 1 큰 문제 · 2 한쪽이라도 문제를 적음 · 3 astra·Claude 모두 문제 없음.
# 표가 없는 옛 DB 에서는 cross 가 모두 null 이고 hasCross 가 false 다
has_cross = db.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'crosscheck'").fetchone() is not None
cross = {x.pop("review_key"): x for x in Q("SELECT * FROM crosscheck")} if has_cross else {}
for x in cross.values(): x["qids"] = [q for q in (x["qids"] or "").split(",") if q]
for r in rows:
    r["reasons"] = [w for w in json.loads(r["reasons"]) if w is not None]
    r["asked"] = bool(r["asked"]); r["yearOnly"] = bool(r["yearOnly"]); r["multi"] = bool(r["multi"]); r["dates"] = json.loads(r["dates"] or "[]"); r["answerSources"] = json.loads(r["answerSources"] or "[]")
    r["cross"] = cross.get(r["reviewKey"])
detail = G(lambda: dict(frontB=[], sources=[], images=[], accept=G(list), options=G(list), year=G(dict), yearOptions=G(list)))
for r in Q("SELECT * FROM card_front_b ORDER BY card_id, ord"): detail[r["card_id"]]["frontB"].append(r["text"])
for r in Q("SELECT * FROM card_sources ORDER BY card_id, exam, no, place, line, step"):
    cid = r.pop("card_id"); detail[cid]["sources"].append(r)
for r in Q("SELECT * FROM card_images ORDER BY card_id, file"): detail[r["card_id"]]["images"].append(r["file"])
for r in Q("SELECT * FROM card_accept"): detail[r["card_id"]]["accept"][r["answer"]].append(r["accept"])
for r in Q("SELECT * FROM distractors ORDER BY card_id, answer, rank"):
    detail[r["card_id"]]["options"][r["answer"]].append(dict(name=r["option"], display=r["display"], source=r["source"]))
for r in Q("SELECT * FROM year_questions"): detail[r["card_id"]]["year"][r["answer"]] = dict(question=r["question"], date=r["date"], display=r["display"])
for r in Q("SELECT * FROM year_options ORDER BY card_id, answer, rank"):
    detail[r["card_id"]]["yearOptions"][r["answer"]].append(dict(date=r["date"], display=r["display"], source=r["source"]))
json.dump(dict(rows=rows, detail=detail, hasCross=has_cross), sys.stdout, ensure_ascii=False)
