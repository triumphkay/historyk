#!/usr/bin/env python3
"""Populate the `links` column of an entities-like table.

sessions에 저장된 (힌트 키워드, 실마리 키워드) 쌍을 다시 훑어서, 힌트가
가리키는 실마리 키워드를 links로 연결한다. 오답 선택지의 힌트도 동일하게
처리되므로 "실마리"는 항상 "정답"을 뜻하지 않는다 — 힌트가 최종적으로
이어지는 대상 키워드일 뿐이다.
예: "예송논쟁"(힌트)이 "조선 현종"(실마리)을 가리킨다면,
    "예송논쟁".links += {"조선 현종"}
현재 단계에서는 이 방향(힌트 -> 실마리)만 저장하고, 역방향(실마리 -> 힌트)
정리는 나중에 별도로 진행한다.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import sqlite3
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from populate_newwords import collect_sub_eras, parse_era  # noqa: E402

DB_PATH = "database/korean-history.db"
KEYWORD_TYPES_PATH = "hardcodes/keyword-types.json"
TIMETABLE_PATH = "hardcodes/timetable.json"
AGE_LIST_PATH = "database/ref-timeline.json"
KEY_AGE_PATH = "app/assets/key-timeline.json"

_YEAR_SUFFIX_PATTERN = re.compile(r"^(.*\S)\s+(\d{1,4}년(?:\s\d{1,2}월)?(?:\s\d{1,2}일)?)$")


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_normalizer(known_types: set[str], age_list, key_age_map, sub_eras):
    def normalize_candidates(text: str) -> list[str]:
        """텍스트 하나를 최대 여러 개의 후보 키워드로 분해한다.
        예: "고려 무신집권기 명종 1174년"
            -> ["고려 명종", "고려 무신집권기"]  (연도는 버리고 국가+지도자, 국가+시기로 분해)
        분해할 게 없으면 원문 하나만 담긴 리스트를 반환한다."""
        if not text:
            return []
        value = text.strip().replace("_", " ")
        if not value:
            return []

        # "키워드:타입" -> "키워드"
        if ":" in value:
            base, _, tag = value.rpartition(":")
            if base and tag in known_types:
                value = base

        # "키워드 1232년" -> "키워드" (연도는 무시하고 실체만 맞춘다)
        m = _YEAR_SUFFIX_PATTERN.match(value)
        if m:
            base = m.group(1).strip()
            if base:
                value = base

        value = value.strip()
        if not value:
            return []

        # "국가 시기 지도자" 형태면 "국가 지도자" / "국가 시기"로 분해
        parsed, remaining = parse_era(value, age_list, key_age_map, sub_eras)
        if parsed and not remaining:
            era, sub_era, det_era = parsed
            candidates = []
            if era and det_era:
                candidates.append(f"{era} {det_era}".strip())
            if era and sub_era:
                candidates.append(f"{era} {sub_era}".strip())
            if candidates:
                return candidates

        return [value]

    return normalize_candidates


def iter_hint_clue_pairs(analyze_json: str, result_json: str):
    """(힌트 키워드, 실마리 키워드) 쌍을 yield한다. result_json은 그 문항
    선택지/지문의 정답 여부와 무관하게 힌트가 가리키는 키워드일 뿐이다."""
    if not analyze_json or not result_json:
        return
    try:
        analyzes = json.loads(analyze_json)
        results = json.loads(result_json)
    except (json.JSONDecodeError, TypeError):
        return

    for i in range(min(len(analyzes), len(results))):
        clue_raw = (results[i] or "").strip()
        hint_raw = (analyzes[i] or "").strip()
        if not clue_raw or not hint_raw:
            continue
        for clue_piece in clue_raw.split(","):
            clue_piece = clue_piece.strip()
            if not clue_piece:
                continue
            for hint_piece in hint_raw.split(","):
                hint_piece = hint_piece.strip()
                if not hint_piece:
                    continue
                # ">" 로 뭉친 인과관계 표기는 각각 별도 힌트로 분리
                for sub_hint in re.split(r"\s*>\s*", hint_piece):
                    sub_hint = sub_hint.strip()
                    if sub_hint:
                        yield sub_hint, clue_piece


def main() -> None:
    parser = argparse.ArgumentParser(description="Populate links (hint -> clue) between entities")
    parser.add_argument("--db", default=DB_PATH)
    parser.add_argument("--table", default="entities")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    keyword_types = load_json(repo_root / KEYWORD_TYPES_PATH)
    known_types = {t["title"] for t in keyword_types.get("type-set", []) if "title" in t}

    timetable_data = load_json(repo_root / TIMETABLE_PATH)
    sub_eras = collect_sub_eras(timetable_data)
    age_list = load_json(repo_root / AGE_LIST_PATH)
    key_age_data = load_json(repo_root.parent / KEY_AGE_PATH)
    key_age_map = {item["nation"]: item["list"] for item in key_age_data}

    normalize_candidates = build_normalizer(known_types, age_list, key_age_map, sub_eras)

    db_path = repo_root / args.db
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute(f"SELECT id, keyword, links FROM {args.table}")
    keyword_to_id: dict[str, str] = {}
    links_by_id: dict[str, set[str]] = {}
    for row_id, keyword, links_json in cur.fetchall():
        keyword_to_id[keyword] = row_id
        existing = set()
        if links_json:
            try:
                existing = {v.get("id") if isinstance(v, dict) else v for v in json.loads(links_json)}
            except (json.JSONDecodeError, TypeError):
                existing = set()
        links_by_id[row_id] = existing

    cur.execute(
        "SELECT id, passage_analyze, passage_result, option_analyze, option_result FROM sessions"
    )
    rows = cur.fetchall()

    pair_count = 0
    linked_count = 0
    decomposed_rescues = 0
    for _row_id, p_an, p_res, o_an, o_res in rows:
        for hint_raw, clue_raw in list(iter_hint_clue_pairs(p_an, p_res)) + list(
            iter_hint_clue_pairs(o_an, o_res)
        ):
            hint_candidates = normalize_candidates(hint_raw)
            clue_candidates = normalize_candidates(clue_raw)
            if not hint_candidates or not clue_candidates:
                continue
            # 힌트 쪽은 보통 단일 표현이므로 첫 후보만 쓴다.
            hint_kw = hint_candidates[0]
            hint_id = keyword_to_id.get(hint_kw)
            if not hint_id:
                continue

            pair_count += 1
            matched_any = False
            for clue_kw in clue_candidates:
                if clue_kw == hint_kw:
                    continue
                clue_id = keyword_to_id.get(clue_kw)
                if not clue_id:
                    continue
                matched_any = True
                # 지금 단계에서는 "힌트 -> 실마리" 방향만 저장한다.
                # "실마리 -> 힌트" 역방향 정리는 나중에 별도로 진행한다.
                if clue_id not in links_by_id[hint_id]:
                    links_by_id[hint_id].add(clue_id)
                    linked_count += 1
            if matched_any and len(clue_candidates) > 1:
                decomposed_rescues += 1

    id_to_keyword = {v: k for k, v in keyword_to_id.items()}
    update_sql = f"UPDATE {args.table} SET links = ? WHERE id = ?"
    updates = []
    for row_id, linked_ids in links_by_id.items():
        # 힌트로서 실제로 뭔가를 가리키는 키워드만 links를 기록한다.
        # 실마리로만 쓰인(=힌트 방향이 없는) 키워드는 links를 아예 건드리지 않는다.
        if not linked_ids:
            continue
        payload = [
            {"id": lid, "keyword": id_to_keyword.get(lid, "")}
            for lid in sorted(linked_ids)
        ]
        updates.append((json.dumps(payload, ensure_ascii=False), row_id))

    cur.executemany(update_sql, updates)
    conn.commit()
    conn.close()

    print(f"검토한 (힌트, 실마리) 쌍: {pair_count}")
    print(f"새로 추가된 링크(힌트 -> 실마리): {linked_count}")
    print(f"\"국가 시기 지도자\" 형태를 분해해서 매칭시킨 쌍: {decomposed_rescues}")
    print(f"links가 갱신된 키워드 행 수: {len(updates)}")


if __name__ == "__main__":
    main()
