#!/usr/bin/env python3
"""Create a newwords-like table in the database."""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path


def ensure_newwords_schema(cur: sqlite3.Cursor, table_name: str) -> None:
    cur.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
        (table_name,),
    )
    table_exists = cur.fetchone() is not None

    if table_exists:
        cur.execute(f"PRAGMA table_info({table_name})")
        columns = {row[1] for row in cur.fetchall()}
        required_core = {
            "id",
            "keyword",
            "descriptions",
            "ref_id",
            "q_ref_id",
            "types",
            "scores",
            "era",
            "sub_era",
            "det_era",
            "years",
            "years_check",
            "era_script",
        }
        if not required_core.issubset(columns):
            missing = ", ".join(sorted(required_core - columns))
            print(
                f"Existing '{table_name}' table is missing column(s): {missing}. "
                "Dropping and recreating table."
            )
            cur.execute(f"DROP TABLE {table_name}")
            table_exists = False
        else:
            # Add newly introduced optional columns without dropping existing data.
            if "keytype" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN keytype TEXT DEFAULT '[]'")
                print(f"Added column: {table_name}.keytype")
            if "summary" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN summary TEXT DEFAULT ''")
                print(f"Added column: {table_name}.summary")
            if "links" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN links TEXT DEFAULT '[]'")
                print(f"Added column: {table_name}.links")
            if "details" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN details TEXT DEFAULT ''")
                print(f"Added column: {table_name}.details")
            if "key_desc" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN key_desc TEXT DEFAULT '[]'")
                print(f"Added column: {table_name}.key_desc")
            if "part_score" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN part_score TEXT DEFAULT '[]'")
                print(f"Added column: {table_name}.part_score")
            if "type_candidates" not in columns:
                cur.execute(f"ALTER TABLE {table_name} ADD COLUMN type_candidates TEXT DEFAULT '[]'")
                print(f"Added column: {table_name}.type_candidates")

    if not table_exists:
        cur.execute(
            f"""
            CREATE TABLE {table_name} (
                id TEXT NOT NULL PRIMARY KEY,
                keyword TEXT,
                keytype TEXT DEFAULT '[]',
                descriptions TEXT,
                ref_id TEXT,
                q_ref_id TEXT,
                types TEXT,
                scores TEXT,
                era TEXT,
                sub_era TEXT,
                det_era TEXT,
                years TEXT,
                years_check TEXT,
                era_script TEXT,
                summary TEXT DEFAULT '',
                links TEXT DEFAULT '[]',
                details TEXT DEFAULT '',
                key_desc TEXT DEFAULT '[]',
                part_score TEXT DEFAULT '[]',
                type_candidates TEXT DEFAULT '[]'
            )
            """
        )
        print(f"Created '{table_name}' table.")
    else:
        print(f"'{table_name}' table already exists and has correct schema.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Create newwords-like table")
    parser.add_argument(
        "--db",
        default="database/korean-history.db",
        help="SQLite database path (default: database/korean-history.db)",
    )
    parser.add_argument(
        "--table",
        default="newwords",
        help="생성할 테이블 이름 (기본값: newwords)",
    )
    args = parser.parse_args()

    db_path = Path(args.db)
    # Ensure the directory exists
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        ensure_newwords_schema(cur, args.table)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    main()
