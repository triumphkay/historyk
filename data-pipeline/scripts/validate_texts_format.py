#!/usr/bin/env python3
"""Validate temp/texts.txt block format.

Expected block format:
1) keyword
2) summary
3) details
4) blank line (recommended separator)
"""

from __future__ import annotations

import argparse
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate texts.txt 3-line block format")
    parser.add_argument("--file", default="temp/texts.txt", help="Path to texts file")
    args = parser.parse_args()

    target = Path(args.file)
    lines = target.read_text(encoding="utf-8").splitlines()

    issues: list[str] = []
    block_count = 0
    i = 0

    while i < len(lines):
        # Skip separator blanks
        while i < len(lines) and not lines[i].strip():
            i += 1
        if i >= len(lines):
            break

        block_count += 1
        start_line = i + 1

        # Need at least 3 non-empty lines per block.
        if i + 2 >= len(lines):
            issues.append(
                f"[Block {block_count}] line {start_line}: 블록이 3줄(키워드/summary/details) 미만입니다."
            )
            break

        keyword = lines[i].strip()
        summary = lines[i + 1].strip()
        details = lines[i + 2].strip()

        if not keyword:
            issues.append(f"[Block {block_count}] line {start_line}: 키워드가 비어 있습니다.")
        if not summary:
            issues.append(f"[Block {block_count}] line {start_line+1}: summary가 비어 있습니다.")
        if not details:
            issues.append(f"[Block {block_count}] line {start_line+2}: details가 비어 있습니다.")

        # Heuristic checks for likely format corruption.
        # Keyword should be short compared to summary/details.
        if len(keyword) > 60:
            issues.append(
                f"[Block {block_count}] line {start_line}: 키워드가 비정상적으로 깁니다 ({len(keyword)}자) -> {keyword}"
            )
        # Summary/details usually sentence-like in this dataset.
        if len(summary) < 8:
            issues.append(
                f"[Block {block_count}] line {start_line+1}: summary가 너무 짧습니다 ({len(summary)}자) -> {summary}"
            )
        if len(details) < 8:
            issues.append(
                f"[Block {block_count}] line {start_line+2}: details가 너무 짧습니다 ({len(details)}자) -> {details}"
            )

        i += 3

        # Separator recommendation check
        if i < len(lines) and lines[i].strip():
            issues.append(
                f"[Block {block_count}] line {i+1}: 블록 구분 빈 줄이 없습니다. 다음 줄부터 새 블록으로 간주합니다."
            )

    print(f"Checked blocks: {block_count}")
    if not issues:
        print("Format check passed: 문제 없음")
        return

    print(f"Format issues: {len(issues)}")
    for issue in issues:
        print(issue)


if __name__ == "__main__":
    main()

