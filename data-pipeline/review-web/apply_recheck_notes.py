#!/usr/bin/env python3
"""Apply the explicitly approved recheck-note corrections through the review API."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


BASE = "http://127.0.0.1:8765"
ROOT = Path(__file__).resolve().parents[1]

CHANGES = {
    "2d574375c5a2": {"키워드": "대표 여운형", "타입": "설명", "요구조건": "해당 제도/기구", "세부": "기구"},
    "c80abb63e8d0": {"정답": "덕수궁 중명전"},
    "fabc8159322f": {"타입": "사건"},
    "5f2cfaf65081": {"타입": "설명"},
    "0efb4d5bcd19": {"타입": "설명"},
    "e3c99e7c4e3c": {"타입": "설명"},
    "b6dcde1474dd": {"타입": "설명"},
    "aaee16dbe2d5": {"타입": "설명", "세부": "유산"},
    "58f0c137d5b1": {"타입": "사건"},
    "c72a649aeaaf": {"타입": "설명"},
    "2cf8275d83eb": {"타입": "사건"},
    "3e1f8bac654e": {"타입": "설명"},
    "66212b85289f": {"요구조건": "촉발/관련 사건", "세부": "관련", "정답": "임진왜란"},
    "8f52e8155f8c": {"타입": "설명", "정답": "신간회 창립"},
    "5eb9591cf88d": {"타입": "설명"},
    "e4e02a41188c": {"타입": "사건"},
    "d3601bdb4689": {"타입": "설명"},
    "2d8f92f2f0cc": {"세부": "-"},
}


def api(path: str, token: str = "", payload: dict | None = None) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode() if payload is not None else None
    headers = {"Host": "127.0.0.1:8765"}
    if token:
        headers["X-Review-Token"] = token
    if data is not None:
        headers["Content-Type"] = "application/json"
    try:
        with urlopen(Request(BASE + path, data=data, headers=headers), timeout=130) as response:
            return json.loads(response.read())
    except HTTPError as error:
        raise RuntimeError(error.read().decode()) from error


def main() -> None:
    token = api("/api/session")["token"]
    catalog = api("/api/cards")["cards"]
    entries = json.loads((ROOT / "analysis/review_edits.json").read_text(encoding="utf-8"))["entries"]
    for edit_key, changes in CHANGES.items():
        entry = entries[edit_key]
        old = entry["after"]
        card_type, _, type_sub = old["타입"].partition(">")
        matches = [card for card in catalog if all([
            card["keyword"] == old["키워드"], card["type"] == card_type,
            (card["type_sub"] or "") == type_sub, card["req"] == old["요구조건"],
            (card["sub"] or "-") == old["세부"], card["answer"] == old["정답"],
            (card["date"] or "") == old["연월일"],
        ])]
        if len(matches) != 1:
            raise SystemExit(f"현재 카드 식별 실패: {old['키워드']} ({len(matches)}개)")
        detail = api("/api/card/" + matches[0]["card_id"])
        note = detail["edit"]["note"]
        values = dict(detail["values"], **changes)
        print(f"APPLY {old['키워드']} -> {values['키워드']} / {values['정답']}")
        result = api("/api/save", token, {
            "card_id": detail["card"]["card_id"], "revision": detail["revision"],
            "values": values, "status": "확인 완료", "note": "",
        })
        after = api("/api/card/" + result["card_id"])
        if after["values"] != values or after["edit"]["note"] or after["edit"]["history"][-1].get("note") != note:
            raise SystemExit(f"적용 검증 실패: {values['키워드']}")
        catalog = api("/api/cards")["cards"]
        entries = json.loads((ROOT / "analysis/review_edits.json").read_text(encoding="utf-8"))["entries"]
    print(f"applied={len(CHANGES)}")


if __name__ == "__main__":
    main()
