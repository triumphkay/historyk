#!/usr/bin/env python3
"""Populate a newwords-like table from sessions data."""

from __future__ import annotations

import json
import sqlite3
import re
from pathlib import Path
from collections import defaultdict
import argparse

# Configuration
DB_PATH = "database/korean-history.db"
KEYWORD_TYPES_PATH = "hardcodes/keyword-types.json"
TIMETABLE_PATH = "hardcodes/timetable.json"
AGE_LIST_PATH = "database/ref-timeline.json"

KEY_AGE_PATH = "app/assets/key-timeline.json"

def load_json(path: str):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def extract_analyze_keyword_parts(analyze_str: str) -> list[str]:
    if not analyze_str:
        return []
    if " - " in analyze_str:
        rhs = analyze_str.split(" - ", 1)[1]
    elif "-" in analyze_str:
        rhs = analyze_str.split("-", 1)[1]
    else:
        return []
    return [part.strip() for part in rhs.split(",") if part.strip()]

def collect_sub_eras(timetable_data):
    """Collect all unique 'age' values from timetable.json to build dynamic SUB_ERAS set."""
    sub_eras = set()
    
    def traverse(nodes):
        if not nodes: return
        if isinstance(nodes, dict):
            nodes = [nodes]
            
        for node in nodes:
            # Collect 'age' if present and not empty
            if "age" in node and node["age"]:
                sub_eras.add(node["age"].strip())
            
            # Recurse
            traverse(node.get("group"))
            traverse(node.get("period"))
            traverse(node.get("list"))
            
    traverse(timetable_data)
    
    # Add common heuristic terms that might not be explicitly 'age' in all contexts but are used as such
    # (Optional: keep these only if strictly needed, otherwise trust timetable)
    # sub_eras.update(["전기", "중기", "후기", "말기", "초기"]) 
    
    return sub_eras

def parse_era(text: str, age_list: list[str], key_age_map: dict, sub_eras: set[str]):
    # Find longest match
    best_match = ""
    for age in age_list:
        if text.startswith(age):
            if len(age) > len(best_match):
                best_match = age
    
    if not best_match:
        # Check special case: Republic of Korea rulers without '대한민국' prefix
        # key_age_map["대한민국"] contains list of rulers/govts
        kr_rulers = key_age_map.get("대한민국", [])
        for ruler in kr_rulers:
            if text.startswith(ruler):
                # Found a KR ruler
                if len(ruler) > len(best_match):
                    best_match = ruler
        
        if best_match:
            # It matched a KR ruler directly
            # Per instruction: det_era should be "OOO 정부" (full name), era "대한민국"
            return ("대한민국", "", best_match), text[len(best_match):].strip()
        
        # Check if text starts with a standalone sub_era (e.g., "하대", "전기")
        for sub_era_item in sub_eras:
            # Check for exact match or prefix? Prefix seems safer if followed by space
            # But here we just check startswith as per original logic.
            # Sort sub_eras by length desc to match longest first
            # (Caller should sort or we iterate carefully)
            pass 
        
        # Sort sub_eras by length descending to match longest first
        sorted_subs = sorted(list(sub_eras), key=len, reverse=True)
        for sub_era_item in sorted_subs:
             if text.startswith(sub_era_item):
                # Found standalone sub_era
                remaining = text[len(sub_era_item):].strip()
                return ("", sub_era_item, ""), remaining
            
        # Check for missing nation prefix (Point 2)
        for nation, rulers in key_age_map.items():
            if nation == "대한민국": continue
            for ruler in rulers:
                if text.startswith(ruler):
                    return None, f"MISSING_NATION_PREFIX: {ruler} (found in {nation})"
        
        # Point 1: Unknown Era
        return None, f"UNKNOWN_ERA: {text}"
    
    # Check if best_match itself is a KR ruler (e.g. "박정희 정부")
    kr_rulers = key_age_map.get("대한민국", [])
    if best_match in kr_rulers:
         return ("대한민국", "", best_match), text[len(best_match):].strip()

    remaining = text[len(best_match):].strip()
    parts = best_match.split()
    
    era = ""
    sub_era = ""
    det_era = ""
    
    # Identify Era (Nation)
    # key_age_map keys are Nations.
    # Check if the match starts with a known nation.
    # Some matches are just "Nation" (e.g. "고려")
    # Some are "Nation SubEra ..."
    
    found_nation = None
    for nation in key_age_map.keys():
        if best_match.startswith(nation):
            # Pick the longest nation name match (though usually they are distinct)
            if found_nation is None or len(nation) > len(found_nation):
                found_nation = nation
    
    if found_nation:
        era = found_nation
        # Remove nation from parts to process remainder
        # Be careful with split(). "고려 전기" -> ["고려", "전기"]
        # "대한민국 이승만 정부" -> ["대한민국", "이승만", "정부"]
        
        # Re-split the part AFTER the nation
        suffix = best_match[len(found_nation):].strip()
        others = suffix.split() if suffix else []
    else:
        # Fallback: First token is Era?
        # But we matched against age_list, so it should be valid.
        # If age_list has "가야", and "가야" is not in key_age_map keys?
        # We should probably trust the first token.
        era = parts[0]
        others = parts[1:]

    if others:
        remaining_suffix = " ".join(others)
        
        # Try to match sub_era (longest match first)
        found_sub = None
        # Sort sub_eras by length descending to ensure "흥선대원군 섭정기" matches before "흥선대원군" (if existed)
        sorted_subs = sorted(list(sub_eras), key=len, reverse=True)
        
        for sub in sorted_subs:
            if remaining_suffix.startswith(sub):
                found_sub = sub
                break
        
        if found_sub:
            sub_era = found_sub
            det_era = remaining_suffix[len(found_sub):].strip()
        else:
            det_era = remaining_suffix

    # If we have remaining text that wasn't part of best_match, check if it starts with a known sub_era
    if remaining:
        sorted_subs = sorted(list(sub_eras), key=len, reverse=True)
        for sub in sorted_subs:
            if remaining.startswith(sub):
                # Found a sub_era in the remaining text
                if not sub_era:
                    sub_era = sub
                    
                    # The part after sub_era is det_era
                    extra = remaining[len(sub):].strip()
                    if extra:
                        if det_era: 
                            det_era += " " + extra
                        else: 
                            det_era = extra
                    
                    remaining = "" # Fully consumed
                break
            
    # Special handling for "정부" suffix (e.g. "이승만 정부")
    # If det_era ends with "정부", it implies Era is "대한민국"
    # And per instruction: det_era should contain the full government name
    if det_era.endswith("정부"):
        if not era or era == "대한민국":
            era = "대한민국"
        era = "대한민국"
        # We keep det_era as is (e.g. "이승만 정부")
            
    return (era, sub_era, det_era), remaining

class NewWordEntry:
    def __init__(self, id_val, summary="", links=None, details="", key_desc=None):
        self.id = id_val
        self.keyword = ""
        self.descriptions = set()
        self.ref_id = set()
        self.q_ref_id = set()
        self.types = set()
        self.scores = []
        self.era_tuples = []  # List of (era, sub_era, det_era) tuples
        self.years = ""
        self.years_check = ""
        self.era_script = set()
        self.summary = summary or ""
        self.links = links if isinstance(links, list) else []
        self.details = details or ""
        self.key_desc = key_desc if isinstance(key_desc, list) else []

def main():
    parser = argparse.ArgumentParser(description="Populate a newwords-like table from sessions data")
    parser.add_argument(
        "--db",
        default=DB_PATH,
        help="SQLite database path (default: database/korean-history.db)",
    )
    parser.add_argument(
        "--table",
        default="newwords",
        help="채울 대상 테이블 이름 (기본값: newwords)",
    )
    parser.add_argument(
        "--session-min",
        type=int,
        default=None,
        help="포함할 최소 session 값",
    )
    parser.add_argument(
        "--session-max",
        type=int,
        default=None,
        help="포함할 최대 session 값",
    )
    parser.add_argument(
        "--include-analyze-keywords",
        action="store_true",
        help="passage-analyze / option-analyze의 '-' 뒤 키워드도 생성 대상으로 포함",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    
    # Load Data
    keyword_types = load_json(repo_root / KEYWORD_TYPES_PATH)
    timetable_data = load_json(repo_root / TIMETABLE_PATH)
    age_list = load_json(repo_root / AGE_LIST_PATH)
    
    # Dynamic SUB_ERAS
    SUB_ERAS = collect_sub_eras(timetable_data)
    # Ensure manual overrides if necessary (though timetable should cover them now)
    # print(f"[INFO] Loaded {len(SUB_ERAS)} sub-eras from timetable.")
    
    
    # Build type order map from type-set
    type_order = {}
    age_types = set()  # Types with age: true
    if "type-set" in keyword_types:
        for idx, type_item in enumerate(keyword_types["type-set"]):
            if "title" in type_item:
                type_order[type_item["title"]] = idx
                # Collect types with age: true
                if type_item.get("age") is True:
                    age_types.add(type_item["title"])
    
    times_keys = set(keyword_types.get("times-key", []))
    
    # Build key_age map for nation lookup
    # key-age is now in a separate file (app/assets/key-age.json)
    key_age_file = repo_root.parent / KEY_AGE_PATH
    key_age_data = load_json(key_age_file)
    key_age_map = {} # Nation -> List of Rulers
    for item in key_age_data:
        nation = item["nation"]
        rulers = item["list"]
        key_age_map[nation] = rulers

    # Connect DB
    db_path = repo_root / args.db
    target_table = args.table

    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    # Fetch Sessions
    session_sql = (
        "SELECT id, type, y_check, passage_result, passage_analyze, "
        "passage_result_detail, option_result, option_analyze, option_result_detail, "
        "answer FROM sessions"
    )
    session_params = []
    if args.session_min is not None or args.session_max is not None:
        clauses = []
        if args.session_min is not None:
            clauses.append("CAST(session AS INTEGER) >= ?")
            session_params.append(args.session_min)
        if args.session_max is not None:
            clauses.append("CAST(session AS INTEGER) <= ?")
            session_params.append(args.session_max)
        session_sql += " WHERE " + " AND ".join(clauses)
    cur.execute(session_sql, session_params)
    rows = cur.fetchall()

    cur.execute(
        f"SELECT id, keyword, summary, links, details, key_desc FROM {target_table}"
    )
    existing_rows = cur.fetchall()
    conn.close() # Close read connection
    
    # Cache: keyword -> NewWordEntry
    newwords_cache = {}
    existing_by_keyword = {}
    max_id_num = 0
    for existing_id, existing_keyword, summary, links_raw, details, key_desc_raw in existing_rows:
        links = []
        key_desc = []
        if links_raw:
            try:
                parsed = json.loads(links_raw)
                if isinstance(parsed, list):
                    links = [str(v) for v in parsed]
            except (json.JSONDecodeError, TypeError):
                links = []
        if key_desc_raw:
            try:
                parsed = json.loads(key_desc_raw)
                if isinstance(parsed, list):
                    key_desc = [str(v) for v in parsed]
            except (json.JSONDecodeError, TypeError):
                key_desc = []
        existing_by_keyword[existing_keyword] = {
            "id": existing_id,
            "summary": summary or "",
            "links": links,
            "details": details or "",
            "key_desc": key_desc,
        }

        if isinstance(existing_id, str) and re.fullmatch(r"n\d{4,}", existing_id):
            max_id_num = max(max_id_num, int(existing_id[1:]))

    id_counter = max_id_num + 1
    
    # Error collection
    errors = defaultdict(list)

    def update_years(entry, new_year, row_id, keyword):
        if not new_year:
            return
        
        if "UNKNOWN_ERA" in new_year:
            print(f"[WARNING] UNKNOWN_ERA detected for ID: {row_id}, Keyword: {keyword}")
            return

        current = entry.years
        if not current:
            entry.years = new_year
            return

        if current == new_year:
            return
            
        # Check containment (refinement)
        # If current is "1972년 10월" and new is "1972년" -> current contains new (roughly)
        # But strictly, "1972년" is a substring of "1972년 10월".
        # If new_year in current: keep current (it's more detailed or same)
        if new_year in current:
            return
            
        # If current in new_year: update to new (it's more detailed)
        if current in new_year:
            entry.years = new_year
            return
            
        # Conflict
        errors["YEAR_CONFLICT"].append(f"ID: {row_id}, Keyword: {keyword}, Current: {current}, New: {new_year}")

    def get_or_create_entry(kw):
        nonlocal id_counter
        if kw not in newwords_cache:
            existing = existing_by_keyword.get(kw)
            if existing:
                entry = NewWordEntry(
                    existing["id"],
                    summary=existing["summary"],
                    links=existing["links"],
                    details=existing["details"],
                    key_desc=existing["key_desc"],
                )
            else:
                new_id = f"n{id_counter:04d}"
                id_counter += 1
                entry = NewWordEntry(new_id)
            entry.keyword = kw
            newwords_cache[kw] = entry
        return newwords_cache[kw]

    def merge_era_tuples(existing_tuples, new_tuple):
        new_era, new_sub, new_det = new_tuple
        
        # Try to find a matching era in existing tuples
        for i, (ex_era, ex_sub, ex_det) in enumerate(existing_tuples):
            if ex_era == new_era:
                # Found match, merge logic
                
                # Merge sub_era
                merged_sub = ex_sub
                if not ex_sub and new_sub:
                    merged_sub = new_sub
                elif ex_sub and new_sub:
                    # Both exist, pick longer
                    if len(new_sub) > len(ex_sub):
                        merged_sub = new_sub
                
                # Merge det_era
                merged_det = ex_det
                if not ex_det and new_det:
                    merged_det = new_det
                elif ex_det and new_det:
                    # Both exist, pick longer
                    if len(new_det) > len(ex_det):
                        merged_det = new_det
                
                # Update the tuple in place
                existing_tuples[i] = (ex_era, merged_sub, merged_det)
                return

        # If no match found, append
        existing_tuples.append(new_tuple)

    # "고려 고종 1232년"처럼 동일 실체 이름 뒤에 연도가 붙어 있으면, 그 연도를
    # 별도 필드(years)로 분리하고 키워드 자체는 "고려 고종"으로 통합한다.
    _YEAR_SUFFIX_PATTERN = re.compile(
        r"^(.*\S)\s+(\d{1,4}년(?:\s\d{1,2}월)?(?:\s\d{1,2}일)?)$"
    )

    def strip_type_tag(text):
        # 힌트 텍스트에 "주자감:기구"처럼 타입 태그가 붙어 있으면 떼어낸다.
        if ":" in text:
            base, _, tag = text.rpartition(":")
            if base and tag in type_order:
                return base
        return text

    def normalize_keyword(raw_keyword, row_type):
        final_keyword = raw_keyword
        script_to_add = None

        should_process = row_type == "사건" or row_type in age_types
        if should_process:
            for tk in times_keys:
                if raw_keyword.endswith(tk):
                    final_keyword = raw_keyword[:-len(tk)].strip()
                    script_to_add = tk
                    break

        if not final_keyword:
            return None, None, None, None, None, None

        final_keyword = final_keyword.replace("_", " ")

        # "향약:제도"처럼 원문에 "키워드:타입" 형태로 타입이 붙어 있으면,
        # 태그를 떼어내 entry.types로 옮기고 키워드는 "향약"으로 통합한다
        # (그렇지 않으면 "향약"과 "향약:제도"가 서로 다른 키워드로 쪼개짐).
        tag_type = None
        if ":" in final_keyword:
            base, _, tag = final_keyword.rpartition(":")
            if base and tag in type_order:
                final_keyword = base
                tag_type = tag

        year_suffix = None
        year_match = _YEAR_SUFFIX_PATTERN.match(final_keyword)
        if year_match:
            base, year_part = year_match.group(1).strip(), year_match.group(2).strip()
            if base:
                final_keyword = base
                year_suffix = year_part

        final_keyword_clean = final_keyword

        parsed_kw, kw_info = parse_era(final_keyword_clean, age_list, key_age_map, SUB_ERAS)
        extra_sub_era = None
        parsed_tuple = None
        if parsed_kw:
            p_era, p_sub, p_det = parsed_kw
            parsed_tuple = (p_era, p_sub, p_det)
            if not kw_info and p_era and p_sub and p_det:
                final_keyword = f"{p_era} {p_det}"
                extra_sub_era = p_sub

        return final_keyword, script_to_add, extra_sub_era, parsed_tuple, year_suffix, tag_type

    def parse_answer_index(answer_val):
        if answer_val is None:
            return None
        try:
            parsed = int(answer_val)
        except (TypeError, ValueError):
            return None
        return parsed if 1 <= parsed <= 5 else None

    def process_result_set(row_id, row_type, row_y_check, result_json, analyze_json, detail_json, answer_val=None, is_option=False):
        if not result_json:
            return
            
        try:
            results = json.loads(result_json)
            analyzes = json.loads(analyze_json)
            details = json.loads(detail_json)
        except (json.JSONDecodeError, TypeError):
            return

        # Ensure lists are same length or handle safely
        count = len(results)
        
        # Parse answer if needed
        parsed_answer = parse_answer_index(answer_val) if is_option else None
        
        for i in range(count):
            raw_keyword_str = results[i]
            if not raw_keyword_str:
                continue
            
            # Split by comma if present
            raw_keywords = [k.strip() for k in raw_keyword_str.split(",") if k.strip()]
            
            for raw_keyword in raw_keywords:
                # 1. Keyword Processing
                final_keyword, script_to_add, extra_sub_era, parsed_tuple, year_suffix, tag_type = normalize_keyword(raw_keyword, row_type)
                if not final_keyword:
                    continue

                entry = get_or_create_entry(final_keyword)

                if script_to_add:
                    entry.era_script.add(script_to_add)

                if tag_type:
                    entry.types.add(tag_type)

                if extra_sub_era:
                    # Add as tuple with the extracted sub_era using merge logic
                    if parsed_tuple:
                        p_era, _, p_det = parsed_tuple
                        merge_era_tuples(entry.era_tuples, (p_era, extra_sub_era, p_det))

                # 2. Descriptions
                desc_parts = []
                if i < len(analyzes) and analyzes[i]:
                    desc_parts = [strip_type_tag(p.strip().replace("_", " ")) for p in analyzes[i].split(",") if p.strip()]
                    desc_parts = [p for p in desc_parts if p]
                    entry.descriptions.update(desc_parts)

                # 연도는 "고려 고종" 같은 인물/시대가 아니라, 그 순간 실제로 벌어진
                # 사건(힌트 키워드, 예: "강화도 천도") 쪽에 붙여야 의미가 있다.
                if year_suffix:
                    if desc_parts:
                        for desc_part in desc_parts:
                            desc_entry = get_or_create_entry(desc_part)
                            update_years(desc_entry, year_suffix, row_id, desc_part)
                    else:
                        update_years(entry, year_suffix, row_id, final_keyword)

                # 3. ref_id / q_ref_id
                if is_option:
                    entry.ref_id.add(row_id)
                else:
                    entry.q_ref_id.add(row_id)
                
                # 4. Scores
                if not is_option:
                    entry.scores.append("3")
                else:
                    # Option logic
                    # If count is not 5, always 1
                    if count != 5:
                        entry.scores.append("1")
                    else:
                        # If count is 5
                        # Check if answer is valid (1-5) and matches current index (0-based)
                        if parsed_answer is not None and 1 <= parsed_answer <= 5 and i == (parsed_answer - 1):
                            entry.scores.append("2")
                        else:
                            entry.scores.append("1")
                
                # 5. Types
                if row_type:
                    entry.types.add(row_type)
                
                # 6. Era/Time Logic
                if row_type and row_type.endswith("-시기"):
                    if i < len(details) and details[i]:
                        time_text = details[i].replace("_", " ")
                        parsed, info = parse_era(time_text, age_list, key_age_map, SUB_ERAS)
                        
                        remaining_text = info
                        last_valid_era = ""
                        
                        if parsed:
                            p_era, p_sub, p_det = parsed
                            
                            # Add as tuple to maintain relationship using merge logic
                            era_tuple = (p_era or "", p_sub or "", p_det or "")
                            merge_era_tuples(entry.era_tuples, era_tuple)
                            
                            # Track the last valid era for inheritance in recursive steps
                            last_valid_era = p_era or ""

                            # Recursively parse remaining text to extract pure year info
                            while remaining_text:
                                parsed_remaining, info_remaining = parse_era(remaining_text, age_list, key_age_map, SUB_ERAS)
                                if parsed_remaining:
                                    # Found more era info in remaining text
                                    r_era, r_sub, r_det = parsed_remaining
                                    
                                    # Inherit era if missing
                                    final_r_era = r_era or ""
                                    if not final_r_era and last_valid_era:
                                        final_r_era = last_valid_era
                                    
                                    # Update last_valid_era if we found a new one
                                    if r_era:
                                        last_valid_era = r_era

                                    era_tuple_r = (final_r_era, r_sub or "", r_det or "")
                                    merge_era_tuples(entry.era_tuples, era_tuple_r)
                                    remaining_text = info_remaining
                                else:
                                    # No more era info, this is the pure year
                                    break
                            
                        # Store only pure year info
                        if remaining_text:
                            # Clean UNKNOWN_ERA prefix if present
                            years_val = remaining_text.replace("UNKNOWN_ERA: ", "")
                            update_years(entry, years_val, row_id, final_keyword)
                
                # 7. Years Check
                if row_y_check == "true":
                    entry.years_check = "true"

    def process_analyze_set(row_id, row_type, analyze_json, is_option=False):
        if not args.include_analyze_keywords or not analyze_json:
            return
        try:
            analyzes = json.loads(analyze_json)
        except (json.JSONDecodeError, TypeError):
            return

        for analyze_str in analyzes:
            if not analyze_str:
                continue
            for raw_keyword in extract_analyze_keyword_parts(analyze_str):
                final_keyword, script_to_add, extra_sub_era, parsed_tuple, year_suffix, tag_type = normalize_keyword(raw_keyword, row_type)
                if not final_keyword:
                    continue

                entry = get_or_create_entry(final_keyword)
                if script_to_add:
                    entry.era_script.add(script_to_add)
                if tag_type:
                    entry.types.add(tag_type)
                if extra_sub_era:
                    if parsed_tuple:
                        p_era, _, p_det = parsed_tuple
                        merge_era_tuples(entry.era_tuples, (p_era, extra_sub_era, p_det))
                if year_suffix:
                    update_years(entry, year_suffix, row_id, final_keyword)

                if is_option:
                    entry.ref_id.add(row_id)
                    entry.scores.append("1")
                else:
                    entry.q_ref_id.add(row_id)
                    entry.scores.append("3")
                if row_type:
                    entry.types.add(row_type)

    for row in rows:
        (r_id, r_type, r_y_check, 
         p_res, p_an, p_det, 
         o_res, o_an, o_det, r_answer) = row
         
        # Process Passage (is_option=False)
        process_result_set(r_id, r_type, r_y_check, p_res, p_an, p_det, answer_val=r_answer, is_option=False)
        
        # Process Options (is_option=True)
        process_result_set(r_id, r_type, r_y_check, o_res, o_an, o_det, answer_val=r_answer, is_option=True)

        # Optionally generate keywords directly from analyze fields.
        process_analyze_set(r_id, r_type, p_an, is_option=False)
        process_analyze_set(r_id, r_type, o_an, is_option=True)

    # Post-processing: Analyze descriptions to update ref_ids and scores
    print("Post-processing analyze fields...")
    for row in rows:
        (r_id, r_type, r_y_check, 
         p_res, p_an, p_det, 
         o_res, o_an, o_det, r_answer) = row

        # 1. Passage Analyze
        if p_an:
            try:
                p_analyzes = json.loads(p_an)
                for analyze_str in p_analyzes:
                    if not analyze_str: continue
                    # Split by comma as in process_result_set
                    parts = [p.strip() for p in analyze_str.split(",") if p.strip()]
                    for part in parts:
                        # Clean part using times_keys
                        clean_part = part
                        for tk in times_keys:
                            if part.endswith(tk):
                                clean_part = part[:-len(tk)].strip()
                                break
                                
                        if clean_part in newwords_cache:
                            entry = newwords_cache[clean_part]
                            if r_id not in entry.q_ref_id:
                                entry.q_ref_id.add(r_id)
                                entry.scores.append("3")
            except (json.JSONDecodeError, TypeError):
                pass

        # 2. Option Analyze
        if o_an:
            try:
                o_analyzes = json.loads(o_an)
                for analyze_str in o_analyzes:
                    if not analyze_str: continue
                    parts = [p.strip() for p in analyze_str.split(",") if p.strip()]
                    for part in parts:
                        # Clean part using times_keys
                        clean_part = part
                        for tk in times_keys:
                            if part.endswith(tk):
                                clean_part = part[:-len(tk)].strip()
                                break
                                
                        if clean_part in newwords_cache:
                            entry = newwords_cache[clean_part]
                            if r_id not in entry.ref_id:
                                entry.ref_id.add(r_id)
                                entry.scores.append("1")
            except (json.JSONDecodeError, TypeError):
                pass

    # Post-processing 2: Cross-reference descriptions
    print("Post-processing cross-references...")
    updates = defaultdict(set)
    
    for source_kw, source_entry in newwords_cache.items():
        for desc in source_entry.descriptions:
            # Check if description is a keyword (Exact match)
            if desc in newwords_cache and desc != source_kw:
                # desc is the Target Keyword (A), source_kw is the Source Keyword (B)
                # Add Source (B) to Target (A)'s descriptions
                updates[desc].add(source_kw)
    
    count_updates = 0
    for target_kw, sources in updates.items():
        entry = newwords_cache[target_kw]
        original_len = len(entry.descriptions)
        entry.descriptions.update(sources)
        if len(entry.descriptions) > original_len:
            count_updates += 1
            
    print(f"Updated descriptions for {count_updates} keywords based on cross-references.")

    # Ensure every description value also exists as its own keyword entry.
    print("Ensuring every description is also a keyword...")
    all_description_keywords = set()
    for entry in list(newwords_cache.values()):
        for desc in entry.descriptions:
            # 방어적 처리: "A > B" 형태로 뭉친 인과관계 표기가 남아있으면
            # 하나의 가짜 키워드로 승격시키지 말고 A, B로 분리한다.
            for piece in re.split(r"\s*>\s*", desc):
                clean_desc = strip_type_tag(piece.strip().replace("_", " "))
                if clean_desc:
                    all_description_keywords.add(clean_desc)
    for desc_keyword in sorted(all_description_keywords):
        get_or_create_entry(desc_keyword)

    # Helper function to sort types according to type-set order
    def sort_types(types_set, type_order_map):
        types_list = list(types_set)
        # Sort by type_order index, types not in map go to the end
        return sorted(types_list, key=lambda t: type_order_map.get(t, 999))
    
    # Write to DB (upsert while preserving id/keyword/summary/links/details/key_desc for existing keywords)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    insert_sql = f"""
    INSERT INTO {target_table} (
        id, keyword, descriptions, ref_id, q_ref_id, types, scores,
        era, sub_era, det_era, years, years_check, era_script,
        summary, links, details, key_desc
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(id) DO UPDATE SET
        descriptions=excluded.descriptions,
        ref_id=excluded.ref_id,
        q_ref_id=excluded.q_ref_id,
        types=excluded.types,
        scores=excluded.scores,
        era=excluded.era,
        sub_era=excluded.sub_era,
        det_era=excluded.det_era,
        years=excluded.years,
        years_check=excluded.years_check,
        era_script=excluded.era_script
    """
    
    data_to_insert = []
    # Sort by ID to maintain order? ID is n0001...
    # The cache insertion order is preserved in Python 3.7+.
    # But we assigned IDs based on encounter order.
    
    for kw, entry in newwords_cache.items():       
        # Remove duplicates: if an ID is in both, remove it from ref_id (priority to q_ref_id)
        entry.ref_id.difference_update(entry.q_ref_id)
        
        # --- Description Pruning Logic ---
        # Rule: If "Nation Age Ruler" (E, S, D) exists, remove "Nation Age" (E, S, "") and "Nation Ruler" (E, "", D).
        
        # 1. Parse all descriptions
        # parsed_map: normalized_string_or_obj -> (era, sub, det)
        # We need to map back to original strings to remove them.
        
        parsed_descs = [] # list of ( (e,s,d), original_string )
        for desc in entry.descriptions:
            # Use same parser
            parsed, remaining = parse_era(desc, age_list, key_age_map, SUB_ERAS)
            
            if parsed and not remaining:
                # Only apply to pure era strings
                parsed_descs.append((parsed, desc))
        
        to_remove = set()
        
        # 2. Identify Super Descs (E, S, D all present)
        # Note: parsed is (era, sub, det)
        super_triples = [(p, orig) for p, orig in parsed_descs if p[0] and p[1] and p[2]]
        
        for (era, sub, det), _ in super_triples:
            # Find subsets to remove
            for (p_era, p_sub, p_det), p_orig in parsed_descs:
                if p_orig in to_remove: continue # Already marked
                
                # Case 1: Nation Age (E=E, S=S, D="")
                if p_era == era and p_sub == sub and not p_det:
                    to_remove.add(p_orig)
                    continue
                
                # Case 2: Nation Ruler (E=E, S="", D=D)
                if p_era == era and not p_sub and p_det == det:
                    to_remove.add(p_orig)
                    continue
        
        if to_remove:
            entry.descriptions.difference_update(to_remove)
        # ---------------------------------

        # Convert era_tuples to parallel arrays
        era_list = [t[0] for t in entry.era_tuples]
        sub_era_list = [t[1] for t in entry.era_tuples]
        det_era_list = [t[2] for t in entry.era_tuples]
        
        # Sort types according to type-set order
        sorted_types = sort_types(entry.types, type_order)
        
        # KEY CHANGE: Replace underscores with spaces for presentation
        final_keyword = entry.keyword.replace("_", " ")
        final_descriptions = [d.replace("_", " ") for d in entry.descriptions]
        
        # Era tuples: (era, sub, det)
        final_era_list = [t[0].replace("_", " ") for t in entry.era_tuples]
        final_sub_era_list = [t[1].replace("_", " ") for t in entry.era_tuples]
        final_det_era_list = [t[2].replace("_", " ") for t in entry.era_tuples]
        
        data_to_insert.append((
            entry.id,
            final_keyword, # Use processed keyword
            json.dumps(sorted(final_descriptions), ensure_ascii=False), # Use processed descriptions
            json.dumps(sorted(list(entry.ref_id), key=int), ensure_ascii=False),
            json.dumps(sorted(list(entry.q_ref_id), key=int), ensure_ascii=False),
            json.dumps(sorted_types, ensure_ascii=False),
            json.dumps(entry.scores, ensure_ascii=False),
            json.dumps(final_era_list, ensure_ascii=False), # Processed
            json.dumps(final_sub_era_list, ensure_ascii=False), # Processed
            json.dumps(final_det_era_list, ensure_ascii=False), # Processed
            entry.years.replace("_", " "), # Processed
            entry.years_check,
            json.dumps(list(entry.era_script), ensure_ascii=False),
            entry.summary,
            json.dumps(entry.links, ensure_ascii=False),
            entry.details,
            json.dumps(sorted(final_descriptions), ensure_ascii=False),
        ))
        
    cur.executemany(insert_sql, data_to_insert)
    # Remove stale keywords that are no longer produced by current source data.
    current_keywords = [kw.replace("_", " ") for kw in newwords_cache.keys()]
    if current_keywords:
        placeholders = ",".join("?" for _ in current_keywords)
        cur.execute(
            f"DELETE FROM {target_table} WHERE keyword NOT IN ({placeholders})",
            current_keywords,
        )
    else:
        cur.execute(f"DELETE FROM {target_table}")
    conn.commit()
    print(
        f"Upserted {len(data_to_insert)} rows into {target_table} "
        "(preserved id/keyword/summary/links/details/key_desc)."
    )
    conn.close()

    if errors:
        print("\n[WARNING] Found potential issues with Era parsing:")
        for err_type, items in errors.items():
            print(f"\n  {err_type}:")
            for item in items[:10]: # Show first 10
                print(f"    - {item}")
            if len(items) > 10:
                print(f"    ... and {len(items) - 10} more.")

if __name__ == "__main__":
    main()
