#!/usr/bin/env python3
"""Build the keytest table from sessions analyze/result fields."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from create_newwords_table import ensure_newwords_schema
from populate_newwords import (
    AGE_LIST_PATH,
    KEY_AGE_PATH,
    KEYWORD_TYPES_PATH,
    TIMETABLE_PATH,
    collect_sub_eras,
    load_json,
    parse_era,
)


def split_parts(text: str) -> list[str]:
    return [part.strip().replace("_", " ") for part in str(text).split(",") if part.strip()]


def parse_json_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
    except (json.JSONDecodeError, TypeError):
        return []
    if not isinstance(parsed, list):
        return []
    return [str(item) for item in parsed]


def merge_era_tuples(existing_tuples: list[tuple[str, str, str]], new_tuple: tuple[str, str, str]) -> None:
    new_era, new_sub, new_det = new_tuple
    for i, (ex_era, ex_sub, ex_det) in enumerate(existing_tuples):
        if ex_era == new_era:
            merged_sub = ex_sub
            if not ex_sub and new_sub:
                merged_sub = new_sub
            elif ex_sub and new_sub and len(new_sub) > len(ex_sub):
                merged_sub = new_sub

            merged_det = ex_det
            if not ex_det and new_det:
                merged_det = new_det
            elif ex_det and new_det and len(new_det) > len(ex_det):
                merged_det = new_det

            existing_tuples[i] = (ex_era, merged_sub, merged_det)
            return

    existing_tuples.append(new_tuple)


def update_year(current: str, new_year: str) -> str:
    if not new_year or "UNKNOWN_ERA" in new_year:
        return current
    if not current or current == new_year:
        return new_year or current
    if new_year in current:
        return current
    if current in new_year:
        return new_year
    return current


def normalize_keytype_value(value: str) -> str:
    text = value.strip()
    if text.endswith("-시기"):
        return text[:-3]
    return text


def strip_times_key_suffix(text: str, times_keys: list[str]) -> tuple[str, str]:
    normalized = text.strip().replace("_", " ")
    for suffix in sorted(times_keys, key=len, reverse=True):
        if normalized.endswith(suffix):
            stripped = normalized[: -len(suffix)].strip()
            if stripped:
                return stripped, suffix
    return normalized, ""


def main() -> None:
    parser = argparse.ArgumentParser(description="Build keytest from sessions analyze/result fields")
    parser.add_argument(
        "--db",
        default="database/korean-history.db",
        help="SQLite database path (default: database/korean-history.db)",
    )
    parser.add_argument(
        "--table",
        default="keytest",
        help="Target table name (default: keytest)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    db_path = repo_root / args.db
    age_list = load_json(repo_root / AGE_LIST_PATH)
    keyword_types = load_json(repo_root / KEYWORD_TYPES_PATH)
    times_keys = [str(item).strip() for item in keyword_types.get("times-key", []) if str(item).strip()]
    timetable_data = load_json(repo_root / TIMETABLE_PATH)
    sub_eras = collect_sub_eras(timetable_data)
    key_age_data = load_json(repo_root.parent / KEY_AGE_PATH)
    key_age_map = {}
    for item in key_age_data:
        nation = str(item.get("name", "")).strip()
        if nation:
            key_age_map[nation] = [str(child.get("name", "")).strip() for child in item.get("children", []) if str(child.get("name", "")).strip()]

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute(f"DROP TABLE IF EXISTS {args.table}")
        ensure_newwords_schema(cur, args.table)

        cur.execute(
            """
            SELECT id, type, answer,
                   passage_result, passage_analyze, passage_result_detail,
                   option_result, option_analyze, option_result_detail
            FROM sessions
            """
        )
        rows = cur.fetchall()

        keyword_to_desc_items: dict[str, list[str]] = defaultdict(list)
        keyword_to_desc_seen: dict[str, set[str]] = defaultdict(set)
        keyword_to_desc_index: dict[str, dict[str, int]] = defaultdict(dict)
        keyword_to_types: dict[str, list[str]] = defaultdict(list)
        keyword_to_part_scores: dict[str, list[list[str]]] = defaultdict(list)
        keyword_to_qref: dict[str, set[str]] = defaultdict(set)
        keyword_to_ref: dict[str, set[str]] = defaultdict(set)
        keyword_to_scores: dict[str, list[str]] = defaultdict(list)
        keyword_to_keytypes: dict[str, set[str]] = defaultdict(set)
        keyword_to_era_tuples: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
        keyword_to_years: dict[str, str] = defaultdict(str)
        keyword_to_era_script: dict[str, set[str]] = defaultdict(set)
        keyword_to_raw_variants: dict[str, set[str]] = defaultdict(set)
        desc_to_parent_keywords: dict[str, set[str]] = defaultdict(set)
        desc_to_time_sources: dict[str, list[str]] = defaultdict(list)
        all_keywords: set[str] = set()

        def add_description(keyword: str, description: str, row_type: str, score: str) -> None:
            if not description:
                return
            normalized_description, times_suffix = strip_times_key_suffix(description, times_keys)
            if row_type:
                keyword_to_keytypes[normalized_description].add(normalize_keytype_value(row_type))
            if times_suffix:
                keyword_to_era_script[normalized_description].add(times_suffix)
                keyword_to_raw_variants[normalized_description].add(description.strip().replace("_", " "))
            desc_to_parent_keywords[normalized_description].add(keyword)
            if description not in keyword_to_desc_seen[keyword]:
                keyword_to_desc_seen[keyword].add(description)
                keyword_to_desc_index[keyword][description] = len(keyword_to_desc_items[keyword])
                keyword_to_desc_items[keyword].append(description)
                keyword_to_types[keyword].append(row_type or "")
                keyword_to_part_scores[keyword].append([])
            desc_index = keyword_to_desc_index[keyword][description]
            keyword_to_part_scores[keyword][desc_index].append(score)

        def apply_time_info(keyword: str, source_text: str, allow_partial_years: bool = False) -> None:
            if not source_text:
                return
            parsed, info = parse_era(source_text.replace("_", " "), age_list, key_age_map, sub_eras)
            if not parsed:
                return
            if info and not (allow_partial_years and re.search(r"\d", info)):
                return
            remaining_text = info
            last_valid_era = ""

            p_era, p_sub, p_det = parsed
            merge_era_tuples(keyword_to_era_tuples[keyword], (p_era or "", p_sub or "", p_det or ""))
            last_valid_era = p_era or ""

            while remaining_text:
                parsed_remaining, info_remaining = parse_era(remaining_text, age_list, key_age_map, sub_eras)
                if parsed_remaining:
                    r_era, r_sub, r_det = parsed_remaining
                    final_r_era = r_era or last_valid_era or ""
                    if r_era:
                        last_valid_era = r_era
                    merge_era_tuples(keyword_to_era_tuples[keyword], (final_r_era, r_sub or "", r_det or ""))
                    remaining_text = info_remaining
                else:
                    break

            if remaining_text and re.search(r"\d", remaining_text):
                years_val = remaining_text.replace("UNKNOWN_ERA: ", "").strip()
                keyword_to_years[keyword] = update_year(keyword_to_years[keyword], years_val)

        def remember_time_source(description: str, row_type: str, detail_text: str, fallback_text: str) -> None:
            if not description or not row_type.endswith("-시기"):
                return
            normalized_description, _ = strip_times_key_suffix(description, times_keys)
            source_text = detail_text.strip() if detail_text and detail_text.strip() else fallback_text.strip()
            if source_text:
                desc_to_time_sources[normalized_description].append(source_text.replace("_", " "))

        def remember_result_time_source(result_text: str, detail_text: str) -> None:
            if not result_text:
                return
            normalized_result, times_suffix = strip_times_key_suffix(result_text, times_keys)
            if not normalized_result or not times_suffix:
                return
            source_text = detail_text.strip() if detail_text and detail_text.strip() else result_text.strip()
            if source_text:
                desc_to_time_sources[normalized_result].append(source_text.replace("_", " "))
                keyword_to_era_script[normalized_result].add(times_suffix)
                keyword_to_raw_variants[normalized_result].add(result_text.strip().replace("_", " "))
                apply_time_info(
                    normalized_result,
                    source_text.replace("_", " "),
                    allow_partial_years=bool(detail_text and detail_text.strip()),
                )

        for (
            row_id,
            row_type,
            answer_raw,
            p_result_raw,
            p_analyze_raw,
            p_detail_raw,
            o_result_raw,
            o_analyze_raw,
            o_detail_raw,
        ) in rows:
            try:
                parsed_answer = int(answer_raw) if answer_raw is not None else None
            except (TypeError, ValueError):
                parsed_answer = None

            field_pairs = (
                (p_result_raw, p_analyze_raw, p_detail_raw, keyword_to_qref, True),
                (o_result_raw, o_analyze_raw, o_detail_raw, keyword_to_ref, False),
            )
            for result_raw, analyze_raw, detail_raw, ref_bucket, is_passage in field_pairs:
                result_arr = parse_json_list(result_raw)
                analyze_arr = parse_json_list(analyze_raw)
                detail_arr = parse_json_list(detail_raw)
                pair_count = min(len(result_arr), len(analyze_arr))

                for i in range(pair_count):
                    analyze_parts_raw = split_parts(analyze_arr[i])
                    detail_text = detail_arr[i] if i < len(detail_arr) else ""
                    result_text = result_arr[i].strip().replace("_", " ") if i < len(result_arr) and result_arr[i].strip() else ""
                    analyze_parts = []
                    for raw_keyword in analyze_parts_raw:
                        normalized_keyword, times_suffix = strip_times_key_suffix(raw_keyword, times_keys)
                        if not normalized_keyword:
                            continue
                        analyze_parts.append(normalized_keyword)
                        if times_suffix:
                            keyword_to_era_script[normalized_keyword].add(times_suffix)
                            keyword_to_raw_variants[normalized_keyword].add(raw_keyword.strip().replace("_", " "))
                            time_source = detail_text.strip() if detail_text and detail_text.strip() else result_text
                            if time_source:
                                apply_time_info(normalized_keyword, time_source, allow_partial_years=bool(detail_text and detail_text.strip()))
                    if not analyze_parts:
                        continue

                    result_parts = split_parts(result_arr[i])
                    score = "2" if is_passage else "1"
                    if not is_passage and parsed_answer is not None and i == parsed_answer - 1:
                        score = "3"
                    remember_result_time_source(result_arr[i].strip().replace("_", " "), detail_text)
                    for keyword in analyze_parts:
                        all_keywords.add(keyword)
                        ref_bucket[keyword].add(str(row_id))
                        keyword_to_scores[keyword].append(score)

                    if len(result_parts) == len(analyze_parts) and result_parts:
                        for keyword, desc in zip(analyze_parts, result_parts):
                            add_description(keyword, desc, row_type, score)
                            remember_time_source(desc, row_type or "", detail_text, desc)
                            if not is_passage and row_type == "시기":
                                has_detail = i < len(detail_arr) and detail_arr[i].strip()
                                time_source = detail_arr[i].strip() if has_detail else desc
                                apply_time_info(keyword, time_source, allow_partial_years=bool(has_detail))
                    elif result_arr[i].strip():
                        description = result_arr[i].strip().replace("_", " ")
                        for keyword in analyze_parts:
                            add_description(keyword, description, row_type, score)
                            remember_time_source(description, row_type or "", detail_text, description)
                            if not is_passage and row_type == "시기":
                                has_detail = i < len(detail_arr) and detail_arr[i].strip()
                                time_source = detail_arr[i].strip() if has_detail else description
                                apply_time_info(keyword, time_source, allow_partial_years=bool(has_detail))

        missing_desc_keywords = sorted(desc for desc in desc_to_parent_keywords if desc not in all_keywords)
        for desc in missing_desc_keywords:
            all_keywords.add(desc)
            keyword_to_desc_items[desc] = sorted(desc_to_parent_keywords.get(desc, set()))
            keyword_to_desc_seen[desc] = set(keyword_to_desc_items[desc])
            keyword_to_desc_index[desc] = {
                parent: idx for idx, parent in enumerate(keyword_to_desc_items[desc])
            }
            keyword_to_types[desc] = []
            keyword_to_part_scores[desc] = [[] for _ in keyword_to_desc_items[desc]]
            keyword_to_scores[desc] = []
            keyword_to_ref[desc] = set()
            keyword_to_qref[desc] = set()

            if desc in keyword_to_keytypes:
                candidate_types = sorted(keyword_to_keytypes[desc])
                keyword_to_keytypes[desc] = set(candidate_types)

            if desc_to_time_sources.get(desc):
                for source_text in desc_to_time_sources.get(desc, []):
                    apply_time_info(desc, source_text, allow_partial_years=True)

        for keyword in sorted(all_keywords):
            if keyword in missing_desc_keywords:
                continue
            if desc_to_time_sources.get(keyword):
                for source_text in desc_to_time_sources.get(keyword, []):
                    apply_time_info(keyword, source_text, allow_partial_years=True)

        final_keyword_map: dict[str, str] = {}
        suppressed_keywords: set[str] = set()
        for keyword in sorted(all_keywords):
            has_time_sources = bool(desc_to_time_sources.get(keyword))
            if keyword_to_era_script.get(keyword) and not keyword_to_era_tuples.get(keyword) and not has_time_sources:
                raw_variants = sorted(keyword_to_raw_variants.get(keyword, set()))
                if raw_variants:
                    final_keyword_map[keyword] = raw_variants[0]
                    suppressed_keywords.add(keyword)
                    continue
            final_keyword_map[keyword] = keyword

        ordered_keywords = sorted(all_keywords, key=lambda kw: final_keyword_map[kw])
        cur.execute(f"DELETE FROM {args.table}")
        insert_rows = []
        for i, keyword in enumerate(ordered_keywords, start=1):
            final_keyword = final_keyword_map[keyword]
            descriptions = json.dumps(keyword_to_desc_items.get(keyword, []), ensure_ascii=False)
            ref_id = json.dumps(sorted(keyword_to_ref.get(keyword, set()), key=int), ensure_ascii=False)
            q_ref_id = json.dumps(sorted(keyword_to_qref.get(keyword, set()), key=int), ensure_ascii=False)
            scores = json.dumps(keyword_to_scores.get(keyword, []), ensure_ascii=False)
            types = json.dumps(keyword_to_types.get(keyword, []), ensure_ascii=False)
            part_score = json.dumps(keyword_to_part_scores.get(keyword, []), ensure_ascii=False)
            type_candidates = json.dumps(sorted(set(keyword_to_types.get(keyword, []))), ensure_ascii=False)
            keytype = json.dumps(sorted(keyword_to_keytypes.get(keyword, set())), ensure_ascii=False)
            era_tuples = keyword_to_era_tuples.get(keyword, [])
            era = json.dumps([t[0] for t in era_tuples], ensure_ascii=False)
            sub_era = json.dumps([t[1] for t in era_tuples], ensure_ascii=False)
            det_era = json.dumps([t[2] for t in era_tuples], ensure_ascii=False)
            years = keyword_to_years.get(keyword, "")
            era_script_values = [] if keyword in suppressed_keywords else sorted(keyword_to_era_script.get(keyword, set()))
            era_script = json.dumps(era_script_values, ensure_ascii=False)
            insert_rows.append(
                (
                    f"k{i:05d}",
                    final_keyword,
                    keytype,
                    descriptions,
                    ref_id,
                    q_ref_id,
                    scores,
                    types,
                    era,
                    sub_era,
                    det_era,
                    years,
                    era_script,
                    part_score,
                    type_candidates,
                )
            )
        cur.executemany(
            f"""
            INSERT INTO {args.table} (
                id, keyword, keytype, descriptions, ref_id, q_ref_id, scores, types,
                era, sub_era, det_era, years, era_script, part_score, type_candidates
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            insert_rows,
        )
        conn.commit()
        print(f"Built {args.table}: total={len(insert_rows)}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
