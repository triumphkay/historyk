# -*- coding: utf-8 -*-
"""카드 합치기 (2026-10-20, K 승인).

   store.save() 는 기존 카드를 갱신만 한다. 같은 사실이 두 키워드로 갈라져 있을 때
   한쪽 이름으로 모으려면 UNIQUE(keyword,act,req,answer) 때문에 이름만 바꿀 수 없다.
   출처·정답조각·덱 행·검토 이력을 남는 카드로 옮기고 진 쪽 행을 지운다.

   쓰기 전에 canonical/cards.sqlite3 를 백업해 둘 것. 되돌리기는 백업 복원뿐이다.

   사용: python3 canonical/merge_cards.py <남길 card_id> <합칠 card_id> [메모]
"""
import json, sys, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import store

IMPORTANCE = {"정답": 1.0, "오답": 0.5, "latest": 77, "half_life": 20, "session_bonus": 0.1}
def recency(s): return 0.5 ** ((IMPORTANCE["latest"] - s) / IMPORTANCE["half_life"])


def recount(db, cid):
    """출처를 다시 세어 exam_count·answer_count·first/last·importance 를 맞춘다."""
    rows = db.execute("""select cs.side, cs.session, ifnull(q.score,1) score
                         from card_sources cs left join exam_questions q
                           on q.session=cs.session and q.qnum=cs.qnum
                        where cs.card_id=?""", (cid,)).fetchall()
    if not rows:
        return
    total = sum(IMPORTANCE.get(r["side"], 0.5) * recency(r["session"]) * r["score"] for r in rows)
    sessions = {r["session"] for r in rows}
    imp = total * (1 + IMPORTANCE["session_bonus"] * len(sessions))
    db.execute("""update cards set exam_count=?, answer_count=?, first_session=?, last_session=?,
                                   importance=? where card_id=?""",
               (len(rows), sum(1 for r in rows if r["side"] == "정답"),
                min(sessions), max(sessions), round(imp, 4), cid))


def merge(root, winner, loser, note=""):
    with store.locked(root), store.connect(root) as db:
        db.execute("begin immediate")
        w = db.execute("select * from cards where card_id=?", (winner,)).fetchone()
        l = db.execute("select * from cards where card_id=?", (loser,)).fetchone()
        if not w or not l:
            raise ValueError("카드를 찾을 수 없습니다.")
        if w["req"] != l["req"] or w["answer"] != l["answer"]:
            raise ValueError("요구조건과 정답이 같은 카드끼리만 합칩니다: "
                             f"{w['req']}/{w['answer']} vs {l['req']}/{l['answer']}")
        before = {"winner": dict(w), "loser": dict(l),
                  "loser_sources": [dict(r) for r in db.execute(
                      "select * from card_sources where card_id=?", (loser,))],
                  "loser_review": json.loads(db.execute(
                      "select payload from reviews where card_id=?", (loser,)).fetchone()[0])}
        # 출처: map_id 가 겹치면 이미 같은 자리이므로 버린다
        db.execute("update or ignore card_sources set card_id=? where card_id=?", (winner, loser))
        db.execute("delete from card_sources where card_id=?", (loser,))
        # 정답 조각: 남는 카드 질문 기준으로 다시 만든다
        db.execute("delete from card_answers where card_id=?", (loser,))
        # 오답: 자리가 늘었으니 다시 봐야 한다
        db.execute("delete from distractors where card_id=?", (loser,))
        db.execute("update cards set pool_status='검토 필요' where card_id=?", (winner,))
        # 덱 행: 진 쪽 자리를 남는 카드 값으로 바꾼다
        wv = store.values(dict(w))
        for r in db.execute("select * from deck_rows where card_id=?", (loser,)).fetchall():
            item = json.loads(r["row_json"]); item.update(wv)
            db.execute("update deck_rows set card_id=?, row_json=? where deck=? and position=?",
                       (winner, store.dumps(item), r["deck"], r["position"]))
        # 검토 메모·이력: 남는 카드 아래에 보존한다
        e = json.loads(db.execute("select payload from reviews where card_id=?", (winner,)).fetchone()[0])
        lo = before["loser_review"]
        head = f"[합침] '{l['keyword']}' 카드를 이 카드로 모았다 (출처 {l['exam_count']}개)."
        if note: head += " " + note
        e["note"] = head + ("\n" + (e.get("note") or "") if (e.get("note") or "").strip() else "")
        if (lo.get("note") or "").strip():
            e["note"] += f"\n─── 합친 카드 '{l['keyword']}' 의 메모 ───\n" + lo["note"]
        ev = {"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "operation": "merge_cards",
              "merged_from": loser, "merged_keyword": l["keyword"], "before": before, "note": note}
        e.setdefault("history", []).extend((lo.get("history") or []) + [ev])
        db.execute("update reviews set payload=? where card_id=?", (store.dumps(e), winner))
        db.execute("insert into edit_events(card_id,at,payload) values (?,?,?)",
                   (winner, ev["at"], store.dumps(ev)))
        db.execute("update edit_events set card_id=? where card_id=?", (winner, loser))
        db.execute("delete from reviews where card_id=?", (loser,))
        db.execute("delete from cards where card_id=?", (loser,))
        recount(db, winner)
        rev = db.execute("select value from master_meta where key='revision'").fetchone()[0]
        db.execute("update master_meta set value=? where key='revision'", (str(int(rev) + 1),))
        db.commit()
    store.export_unlocked(root)
    store.check(root)
    return {"winner": winner, "removed": loser, "revision": str(int(rev) + 1)}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    print(merge(root, sys.argv[1], sys.argv[2], " ".join(sys.argv[3:])))
