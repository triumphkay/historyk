#!/usr/bin/env python3
"""Clear resolved review notes through the web API so their text stays in history."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def request(base: str, path: str, token: str = "", payload: dict | None = None) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    headers = {"Host": base.rsplit("/", 1)[-1]}
    if token:
        headers["X-Review-Token"] = token
    if data is not None:
        headers["Content-Type"] = "application/json"
    with urlopen(Request(base + path, data=data, headers=headers), timeout=130) as response:
        return json.loads(response.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("card_ids", nargs="+")
    parser.add_argument("--base", default="http://127.0.0.1:8765")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    token = request(args.base, "/api/session")["token"]
    catalog = request(args.base, "/api/cards")["cards"]
    store_path = Path(__file__).resolve().parents[1] / "analysis" / "review_edits.json"
    entries = json.loads(store_path.read_text(encoding="utf-8"))["entries"]
    cleared = []
    for edit_key in args.card_ids:
        entry = entries.get(edit_key)
        if not entry:
            raise SystemExit(f"검토 기록을 찾지 못함: {edit_key}")
        values = entry["after"]
        card_type, _, type_sub = values["타입"].partition(">")
        matches = [card for card in catalog if all([
            card["keyword"] == values["키워드"], card["type"] == card_type,
            (card["type_sub"] or "") == type_sub, card["req"] == values["요구조건"],
            (card["sub"] or "-") == values["세부"], card["answer"] == values["정답"],
            (card["date"] or "") == values["연월일"],
        ])]
        if len(matches) != 1:
            raise SystemExit(f"현재 카드 식별 실패: {edit_key} {values['키워드']} ({len(matches)}개)")
        card_id = matches[0]["card_id"]
        detail = request(args.base, "/api/card/" + card_id)
        edit = detail.get("edit") or {}
        note = edit.get("note", "")
        if edit.get("status") != "확인 완료" or not note.strip():
            raise SystemExit(f"대상 조건 불일치: {card_id} {detail['card']['keyword']}")
        print(f"{'CLEAR' if args.apply else 'WOULD_CLEAR'} {card_id} {detail['card']['keyword']}")
        if args.apply:
            result = request(args.base, "/api/save", token, {
                "card_id": card_id,
                "revision": detail["revision"],
                "values": detail["values"],
                "status": "확인 완료",
                "note": "",
            })
            card_id = result["card_id"]
            after = request(args.base, "/api/card/" + card_id)
            if after["edit"]["note"] or after["edit"]["history"][-1].get("note") != note:
                raise SystemExit(f"이력 보존 검증 실패: {card_id}")
            cleared.append((card_id, after["card"]["keyword"]))
    print(f"cleared={len(cleared)}")


if __name__ == "__main__":
    main()
