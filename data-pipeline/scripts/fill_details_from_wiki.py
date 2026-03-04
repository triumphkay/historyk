#!/usr/bin/env python3
"""
Fill newwords.details from Korean Wikipedia.
Strategy:
  1. Direct lookup with redirects=1
  2. If extract is empty, search Wikipedia and use top result
  3. If still empty, skip
"""
from __future__ import annotations

import argparse
import sqlite3
import time
from pathlib import Path

import requests

WIKI_API = "https://ko.wikipedia.org/w/api.php"
HEADERS = {"User-Agent": "HistoryKBot/1.0 (educational Korean history project)"}
MAX_LEN = 500  # characters
DELAY = 0.3    # seconds between requests


def fetch_extract(title: str) -> str:
    """Fetch Wikipedia intro extract for a given title (follows redirects)."""
    r = requests.get(
        WIKI_API,
        params={
            "action": "query",
            "titles": title,
            "redirects": "1",
            "prop": "extracts",
            "exintro": "1",
            "explaintext": "1",
            "exsectionformat": "plain",
            "format": "json",
        },
        headers=HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    data = r.json()
    pages = data.get("query", {}).get("pages", {})
    page = next(iter(pages.values()), {})
    return page.get("extract", "").strip()


def search_top_title(keyword: str) -> str | None:
    """Search Wikipedia for keyword and return the top result title."""
    r = requests.get(
        WIKI_API,
        params={
            "action": "query",
            "list": "search",
            "srsearch": keyword,
            "srnamespace": 0,
            "srlimit": 1,
            "format": "json",
        },
        headers=HEADERS,
        timeout=10,
    )
    r.raise_for_status()
    results = r.json().get("query", {}).get("search", [])
    if results:
        return results[0]["title"]
    return None


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0].rstrip()
    return cut + "…"


def get_details(keyword: str) -> str:
    """Fetch a short details string for the keyword."""
    extract = fetch_extract(keyword)
    time.sleep(DELAY)

    if not extract:
        top = search_top_title(keyword)
        time.sleep(DELAY)
        if top and top != keyword:
            extract = fetch_extract(top)
            time.sleep(DELAY)

    if not extract:
        return ""

    return truncate(extract, MAX_LEN)


def main() -> None:
    parser = argparse.ArgumentParser(description="Fill newwords.details from Wikipedia")
    parser.add_argument("--db", default="database/korean-history.db")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite existing details")
    parser.add_argument("--limit", type=int, default=0, help="Max keywords to process (0=all)")
    parser.add_argument("--offset", type=int, default=0, help="Skip first N keywords")
    args = parser.parse_args()

    db_path = Path(args.db)
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    if args.overwrite:
        cur.execute("SELECT id, keyword FROM newwords ORDER BY id")
    else:
        cur.execute("SELECT id, keyword FROM newwords WHERE details = '' OR details IS NULL ORDER BY id")

    rows = cur.fetchall()

    if args.offset:
        rows = rows[args.offset:]
    if args.limit:
        rows = rows[: args.limit]

    total = len(rows)
    print(f"Keywords to process: {total}")

    updated = 0
    skipped = 0
    errors = 0

    for i, (row_id, keyword) in enumerate(rows, 1):
        try:
            details = get_details(keyword)
            if details:
                cur.execute("UPDATE newwords SET details = ? WHERE id = ?", (details, row_id))
                conn.commit()
                updated += 1
                print(f"[{i}/{total}] {keyword}: {details[:60]}...")
            else:
                skipped += 1
                print(f"[{i}/{total}] {keyword}: (위키 없음)")
        except Exception as e:
            errors += 1
            print(f"[{i}/{total}] {keyword}: ERROR - {e}")
            time.sleep(1)

    conn.close()
    print(f"\nDone — updated: {updated}, skipped: {skipped}, errors: {errors}")


if __name__ == "__main__":
    main()
