#!/usr/bin/env python3
"""Validate source JSON before running the database pipeline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from validate_sources_schema import load_schema_rules, validate_file


def resolve_input(raw_input: str, base_dir: Path) -> list[Path]:
    path = Path(raw_input)
    if not path.is_absolute():
        path = base_dir / path

    if path.is_file():
        return [path]
    if path.is_dir():
        return sorted(path.glob("*.json"))

    raise FileNotFoundError(f"input path does not exist: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate source JSON schema")
    parser.add_argument(
        "--input",
        default="sources",
        help="JSON directory or file to validate (default: sources)",
    )
    args = parser.parse_args()

    base_dir = Path(__file__).resolve().parent.parent
    try:
        files = resolve_input(args.input, base_dir)
    except FileNotFoundError as exc:
        print(exc)
        sys.exit(1)

    if not files:
        print(f"FAILED: no JSON files found in {args.input}")
        sys.exit(1)

    allowed_types, allowed_type_patterns = load_schema_rules(base_dir)
    errors: list[str] = []
    for path in files:
        errors.extend(validate_file(path, allowed_types, allowed_type_patterns))

    if errors:
        for error in errors:
            print(error)
        print(f"FAILED: {len(errors)} issue(s)")
        sys.exit(1)

    print(f"OK: validated {len(files)} file(s)")


if __name__ == "__main__":
    main()
