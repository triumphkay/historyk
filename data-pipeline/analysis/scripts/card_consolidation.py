"""Replay approved, source-scoped card edits and merges before review corrections.

Rules retain original identities and mapping IDs, including pre-review identities.
No fuzzy matching: unrelated cards and newly encountered source positions survive.
"""
import csv
import json
import os
import re
from pathlib import Path

FIELDS = ('키워드', '행위', '타입', '요구조건', '세부', '정답', '연월일')


def identity(row):
    return tuple(row.get(k) or '' for k in ('키워드', '행위', '요구조건', '정답'))


def consolidate(root):
    root = Path(root)
    path = root / 'analysis/card_consolidation.json'
    if not path.exists():
        return
    rules = json.loads(path.read_text())['rules']
    outputs = []
    for name in ('all.csv', 'all_wrong.csv'):
        path = root / 'sources/original' / name
        with path.open(encoding='utf-8-sig', newline='') as f:
            reader = csv.DictReader(f)
            fields, rows = reader.fieldnames, list(reader)
        converted = []
        for row in rows:
            remaining = set(row['매핑 ID'].split())
            for rule in rules:
                if identity(row) not in [tuple(x) for x in rule['identities']]:
                    continue
                matched = remaining & set(rule['maps'])
                if not matched:
                    continue
                updated = dict(row)
                # 학습제외·학습등급은 뒤의 exclude.py·tier.py 가 정한다.
                # 이 단계의 CSV 에는 그 칸이 아직 없으므로 헤더에 있는 칸만 반영한다.
                updated.update({k: v for k, v in rule['after'].items() if k in fields})
                updated['매핑 ID'] = ' '.join(sorted(matched))
                converted.append(updated)
                remaining -= matched
            if remaining or not row['매핑 ID'].strip():
                updated = dict(row)
                updated['매핑 ID'] = ' '.join(sorted(remaining))
                converted.append(updated)
        merged = {}
        for row in converted:
            key = identity(row)
            if key not in merged:
                merged[key] = row
                continue
            target = merged[key]
            for field in ('타입', '세부', '학습제외'):
                if target.get(field, '') != row.get(field, ''):
                    raise ValueError(f'Conflicting {field} while merging {key}')
            if target.get('이미지') and row.get('이미지') and target['이미지'] != row['이미지']:
                raise ValueError(f'Multiple images require explicit review: {key}')
            target['이미지'] = target.get('이미지') or row.get('이미지', '')
            if target.get('출제형태') != row.get('출제형태'):
                target['출제형태'] = '둘 다' if target['이미지'] else '텍스트만'
            target['매핑 ID'] = ' '.join(sorted(set(target['매핑 ID'].split()) | set(row['매핑 ID'].split())))
            if row.get('학습등급') == '필수':
                target['학습등급'] = '필수'
        # A source-specific split must not reuse the CSV's display row number.
        numbers = [int(m.group(2)) for r in rows
                   if (m := re.fullmatch(r'([A-Za-z]+)(\d+)', r.get('고유넘버', '')))]
        next_number = max(numbers, default=0) + 1
        used = set()
        for row in merged.values():
            number = row.get('고유넘버', '')
            if number in used:
                match = re.fullmatch(r'([A-Za-z]+)(\d+)', number)
                if not match:
                    raise ValueError(f'Unsupported duplicate row number: {number}')
                row['고유넘버'] = f'{match.group(1)}{next_number:04d}'
                next_number += 1
            used.add(row.get('고유넘버', ''))
        outputs.append((path, fields, list(merged.values())))
    # A card shared by both decks must retain its image when rebuilt from either.
    targets = {identity(rule['after']) for rule in rules}
    shared = {}
    for _, _, rows in outputs:
        for row in rows:
            if identity(row) in targets:
                shared.setdefault(identity(row), []).append(row)
    for key, rows in shared.items():
        images = {r.get('이미지') for r in rows if r.get('이미지')}
        if len(images) > 1:
            raise ValueError(f'Multiple images require explicit review: {key}')
        for field in ('타입', '세부', '학습제외', '연월일'):
            if len({r.get(field, '') for r in rows}) > 1:
                raise ValueError(f'Conflicting {field} across decks: {key}')
        if images:
            form = '둘 다' if any(r.get('출제형태') != '이미지만' for r in rows) else '이미지만'
            for row in rows:
                row['이미지'] = next(iter(images))
                row['출제형태'] = form
    for path, fields, rows in outputs:
        with path.open('w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)


if __name__ == '__main__':
    consolidate(Path(os.environ.get('HISTORYK_PIPELINE', Path(__file__).resolve().parents[2])))
