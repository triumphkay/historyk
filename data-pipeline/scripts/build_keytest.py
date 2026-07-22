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


def split_manual_type(text: str, valid_types: set[str]) -> tuple[str, str]:
    normalized = text.strip().replace("_", " ")
    if ":" not in normalized:
        return normalized, ""
    left, right = normalized.rsplit(":", 1)
    candidate = right.strip()
    if candidate in valid_types:
        return left.strip(), normalize_keytype_value(candidate)
    return normalized, ""


def split_arrow_keyword(text: str) -> tuple[str, str]:
    normalized = text.strip().replace("_", " ")
    if ">" not in normalized:
        return "", normalized
    left, right = normalized.split(">", 1)
    return left.strip(), right.strip()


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
    type_set = keyword_types.get("type-set", [])
    type_priority = {
        str(item.get("title", "")).strip(): idx
        for idx, item in enumerate(type_set)
        if str(item.get("title", "")).strip()
    }
    valid_types = set(type_priority.keys())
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
        all_keywords: set[str] = set()
        keyword_to_keytypes: dict[str, set[str]] = defaultdict(set)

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
            parsed_answer = None
            if answer_raw is not None:
                try:
                    parsed_value = int(answer_raw)
                    if 1 <= parsed_value <= 5:
                        parsed_answer = parsed_value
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
                    analyze_parts = []
                    normalized_row_type = normalize_keytype_value(row_type or "")
                    for raw_keyword in analyze_parts_raw:
                        cleaned_keyword, manual_type = split_manual_type(raw_keyword, valid_types)
                        normalized_keyword = cleaned_keyword
                        if not normalized_keyword:
                            continue
                        analyze_parts.append(normalized_keyword)
                        if manual_type and manual_type != "시기":
                            keyword_to_keytypes[normalized_keyword].add(manual_type)
                    if not analyze_parts:
                        continue

                    result_parts = []
                    for raw_result_part in split_parts(result_arr[i]):
                        cleaned_result_part, manual_type = split_manual_type(raw_result_part, valid_types)
                        if cleaned_result_part:
                            result_parts.append(cleaned_result_part)
                            if normalized_row_type and normalized_row_type != "시기":
                                keyword_to_keytypes[cleaned_result_part].add(normalized_row_type)
                            if manual_type and manual_type != "시기":
                                keyword_to_keytypes[cleaned_result_part].add(manual_type)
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
                        cleaned_desc, desc_manual_type = split_manual_type(desc, valid_types)
                        arrow_left_raw, arrow_right_raw = split_arrow_keyword(raw_keyword)
                        arrow_left, left_manual_type = split_manual_type(arrow_left_raw, valid_types)
                        arrow_right, right_manual_type = split_manual_type(arrow_right_raw, valid_types)
                        main_source = arrow_right or (arrow_right_raw and arrow_right_raw.strip()) or split_manual_type(raw_keyword, valid_types)[0]
                        keyword = main_source.strip().replace("_", " ")
                        description = cleaned_desc.strip().replace("_", " ")
                        effective_row_type = desc_manual_type or (row_type or "")

                        if description and normalized_row_type and normalized_row_type != "시기":
                            keyword_to_keytypes[description].add(normalized_row_type)
                        for manual_keyword, manual_type in (
                            (keyword, right_manual_type),
                            (arrow_left, left_manual_type),
                            (description, desc_manual_type),
                        ):
                            if manual_keyword and manual_type and manual_type != "시기":
                                keyword_to_keytypes[manual_keyword].add(manual_type)

                        def register_row(row_keyword: str, row_type_value: str, row_description: str) -> None:
                            if not row_keyword or not row_description:
                                return
                            row_key = (row_keyword, row_type_value or "", row_description)
                            row_keys.add(row_key)
                            all_keywords.add(row_keyword)
                            row_to_scores[row_key].append(score)
                            row_to_part_scores[row_key].append(score)
                            ref_bucket[row_key].add(str(row_id))
                            time_source = detail_text.strip() if detail_text and detail_text.strip() else row_description
                            if row_type_value == "시기" and time_source:
                                apply_time_info(row_key, time_source, allow_partial_years=bool(detail_text and detail_text.strip()))

                        register_row(
                            keyword,
                            effective_row_type,
                            description,
                        )

                        if arrow_left and arrow_right:
                            register_row(
                                arrow_left,
                                "",
                                keyword,
                            )

        grouped_rows: dict[tuple[str, str], list[tuple[str, str, str]]] = defaultdict(list)
        for row_key in row_keys:
            keyword, _, description = row_key
            grouped_rows[(keyword, description)].append(row_key)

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

            for rk in grouped:
                merged_scores.extend(row_to_scores.get(rk, []))
                merged_part_scores.extend(row_to_part_scores.get(rk, []))
                merged_ref.update(row_to_ref.get(rk, set()))
                merged_qref.update(row_to_qref.get(rk, set()))
                for era_tuple in row_to_era_tuples.get(rk, []):
                    merge_era_tuples(merged_era_tuples, era_tuple)
                merged_year = update_year(merged_year, row_to_years.get(rk, ""))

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
            ) = merged_row
            descriptions = description
            ref_id = json.dumps(sorted(merged_ref, key=int), ensure_ascii=False)
            q_ref_id = json.dumps(sorted(merged_qref, key=int), ensure_ascii=False)
            scores = json.dumps(merged_scores, ensure_ascii=False)
            types = row_type
            part_score = json.dumps(merged_part_scores, ensure_ascii=False)
            type_candidates = json.dumps(merged_type_candidates, ensure_ascii=False)
            keytype = json.dumps([], ensure_ascii=False)
            era_tuples = merged_era_tuples
            era = json.dumps([t[0] for t in era_tuples], ensure_ascii=False)
            sub_era = json.dumps([t[1] for t in era_tuples], ensure_ascii=False)
            det_era = json.dumps([t[2] for t in era_tuples], ensure_ascii=False)
            years = merged_year
            era_script = json.dumps([], ensure_ascii=False)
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

        keyword_to_keytypes = defaultdict(set)
        cur.execute(f"SELECT keyword FROM {args.table}")
        existing_keywords = {(keyword or "").strip() for (keyword,) in cur.fetchall() if (keyword or "").strip()}

        def resolve_existing_keyword(candidate: str) -> str:
            text = (candidate or "").strip().replace("_", " ")
            if not text:
                return ""
            if text in existing_keywords:
                return text
            return text

        cur.execute(
            """
            SELECT type, passage_result, passage_analyze, option_result, option_analyze
            FROM sessions
            """
        )
        for row_type, p_result_raw, p_analyze_raw, o_result_raw, o_analyze_raw in cur.fetchall():
            normalized_row_type = normalize_keytype_value(row_type or "")
            for result_raw, analyze_raw in ((p_result_raw, p_analyze_raw), (o_result_raw, o_analyze_raw)):
                result_arr = parse_json_list(result_raw)
                analyze_arr = parse_json_list(analyze_raw)
                pair_count = min(len(result_arr), len(analyze_arr))
                for i in range(pair_count):
                    for raw_result_part in split_parts(result_arr[i]):
                        cleaned_result_part, manual_type = split_manual_type(raw_result_part, valid_types)
                        result_keyword = resolve_existing_keyword(cleaned_result_part)
                        if result_keyword and normalized_row_type and normalized_row_type != "시기":
                            keyword_to_keytypes[result_keyword].add(normalized_row_type)
                        if result_keyword and manual_type and manual_type != "시기":
                            keyword_to_keytypes[result_keyword].add(manual_type)
                    for raw_keyword in split_parts(analyze_arr[i]):
                        cleaned_keyword, manual_type = split_manual_type(raw_keyword, valid_types)
                        analyze_keyword = resolve_existing_keyword(cleaned_keyword)
                        if analyze_keyword and manual_type and manual_type != "시기":
                            keyword_to_keytypes[analyze_keyword].add(manual_type)
                        arrow_left_raw, arrow_right_raw = split_arrow_keyword(raw_keyword)
                        arrow_left, left_manual_type = split_manual_type(arrow_left_raw, valid_types)
                        arrow_right, right_manual_type = split_manual_type(arrow_right_raw, valid_types)
                        left_keyword = resolve_existing_keyword(arrow_left)
                        right_keyword = resolve_existing_keyword(arrow_right)
                        if left_keyword and left_manual_type and left_manual_type != "시기":
                            keyword_to_keytypes[left_keyword].add(left_manual_type)
                        if right_keyword and right_manual_type and right_manual_type != "시기":
                            keyword_to_keytypes[right_keyword].add(right_manual_type)

        cur.execute(f"SELECT keyword, descriptions, types FROM {args.table}")
        for _, description, row_type in cur.fetchall():
            target_keyword = resolve_existing_keyword(description or "")
            normalized_type = normalize_keytype_value(row_type or "")
            if target_keyword and normalized_type and normalized_type != "시기":
                keyword_to_keytypes[target_keyword].add(normalized_type)

        cur.execute(f"SELECT id, keyword FROM {args.table}")
        update_rows = []
        for row_id, keyword in cur.fetchall():
            final_keyword = (keyword or "").strip()
            keytypes = sorted(
                keyword_to_keytypes.get(final_keyword, set()),
                key=lambda t: type_priority.get(t, len(type_priority) + 1000),
            )
            representative_keytype = keytypes[0] if keytypes else ""
            update_rows.append((representative_keytype, row_id))

        cur.executemany(
            f"UPDATE {args.table} SET keytype = ? WHERE id = ?",
            update_rows,
        )
        conn.commit()
        print(f"Built {args.table}: total={len(insert_rows)}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
