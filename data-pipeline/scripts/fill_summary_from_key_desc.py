#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sqlite3
from pathlib import Path


def parse_array(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        arr = json.loads(raw)
        if isinstance(arr, list):
            return [str(v).strip() for v in arr if str(v).strip()]
    except Exception:
        return []
    return []


def normalize(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text


def shorten(text: str, max_len: int) -> str:
    text = normalize(text)
    if len(text) <= max_len:
        return text
    cut = text[: max_len - 1].rstrip()
    return f"{cut}…"


def has_batchim(text: str) -> bool:
    if not text:
        return False
    ch = ""
    for c in reversed(text.strip()):
        if c.isalnum() or (0xAC00 <= ord(c) <= 0xD7A3):
            ch = c
            break
    if not ch:
        return False
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        return ((code - 0xAC00) % 28) != 0
    return False


def topic_particle(text: str) -> str:
    return "은" if has_batchim(text) else "는"


def and_particle(text: str) -> str:
    return "과" if has_batchim(text) else "와"


def build_summary(keyword: str, key_desc: list[str], descriptions: list[str], max_len: int) -> str:
    source = key_desc if key_desc else descriptions
    if not source:
        return shorten(f"{keyword}와 관련된 핵심 개념이다.", max_len)

    first = normalize(source[0])
    if not first:
        return shorten(f"{keyword}와 관련된 핵심 개념이다.", max_len)

    # If already sentence-like, keep it.
    if first.endswith(("다.", "이다.", "했다.", "된다.", "였다.", "임.")):
        return shorten(first, max_len)

    # Convert keyword-like phrase into short natural sentence.
    if keyword and first.startswith(keyword):
        sentence = f"{first}를 뜻한다."
    else:
        sentence = f"{keyword}{topic_particle(keyword)} {first}{and_particle(first)} 관련된 개념이다."
    return shorten(sentence, max_len)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill newwords.summary from key_desc")
    parser.add_argument("--db", default="database/korean-history.db")
    parser.add_argument("--max-len", type=int, default=46)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    db_path = Path(args.db)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    cur.execute("SELECT id, keyword, descriptions, key_desc, summary FROM newwords")
    rows = cur.fetchall()

    updated = 0
    skipped = 0

    for row_id, keyword, desc_raw, key_desc_raw, summary in rows:
        current = (summary or "").strip()
        if current and not args.overwrite:
            skipped += 1
            continue

        descriptions = parse_array(desc_raw)
        key_desc = parse_array(key_desc_raw)
        new_summary = build_summary(keyword or "", key_desc, descriptions, args.max_len)

        cur.execute("UPDATE newwords SET summary = ? WHERE id = ?", (new_summary, row_id))
        updated += 1

    conn.commit()
    conn.close()

    print(f"Updated summaries: {updated}")
    print(f"Skipped (existing summary): {skipped}")


if __name__ == "__main__":
    main()
