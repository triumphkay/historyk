#!/usr/bin/env python3
"""entities 테이블을 처음부터 새로 만드는 독립 스크립트.

핵심 규칙: "힌트로 쓰인 텍스트만 keyword(row)가 된다."
실마리(그 힌트가 가리키는 대상)는 별도 row나 링크를 만들지 않고,
해당 힌트 row의 descriptions에 텍스트로만 담는다.

즉 "힌트"와 "실마리"는 키워드의 고정된 속성이 아니라 문항마다 달라지는
역할이다 — 어떤 텍스트가 다른 문항에서 힌트로도 쓰이면 그때 비로소 자기
row를 갖게 되고, 그 전까지는 다른 힌트의 descriptions 안에 텍스트로만
존재한다.
"""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path

DB_PATH = "database/korean-history.db"
KEYWORD_TYPES_PATH = "hardcodes/keyword-types.json"
TIMETABLE_PATH = "hardcodes/timetable.json"
AGE_LIST_PATH = "database/ref-timeline.json"
KEY_AGE_PATH = "app/assets/key-timeline.json"

_YEAR_SUFFIX_PATTERN = re.compile(r"^(.*\S)\s+(\d{1,4}년(?:\s\d{1,2}월)?(?:\s\d{1,2}일)?)$")


def load_json(path: Path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def collect_sub_eras(timetable_data) -> set[str]:
    sub_eras: set[str] = set()

    def traverse(nodes):
        if not nodes:
            return
        if isinstance(nodes, dict):
            nodes = [nodes]
        for node in nodes:
            if node.get("age"):
                sub_eras.add(node["age"].strip())
            traverse(node.get("group"))
            traverse(node.get("period"))
            traverse(node.get("list"))

    traverse(timetable_data)
    return sub_eras


def collect_prehistoric_ages(timetable_data) -> set[str]:
    """timetable.json의 "선사시대" epic 아래 있는 구석기/신석기/청동기/철기 등을 모은다.
    이들은 age_list(국가 목록)엔 없어서 parse_era가 인식하지 못하므로 별도로 취급한다."""
    ages: set[str] = set()
    for epic_node in timetable_data or []:
        if epic_node.get("epic") == "선사시대":
            for item_node in epic_node.get("group") or []:
                item = item_node.get("item")
                if item:
                    ages.add(item.strip())
    return ages


def parse_era(text: str, age_list: list[str], key_age_map: dict, sub_eras: set[str]):
    """text를 (era, sub_era, det_era)로 분해하고 남은 텍스트(주로 연도)를 반환한다."""
    best_match = ""
    for age in age_list:
        if text.startswith(age) and len(age) > len(best_match):
            best_match = age

    if not best_match:
        kr_rulers = key_age_map.get("대한민국", [])
        for ruler in kr_rulers:
            if text.startswith(ruler) and len(ruler) > len(best_match):
                best_match = ruler
        if best_match:
            return ("대한민국", "", best_match), text[len(best_match):].strip()

        sorted_subs = sorted(sub_eras, key=len, reverse=True)
        for sub_era_item in sorted_subs:
            if text.startswith(sub_era_item):
                return ("", sub_era_item, ""), text[len(sub_era_item):].strip()

        for nation, rulers in key_age_map.items():
            if nation == "대한민국":
                continue
            for ruler in rulers:
                if text.startswith(ruler):
                    return None, f"MISSING_NATION_PREFIX: {ruler} (found in {nation})"

        return None, f"UNKNOWN_ERA: {text}"

    kr_rulers = key_age_map.get("대한민국", [])
    if best_match in kr_rulers:
        return ("대한민국", "", best_match), text[len(best_match):].strip()

    remaining = text[len(best_match):].strip()
    era, sub_era, det_era = "", "", ""

    found_nation = None
    for nation in key_age_map.keys():
        if best_match.startswith(nation) and (found_nation is None or len(nation) > len(found_nation)):
            found_nation = nation

    if found_nation:
        era = found_nation
        suffix = best_match[len(found_nation):].strip()
        others = suffix.split() if suffix else []
    else:
        parts = best_match.split()
        era, others = parts[0], parts[1:]

    if others:
        remaining_suffix = " ".join(others)
        sorted_subs = sorted(sub_eras, key=len, reverse=True)
        found_sub = next((s for s in sorted_subs if remaining_suffix.startswith(s)), None)
        if found_sub:
            sub_era = found_sub
            det_era = remaining_suffix[len(found_sub):].strip()
        else:
            det_era = remaining_suffix

    if remaining:
        sorted_subs = sorted(sub_eras, key=len, reverse=True)
        for sub in sorted_subs:
            if remaining.startswith(sub):
                if not sub_era:
                    sub_era = sub
                    extra = remaining[len(sub):].strip()
                    det_era = f"{det_era} {extra}".strip() if extra else det_era
                    remaining = ""
                break

    if det_era.endswith("정부"):
        era = "대한민국"

    return (era, sub_era, det_era), remaining


class Normalizer:
    def __init__(self, known_types: set[str], times_keys: set[str], age_list, key_age_map, sub_eras, prehistoric_ages: set[str]):
        self.known_types = known_types
        self.times_keys = sorted(times_keys, key=len, reverse=True)
        self.age_list = age_list
        self.key_age_map = key_age_map
        self.sub_eras = sub_eras
        # 길이가 긴 것부터 매칭해야 "청동기 시대"류가 있어도 안전하다.
        self.prehistoric_ages = sorted(prehistoric_ages, key=len, reverse=True)

    def _strip_type_tag(self, text: str) -> str:
        if ":" in text:
            base, _, tag = text.rpartition(":")
            if base and tag in self.known_types:
                return base
        return text

    def _strip_times_key(self, text: str) -> str:
        # "고구려 고국천왕 시행" -> "고구려 고국천왕" ("설치"/"시행"/"제정" 등 동사형 접미사 제거)
        for tk in self.times_keys:
            if text.endswith(tk) and len(text) > len(tk):
                return text[: -len(tk)].strip()
        return text

    def candidates(self, text: str) -> tuple[list[str], list[str], str | None]:
        """(descriptions용 후보, periods용 후보, 추출된 연도) 를 반환한다.
        "국가"/"국가 통치자"/"국가 시기"/"국가 시기 통치자"처럼 국가/시기/통치자
        조합으로 완전히 분해되는 텍스트는 통째로 periods로 가고 descriptions에는
        남기지 않는다 (이미 periods가 그 정보를 담고 있으므로). 그 외의 텍스트만
        descriptions에 남는다.
        "고려 무신집권기 명종 1174년" -> ([], ["고려 무신집권기 명종"], "1174년")
        "고구려 고국천왕 시행"        -> ([], ["고구려 고국천왕"], None)
        "강화도 천도"                 -> (["강화도 천도"], [], None)
        "고려 무신집권기"(시기만)      -> ([], ["고려 무신집권기"], None)
        """
        if not text:
            return [], [], None
        value = self._strip_type_tag(text.strip().replace("_", " "))
        value = self._strip_times_key(value)
        if not value:
            return [], [], None

        year = None
        m = _YEAR_SUFFIX_PATTERN.match(value)
        if m:
            base = m.group(1).strip()
            if base:
                value = base
                year = m.group(2).strip()

        # "청동기"/"철기"처럼 age_list엔 없지만 선사시대 구분에 속하는 시기도 period로 취급
        for age in self.prehistoric_ages:
            if value == age or value.startswith(age + " "):
                return [], [value], year

        parsed, remaining = parse_era(value, self.age_list, self.key_age_map, self.sub_eras)
        if parsed and not remaining:
            era, _sub_era, _det_era = parsed
            if era:
                return [], [value], year

        return [value], [], year


class HintEntity:
    __slots__ = ("id", "keyword", "descriptions", "periods", "years")

    def __init__(self, id_val: str, keyword: str):
        self.id = id_val
        self.keyword = keyword
        self.descriptions: set[str] = set()  # "국가 통치자" / "국가" 등 (시기 제외)
        self.periods: set[str] = set()  # "국가 시기" (예: "고려 무신집권기")
        self.years = ""


def iter_occurrences(analyze_json: str, result_json: str):
    """(힌트 체인 목록, 실마리 원문) 쌍을 순회한다.
    "A > B"는 A를 보면 B가 떠오르고 B가 실마리로 이어지는 순차 연결이므로
    하나의 체인(["A", "B"])으로 유지한다. 콤마로 구분된 힌트들은 서로 무관한
    별개의 체인이다 (예: "A, B > C" -> [["A"], ["B", "C"]])."""
    if not analyze_json or not result_json:
        return
    try:
        analyzes = json.loads(analyze_json)
        results = json.loads(result_json)
    except (json.JSONDecodeError, TypeError):
        return
    for i in range(min(len(analyzes), len(results))):
        hint_raw = (analyzes[i] or "").strip()
        clue_raw = (results[i] or "").strip()
        if not hint_raw or hint_raw == "-" or not clue_raw:
            continue
        hint_chains = []
        for piece in hint_raw.split(","):
            piece = piece.strip()
            if not piece:
                continue
            chain = [sub.strip() for sub in re.split(r"\s*>\s*", piece) if sub.strip()]
            if chain:
                hint_chains.append(chain)
        for clue_piece in clue_raw.split(","):
            clue_piece = clue_piece.strip()
            if clue_piece:
                yield hint_chains, clue_piece


def split_pieces(text: str) -> list[str]:
    """콤마/">" 기준으로 텍스트를 개별 힌트 조각으로 쪼갠다 (체인 순서는 무시)."""
    if not text:
        return []
    result = []
    for p in text.split(","):
        p = p.strip()
        if not p:
            continue
        for sub in re.split(r"\s*>\s*", p):
            sub = sub.strip()
            if sub:
                result.append(sub)
    return result


def compute_points(cur: sqlite3.Cursor, normalizer: "Normalizer") -> dict[str, int]:
    """각 힌트 텍스트가 "필수"로(지문 전체 / 정답 선택지 / actual_answer / 연표·순서형식
    옵션 전체) 등장한 문항들의 배점 합을 구한다. 오답 선택지에만 등장한 텍스트는 0점.
    같은 문항에서 여러 번 나와도 문항당 1회만 가산한다.
    entities.keyword와 반드시 같은 기준으로 매칭되도록 normalizer로 정규화해서 집계한다."""
    cur.execute(
        "SELECT id, score, form, answer, actual_answer, passage_analyze, passage_result, "
        "option_analyze, option_result FROM sessions"
    )
    rows = cur.fetchall()

    points: dict[str, int] = {}
    credited: dict[str, set[str]] = {}

    def credit(raw_piece: str, row_id: str, score: int) -> None:
        main, _periods, _year = normalizer.candidates(raw_piece)
        if not main:
            return
        kw = main[0]
        seen = credited.setdefault(kw, set())
        if row_id not in seen:
            seen.add(row_id)
            points[kw] = points.get(kw, 0) + score

    for row_id, score, form, answer, aa_json, p_an, p_res, o_an, o_res in rows:
        if answer == 0:
            continue
        score = score or 0

        for field in (p_an, p_res):
            if not field:
                continue
            try:
                arr = json.loads(field)
            except (json.JSONDecodeError, TypeError):
                continue
            for item in arr:
                for piece in split_pieces(item or ""):
                    credit(piece, row_id, score)

        try:
            oan = json.loads(o_an) if o_an else []
            ores = json.loads(o_res) if o_res else []
        except (json.JSONDecodeError, TypeError):
            oan, ores = [], []
        try:
            actual_answer = json.loads(aa_json) if aa_json else []
        except (json.JSONDecodeError, TypeError):
            actual_answer = []

        if form == "보기형식":
            for idx1 in actual_answer:
                idx = idx1 - 1
                for field in (oan, ores):
                    if 0 <= idx < len(field):
                        for piece in split_pieces(field[idx] or ""):
                            credit(piece, row_id, score)
        elif form in ("연표형식", "순서형식"):
            # 오답 소거가 안 통하는 구조(전체 순서/위치를 알아야 풀림) -> 옵션 전체 필수
            for field in (oan, ores):
                for item in field:
                    for piece in split_pieces(item or ""):
                        credit(piece, row_id, score)
        else:
            if answer and len(oan) == len(ores) and 1 <= answer <= len(oan):
                idx = answer - 1
                for field in (oan, ores):
                    if 0 <= idx < len(field):
                        for piece in split_pieces(field[idx] or ""):
                            credit(piece, row_id, score)

    return points


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build entities table from scratch: keyword = hint text, descriptions = clue text(s)"
    )
    parser.add_argument("--db", default=DB_PATH)
    parser.add_argument("--table", default="entities")
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parent.parent
    keyword_types = load_json(repo_root / KEYWORD_TYPES_PATH)
    known_types = {t["title"] for t in keyword_types.get("type-set", []) if "title" in t}
    times_keys = set(keyword_types.get("times-key", []))

    timetable_data = load_json(repo_root / TIMETABLE_PATH)
    sub_eras = collect_sub_eras(timetable_data)
    prehistoric_ages = collect_prehistoric_ages(timetable_data)
    age_list = load_json(repo_root / AGE_LIST_PATH)
    key_age_data = load_json(repo_root.parent / KEY_AGE_PATH)
    key_age_map = {item["nation"]: item["list"] for item in key_age_data}

    normalizer = Normalizer(known_types, times_keys, age_list, key_age_map, sub_eras, prehistoric_ages)

    db_path = repo_root / args.db
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT id, answer, passage_analyze, passage_result, option_analyze, option_result FROM sessions")
    rows = cur.fetchall()

    occurrences = []
    skipped_void = 0
    for row_id, answer, p_an, p_res, o_an, o_res in rows:
        # answer=0은 출제 오류로 무효 처리된 문항이라는 뜻이므로 통째로 건너뛴다.
        if answer == 0:
            skipped_void += 1
            continue
        occurrences.extend(iter_occurrences(p_an, p_res))
        occurrences.extend(iter_occurrences(o_an, o_res))
    if skipped_void:
        print(f"무효 처리된(answer=0) 문항 {skipped_void}개 제외")

    entities: dict[str, HintEntity] = {}
    next_seq = 1

    def get_or_create(keyword: str) -> HintEntity:
        nonlocal next_seq
        if keyword not in entities:
            entities[keyword] = HintEntity(f"e{next_seq:05d}", keyword)
            next_seq += 1
        return entities[keyword]

    # 힌트로 쓰인 텍스트만 keyword(row)로 등록한다.
    print("힌트 키워드 등록 + descriptions(실마리)/periods(시기)/years 채우기...")
    for hint_chains, clue_raw in occurrences:
        clue_main, clue_periods, year = normalizer.candidates(clue_raw)
        if not clue_main and not clue_periods:
            continue
        for chain in hint_chains:
            # 체인의 각 키워드를 정규화한다 (첫 후보만 사용).
            chain_kws = []
            for piece in chain:
                piece_main, _piece_periods, _ = normalizer.candidates(piece)
                if piece_main:
                    chain_kws.append(piece_main[0])
            if not chain_kws:
                continue

            # 체인 내부는 순차 연결: chain[i] -> descriptions에 chain[i+1]
            for i in range(len(chain_kws) - 1):
                if chain_kws[i] != chain_kws[i + 1]:
                    get_or_create(chain_kws[i]).descriptions.add(chain_kws[i + 1])

            # 체인의 마지막 키워드만 실제 실마리(clue)를 받는다.
            final_kw = chain_kws[-1]
            entity = get_or_create(final_kw)
            for clue_kw in clue_main:
                if clue_kw != final_kw:
                    entity.descriptions.add(clue_kw)
            for period_kw in clue_periods:
                if period_kw != final_kw:
                    entity.periods.add(period_kw)
            if year and not entity.years:
                entity.years = year

    print(f"  힌트로 등록된 키워드 수: {len(entities)}")

    # periods 안에서 같은 (국가, 통치자)를 가리키는 뭉뚱그린 표현과 자세한 표현이
    # 같이 있으면, 뭉뚱그린 쪽은 버리고 자세한 쪽만 남긴다.
    # - 문자열 접두어 케이스: "고려 무신집권기" vs "고려 무신집권기 명종"
    # - 시기가 중간에 끼는 케이스: "고려 명종" vs "고려 무신집권기 명종"
    print("periods 안의 뭉뚱그린 표현 통합(자세한 쪽으로)...")
    collapsed_total = 0
    for entity in entities.values():
        values = entity.periods
        if len(values) < 2:
            continue

        to_remove = set()
        for broad in values:
            for detailed in values:
                if broad != detailed and detailed.startswith(broad + " "):
                    to_remove.add(broad)

        decomposed = {}
        for period in values:
            parsed, remaining = parse_era(period, age_list, key_age_map, sub_eras)
            if parsed and not remaining:
                era, sub_era, det_era = parsed
                decomposed[period] = (era, det_era, bool(sub_era))
        for period, (era, det_era, has_sub) in decomposed.items():
            if has_sub or not era or not det_era:
                continue
            if any(
                o_era == era and o_det == det_era and o_has_sub
                for o_period, (o_era, o_det, o_has_sub) in decomposed.items()
                if o_period != period
            ):
                to_remove.add(period)

        if to_remove:
            values -= to_remove
            collapsed_total += len(to_remove)
    print(f"  통합/제거된 표현 수: {collapsed_total}")

    print("points(중요도) 계산...")
    points_by_keyword = compute_points(cur, normalizer)
    print(f"  points > 0인 키워드: {sum(1 for v in points_by_keyword.values() if v > 0)}개")

    print("DB 저장...")
    cur.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {args.table} (
            id TEXT NOT NULL PRIMARY KEY,
            keyword TEXT NOT NULL UNIQUE,
            descriptions TEXT DEFAULT '[]',
            periods TEXT DEFAULT '[]',
            years TEXT DEFAULT '',
            points INTEGER DEFAULT 0
        )
        """
    )
    cur.execute(f"PRAGMA table_info({args.table})")
    if "points" not in {row[1] for row in cur.fetchall()}:
        cur.execute(f"ALTER TABLE {args.table} ADD COLUMN points INTEGER DEFAULT 0")

    cur.execute(f"DELETE FROM {args.table}")
    insert_sql = f"INSERT INTO {args.table} (id, keyword, descriptions, periods, years, points) VALUES (?, ?, ?, ?, ?, ?)"
    payload = [
        (
            e.id,
            e.keyword,
            json.dumps(sorted(e.descriptions), ensure_ascii=False),
            json.dumps(sorted(e.periods), ensure_ascii=False),
            e.years,
            points_by_keyword.get(e.keyword, 0),
        )
        for e in entities.values()
    ]
    cur.executemany(insert_sql, payload)
    conn.commit()
    conn.close()
    print(f"  {len(payload)}개 행 저장 완료.")


if __name__ == "__main__":
    main()
