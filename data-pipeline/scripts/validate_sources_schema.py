#!/usr/bin/env python3
"""Validate source JSON files against project rules."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


ALLOWED_FORMS = {"지문형식", "이미지형식", "보기형식", "연표형식", "순서형식"}
LABEL_ONLY_RE = re.compile(r"^\([가-힣]\)$|^㉠$|^㉡$|^㉢$|^㉣$|^㉤$")
ANALYZE_RE = re.compile(r"^(?P<left>.*?)\s*-\s*(?P<right>.+?)\s*$")
BRACKET_TEXT_RE = re.compile(r"\[[^\]]*\]")


def extract_unbracketed_terms(analyze_text: str) -> list[str]:
    match = ANALYZE_RE.match(analyze_text.strip())
    if not match:
        return []

    left_text = BRACKET_TEXT_RE.sub("", match.group("left"))
    return [term.strip() for term in left_text.split(",") if term.strip()]


def load_schema_rules(base_dir: Path) -> tuple[set[str], set[str]]:
    schema_path = base_dir / "hardcodes" / "source-schema.json"
    data = json.loads(schema_path.read_text(encoding="utf-8"))
    type_def = data.get("$defs", {}).get("question", {}).get("properties", {}).get("type", {})
    enum_values: set[str] = set()
    pattern_values: set[str] = set()
    for branch in type_def.get("anyOf", []):
        for value in branch.get("enum", []):
            text = str(value).strip()
            if text:
                enum_values.add(text)
        pattern = branch.get("pattern")
        if pattern:
            pattern_values.add(str(pattern))
    return enum_values, pattern_values


def validate_file(path: Path, allowed_types: set[str], allowed_type_patterns: set[str]) -> list[str]:
    errors: list[str] = []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"{path.name}: JSON parse error: {exc}"]

    if not isinstance(data, list):
        return [f"{path.name}: top-level value must be a list"]

    for idx, item in enumerate(data, start=1):
        if not isinstance(item, dict):
            errors.append(f"{path.name}:{idx}: item must be an object")
            continue

        for key in ("number", "form", "score", "question", "type", "passage", "passage-analyze", "answer"):
            if key not in item:
                errors.append(f"{path.name}:{idx}: missing required field '{key}'")

        answer = item.get("answer")
        if not (isinstance(answer, int) and 0 <= answer <= 5):
            errors.append(f"{path.name}:{idx}: 'answer' must be an integer from 0 to 5")

        form = item.get("form")
        if form not in ALLOWED_FORMS:
            errors.append(f"{path.name}:{idx}: invalid form '{form}'")

        item_type = str(item.get("type", "")).strip()
        is_allowed = item_type in allowed_types
        if not is_allowed:
            for pattern in allowed_type_patterns:
                if re.fullmatch(pattern, item_type):
                    is_allowed = True
                    break
        if item_type and not is_allowed:
            errors.append(f"{path.name}:{idx}: invalid type '{item_type}'")

        if not isinstance(item.get("passage", []), list):
            errors.append(f"{path.name}:{idx}: 'passage' must be a list")
        if not isinstance(item.get("passage-analyze", []), list):
            errors.append(f"{path.name}:{idx}: 'passage-analyze' must be a list")
        if "analyze" in item and not isinstance(item.get("analyze"), list):
            errors.append(f"{path.name}:{idx}: 'analyze' must be a list")
        if "options" in item and not isinstance(item.get("options"), list):
            errors.append(f"{path.name}:{idx}: 'options' must be a list")
        if "statements" in item and not isinstance(item.get("statements"), list):
            errors.append(f"{path.name}:{idx}: 'statements' must be a list")
        if "timeline" in item and not isinstance(item.get("timeline"), list):
            errors.append(f"{path.name}:{idx}: 'timeline' must be a list")
        if "actual-answer" in item:
            actual_answer = item.get("actual-answer")
            if not isinstance(actual_answer, list):
                errors.append(f"{path.name}:{idx}: 'actual-answer' must be a list")
            else:
                if len(actual_answer) != 2:
                    errors.append(f"{path.name}:{idx}: 'actual-answer' must have length 2")
                if not all(isinstance(value, int) for value in actual_answer):
                    errors.append(f"{path.name}:{idx}: 'actual-answer' must contain only integers")

        if form in {"지문형식", "이미지형식", "보기형식", "연표형식", "순서형식"}:
            if "options" not in item:
                errors.append(f"{path.name}:{idx}: form '{form}' requires 'options'")
            if "analyze" not in item:
                errors.append(f"{path.name}:{idx}: form '{form}' requires 'analyze'")
        if form == "보기형식" and "actual-answer" not in item:
            errors.append(f"{path.name}:{idx}: form '보기형식' requires 'actual-answer'")
        if form == "연표형식" and "timeline" not in item:
            errors.append(f"{path.name}:{idx}: form '연표형식' requires 'timeline'")

        if isinstance(item.get("analyze"), list):
            analyze_len = len(item["analyze"])
            if form == "순서형식" and analyze_len != 1:
                errors.append(f"{path.name}:{idx}: form '순서형식' requires analyze length 1")
            elif form == "이미지형식" and analyze_len != 5:
                errors.append(f"{path.name}:{idx}: form '이미지형식' requires analyze length 5")
            elif form == "보기형식" and analyze_len != 4:
                errors.append(f"{path.name}:{idx}: form '보기형식' requires analyze length 4")
            elif form == "연표형식" and analyze_len != 11:
                errors.append(f"{path.name}:{idx}: form '연표형식' requires analyze length 11")
            elif form == "지문형식" and analyze_len != 5:
                errors.append(f"{path.name}:{idx}: form '지문형식' requires analyze length 5")

        if form == "연표형식" and isinstance(item.get("timeline"), list):
            if len(item["timeline"]) != 11:
                errors.append(f"{path.name}:{idx}: form '연표형식' requires timeline length 11")

        passage_text = "\n".join(str(value) for value in item.get("passage", []) if value is not None)
        passage_analyze = item.get("passage-analyze", [])
        if isinstance(passage_analyze, list):
            for item_idx, value in enumerate(passage_analyze, start=1):
                if value in ("", "-", None):
                    continue
                for term in extract_unbracketed_terms(str(value)):
                    if term not in passage_text:
                        errors.append(
                            f"{path.name}:{idx}:passage-analyze[{item_idx}]: term '{term}' not found in passage"
                        )

        for field in ("passage-analyze", "analyze"):
            arr = item.get(field, [])
            if not isinstance(arr, list):
                continue
            for item_idx, value in enumerate(arr, start=1):
                if value in ("", "-", None):
                    continue
                text = str(value).strip()
                if ANALYZE_RE.match(text):
                    continue
                if field == "passage-analyze" and LABEL_ONLY_RE.fullmatch(text):
                    continue
                errors.append(
                    f"{path.name}:{idx}:{field}[{item_idx}]: invalid analyze format '{text}'"
                )

    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate data-pipeline/sources JSON files")
    parser.add_argument(
        "--input",
        default="sources",
        help="Directory containing source JSON files (default: sources)",
    )
    args = parser.parse_args()

    base = Path(args.input)
    if not base.is_absolute():
        base = Path(__file__).resolve().parent.parent / base

    allowed_types, allowed_type_patterns = load_schema_rules(Path(__file__).resolve().parent.parent)
    all_errors: list[str] = []
    for path in sorted(base.glob("*.json")):
        all_errors.extend(validate_file(path, allowed_types, allowed_type_patterns))

    if all_errors:
        for error in all_errors:
            print(error)
        print(f"FAILED: {len(all_errors)} issue(s)")
        sys.exit(1)

    print(f"OK: validated {len(list(base.glob('*.json')))} file(s)")


if __name__ == "__main__":
    main()
