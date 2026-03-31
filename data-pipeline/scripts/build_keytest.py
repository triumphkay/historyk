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
    type_set = keyword_types.get("type-set", [])
    type_priority = {
        str(item.get("title", "")).strip(): idx
        for idx, item in enumerate(type_set)
        if str(item.get("title", "")).strip()
    }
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
            SELECT id, type, answer, actual_answer,
                   passage_result, passage_analyze, passage_result_detail,
                   option_result, option_analyze, option_result_detail
            FROM sessions
            """
        )
        rows = cur.fetchall()

        row_keys: set[tuple[str, str, str]] = set()
        row_to_qref: dict[tuple[str, str, str], set[str]] = defaultdict(set)
        row_to_ref: dict[tuple[str, str, str], set[str]] = defaultdict(set)
        row_to_scores: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        row_to_part_scores: dict[tuple[str, str, str], list[str]] = defaultdict(list)
        row_to_era_tuples: dict[tuple[str, str, str], list[tuple[str, str, str]]] = defaultdict(list)
        row_to_years: dict[tuple[str, str, str], str] = defaultdict(str)
        row_to_era_script: dict[tuple[str, str, str], set[str]] = defaultdict(set)
        row_to_raw_variants: dict[tuple[str, str, str], set[str]] = defaultdict(set)
        all_keywords: set[str] = set()

        def apply_time_info(row_key: tuple[str, str, str], source_text: str, allow_partial_years: bool = False) -> None:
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
            merge_era_tuples(row_to_era_tuples[row_key], (p_era or "", p_sub or "", p_det or ""))
            last_valid_era = p_era or ""

            while remaining_text:
                parsed_remaining, info_remaining = parse_era(remaining_text, age_list, key_age_map, sub_eras)
                if parsed_remaining:
                    r_era, r_sub, r_det = parsed_remaining
                    final_r_era = r_era or last_valid_era or ""
                    if r_era:
                        last_valid_era = r_era
                    merge_era_tuples(row_to_era_tuples[row_key], (final_r_era, r_sub or "", r_det or ""))
                    remaining_text = info_remaining
                else:
                    break

            if remaining_text and re.search(r"\d", remaining_text):
                years_val = remaining_text.replace("UNKNOWN_ERA: ", "").strip()
                row_to_years[row_key] = update_year(row_to_years[row_key], years_val)

        for (
            row_id,
            row_type,
            answer_raw,
            actual_answer_raw,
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

            actual_answer_numbers: set[int] = set()
            try:
                parsed_actual_answer = json.loads(actual_answer_raw) if actual_answer_raw else []
            except (TypeError, ValueError, json.JSONDecodeError):
                parsed_actual_answer = []
            if isinstance(parsed_actual_answer, list):
                for value in parsed_actual_answer:
                    try:
                        actual_answer_numbers.add(int(value))
                    except (TypeError, ValueError):
                        continue

            field_pairs = (
                (p_result_raw, p_analyze_raw, p_detail_raw, row_to_qref, True),
                (o_result_raw, o_analyze_raw, o_detail_raw, row_to_ref, False),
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
                    if not analyze_parts:
                        continue

                    result_parts = split_parts(result_arr[i])
                    score = "3" if is_passage else "1"
                    if not is_passage and actual_answer_numbers:
                        if (i + 1) in actual_answer_numbers:
                            score = "2"
                    elif not is_passage and parsed_answer is not None and i == parsed_answer - 1:
                        score = "2"
                    if len(result_parts) == len(analyze_parts) and result_parts:
                        pairs = zip(analyze_parts, result_parts)
                    elif result_arr[i].strip():
                        description = result_arr[i].strip().replace("_", " ")
                        pairs = ((keyword, description) for keyword in analyze_parts)
                    else:
                        pairs = ()

                    for raw_keyword, desc in pairs:
                        if not desc:
                            continue
                        keyword, keyword_times_suffix = strip_times_key_suffix(raw_keyword, times_keys)
                        description = desc.strip().replace("_", " ")
                        row_key = (keyword, row_type or "", description)
                        row_keys.add(row_key)
                        all_keywords.add(keyword)
                        row_to_scores[row_key].append(score)
                        row_to_part_scores[row_key].append(score)
                        ref_bucket[row_key].add(str(row_id))
                        if keyword_times_suffix:
                            row_to_era_script[row_key].add(keyword_times_suffix)
                            row_to_raw_variants[row_key].add(raw_keyword.strip().replace("_", " "))
                        time_source = detail_text.strip() if detail_text and detail_text.strip() else description
                        if keyword_times_suffix and time_source:
                            apply_time_info(row_key, time_source, allow_partial_years=bool(detail_text and detail_text.strip()))
                        if row_type == "시기" and time_source:
                            apply_time_info(row_key, time_source, allow_partial_years=bool(detail_text and detail_text.strip()))

        final_row_keyword: dict[tuple[str, str, str], str] = {}
        for row_key in sorted(row_keys):
            keyword, row_type, description = row_key
            if row_to_era_script.get(row_key) and not row_to_era_tuples.get(row_key):
                raw_variants = sorted(row_to_raw_variants.get(row_key, set()))
                if raw_variants:
                    final_row_keyword[row_key] = raw_variants[0]
                    continue
            final_row_keyword[row_key] = keyword

        grouped_rows: dict[tuple[str, str], list[tuple[str, str, str]]] = defaultdict(list)
        for row_key in row_keys:
            keyword, _, description = row_key
            grouped_rows[(final_row_keyword[row_key], description)].append(row_key)

        merged_rows = []
        for (final_keyword, description), grouped in grouped_rows.items():
            sorted_group = sorted(
                grouped,
                key=lambda rk: type_priority.get(rk[1], len(type_priority) + 1000),
            )
            representative = sorted_group[0]
            merged_type = representative[1]
            merged_type_candidates = sorted({rk[1] for rk in grouped if rk[1]}, key=lambda t: type_priority.get(t, len(type_priority) + 1000))
            merged_scores: list[str] = []
            merged_part_scores: list[str] = []
            merged_ref: set[str] = set()
            merged_qref: set[str] = set()
            merged_era_tuples: list[tuple[str, str, str]] = []
            merged_year = ""
            merged_era_script: set[str] = set()

            for rk in grouped:
                merged_scores.extend(row_to_scores.get(rk, []))
                merged_part_scores.extend(row_to_part_scores.get(rk, []))
                merged_ref.update(row_to_ref.get(rk, set()))
                merged_qref.update(row_to_qref.get(rk, set()))
                for era_tuple in row_to_era_tuples.get(rk, []):
                    merge_era_tuples(merged_era_tuples, era_tuple)
                merged_year = update_year(merged_year, row_to_years.get(rk, ""))
                merged_era_script.update(row_to_era_script.get(rk, set()))

            merged_rows.append(
                (
                    final_keyword,
                    merged_type,
                    description,
                    merged_type_candidates,
                    merged_scores,
                    merged_part_scores,
                    merged_ref,
                    merged_qref,
                    merged_era_tuples,
                    merged_year,
                    merged_era_script,
                )
            )

        ordered_merged_rows = sorted(merged_rows, key=lambda row: (row[0], type_priority.get(row[1], len(type_priority) + 1000), row[2]))
        cur.execute(f"DELETE FROM {args.table}")
        insert_rows = []
        for i, merged_row in enumerate(ordered_merged_rows, start=1):
            (
                final_keyword,
                row_type,
                description,
                merged_type_candidates,
                merged_scores,
                merged_part_scores,
                merged_ref,
                merged_qref,
                merged_era_tuples,
                merged_year,
                merged_era_script,
            ) = merged_row
            descriptions = description
            ref_id = json.dumps(sorted(merged_ref, key=int), ensure_ascii=False)
            q_ref_id = json.dumps(sorted(merged_qref, key=int), ensure_ascii=False)
            scores = json.dumps(merged_scores, ensure_ascii=False)
            types = row_type
            part_score = json.dumps(merged_part_scores, ensure_ascii=False)
            type_candidates = json.dumps(merged_type_candidates, ensure_ascii=False)
            normalized_row_type = normalize_keytype_value(row_type) if row_type else ""
            keytype = json.dumps(([normalized_row_type] if normalized_row_type else []), ensure_ascii=False)
            era_tuples = merged_era_tuples
            era = json.dumps([t[0] for t in era_tuples], ensure_ascii=False)
            sub_era = json.dumps([t[1] for t in era_tuples], ensure_ascii=False)
            det_era = json.dumps([t[2] for t in era_tuples], ensure_ascii=False)
            years = merged_year
            era_script_values = sorted(merged_era_script)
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
