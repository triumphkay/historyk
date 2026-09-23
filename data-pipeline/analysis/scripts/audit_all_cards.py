#!/usr/bin/env python3
"""Read-only audit of every consolidated learning card and its source mappings."""

from __future__ import annotations

import csv
import json
import re
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DB = ROOT / "output" / "historyk.db"
ORIGINAL = ROOT / "sources" / "original"
VERIFIED = ROOT / "analysis" / "verified"
OUT_CSV = ROOT / "analysis" / "FULL_CARD_REVIEW_2026-09-23.csv"
OUT_MD = ROOT / "analysis" / "FULL_CARD_REVIEW_2026-09-23.md"

ALLOWED_SUBS = {
    "관련 지역/장소": {"-"},
    "대립 상대": {"-"},
    "문화유산 명칭": {"-"},
    "문화유산/양식": {"기록", "유산"},
    "설명": {"-"},
    "소속 단체/부대": {"단체", "부대"},
    "신분/사회": {"신분", "풍속"},
    "실시한 국왕": {"-"},
    "종교/사상": {"-"},
    "주도/관련 인물": {"-"},
    "체결 조약/법령": {"법령", "조약", "헌법"},
    "촉발/관련 사건": {"결과", "관련", "원인"},
    "해당 시대/국가": {"-", "나라", "선사", "시대", "왕", "정부"},
    "해당 제도/기구": {"개혁", "기구", "제도"},
}

EXPECTED_TYPES = {
    "문화유산/양식": {"문화"},
    "소속 단체/부대": {"단체"},
    "주도/관련 인물": {"인물"},
    "체결 조약/법령": {"제도"},
    "촉발/관련 사건": {"사건"},
    "해당 제도/기구": {"제도", "단체"},
}

GENERIC = {
    "사건", "운동", "제도", "정책", "개혁", "시기", "국가", "정부", "왕",
    "전쟁", "전투", "인물", "문화", "사회", "경제", "정치", "종교", "불교",
    "유교", "천문", "무역", "교역", "독립운동", "민주화 운동", "농민 운동",
    "빈민 구휼", "군부 독재", "제사", "암살", "순한글", "금속활자",
}

PERIOD_WORDS = re.compile(
    r"(?:상대|중대|하대|전기|후기|세도정치기|개항기|무신집권기|원간섭기|"
    r"흥선대원군 섭정기|무단통치기|문화통치기|민족말살기)"
)


def compact(value: str) -> str:
    return re.sub(r"[^0-9A-Za-z가-힣]", "", value or "")


def period_loose(value: str) -> str:
    return compact(PERIOD_WORDS.sub("", value or ""))


def source_item(verified: dict[tuple[int, int], dict], map_id: str):
    try:
        session = int(map_id[:2])
        qnum = int(map_id[2:4])
        slot = int(map_id[4])
        part = int(map_id[5:7])
    except (TypeError, ValueError):
        return None
    question = verified.get((session, qnum))
    if not question:
        return None
    if slot == 0:
        items = question.get("passage", [])
        return items[part - 1] if 0 < part <= len(items) else None
    return next(
        (item for item in question.get("options", []) if int(item.get("n", -1)) == slot),
        None,
    )


def main():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    cards = [dict(row) for row in db.execute("SELECT * FROM cards ORDER BY keyword, req, sub, answer")]
    sources = defaultdict(list)
    for row in db.execute("SELECT * FROM card_sources ORDER BY session, qnum, slot, map_id"):
        sources[row["card_id"]].append(dict(row))

    verified = {}
    for path in sorted(VERIFIED.glob("*.json")):
        session = int(path.stem)
        for question in json.loads(path.read_text(encoding="utf-8")):
            verified[(session, int(question["number"]))] = question

    by_relation = defaultdict(set)
    by_keyword = defaultdict(list)
    keyword_types = defaultdict(set)
    for card in cards:
        by_relation[(card["keyword"], card["req"], card["sub"])].add(card["answer"])
        by_keyword[card["keyword"]].append(card)
        if card["type"]:
            keyword_types[card["keyword"]].add(card["type"])

    reviewed = []
    for card in cards:
        flags = []
        evidence = []
        severity = 0
        req, sub = card["req"], card["sub"]

        if req not in ALLOWED_SUBS or sub not in ALLOWED_SUBS[req]:
            flags.append("요구조건 세부값 오류")
            severity = max(severity, 3)

        answers = by_relation[(card["keyword"], req, sub)]
        # Multiple answers are an intentional quiz feature. They are retained as one
        # prompt group and are not an error by themselves. Image cards remain separated
        # by image_id even though their visible keyword is the common placeholder.
        if len(answers) > 1 and card["keyword"] != "[사진]":
            evidence.append("허용된 복수 답: " + " / ".join(sorted(answers)))

        ck, ca = compact(card["keyword"]), compact(card["answer"])
        if ck and ca and (ck == ca or (len(ca) >= 4 and ca in ck)):
            flags.append("키워드에 정답 노출")
            severity = max(severity, 2)

        if card["keyword"].strip() in GENERIC:
            flags.append("단서 범위 과다")
            severity = max(severity, 1)

        # A relation extracted only from a wrong option is not independently
        # confirmed by the official correct-answer path. It may still be true,
        # but must receive a separate factual review before being taught as fact.
        if not card["in_answer_deck"] and card["in_wrong_pool"]:
            flags.append("오답 선택지 전용 관계")
            severity = max(severity, 2)
            if card["exam_count"] == 1:
                evidence.append("오답 선택지에서 1회만 등장")

        known_answer_types = keyword_types.get(card["answer"], set())
        expected = EXPECTED_TYPES.get(req)
        if expected and known_answer_types and not (known_answer_types & expected):
            flags.append("요구조건과 정답 종류 의심")
            evidence.append("정답의 다른 카드 타입: " + ", ".join(sorted(known_answer_types)))
            severity = max(severity, 2)

        missing_questions = []
        changed_relations = []
        source_answers = set()
        for source in sources[card["card_id"]]:
            try:
                source_key = (int(source["map_id"][:2]), int(source["map_id"][2:4]))
            except (TypeError, ValueError):
                source_key = None
            if source_key not in verified:
                missing_questions.append(source["map_id"])
                continue
            item = source_item(verified, source["map_id"])
            if not item:
                # Some map ids point to a combined target/timeline item rather than a
                # simple passage/options index. The question still exists and is checked
                # through its consolidated card source, so this is not an error by itself.
                continue
            source_answer = str(item.get("answer", "")).strip()
            source_hint = str(item.get("hint", "")).strip()
            if source_answer:
                source_answers.add(source_answer)
            same_answer = (
                compact(source_answer) == ca
                or period_loose(source_answer) == period_loose(card["answer"])
                or (compact(source_answer) and compact(source_answer) in ca)
                or (ca and ca in compact(source_answer))
            )
            same_hint = (
                compact(source_hint) == ck
                or (compact(source_hint) and compact(source_hint) in ck)
                or (ck and ck in compact(source_hint))
            )
            if source_answer and not same_answer and not same_hint:
                changed_relations.append(
                    f"{source['map_id']}: {source_hint}→{source_answer}"
                )

        if missing_questions:
            flags.append("원문 분석 연결 없음")
            evidence.append("문항 없음: " + " ".join(missing_questions))
            severity = max(severity, 3)
        if changed_relations:
            flags.append("원문 분석과 관계 변경")
            evidence.append("; ".join(changed_relations[:5]))
            severity = max(severity, 2)

        if not sources[card["card_id"]]:
            flags.append("출처 없음")
            severity = max(severity, 3)

        status = "우선 재검토" if severity >= 3 else "재검토" if severity == 2 else "주의" if severity == 1 else "구조상 정상"
        reviewed.append({
            "card_id": card["card_id"],
            "상태": status,
            "심각도": severity,
            "키워드": card["keyword"],
            "타입": ">".join(x for x in (card["type"], card["type_sub"]) if x),
            "요구조건": req,
            "세부": sub,
            "정답": card["answer"],
            "출처수": len(sources[card["card_id"]]),
            "정답출처수": card["answer_count"],
            "플래그": " | ".join(flags),
            "근거": " | ".join(evidence),
        })

    fields = list(reviewed[0])
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(reviewed)

    statuses = Counter(row["상태"] for row in reviewed)
    flag_counts = Counter(
        flag
        for row in reviewed
        for flag in row["플래그"].split(" | ")
        if flag
    )
    priority = [row for row in reviewed if row["심각도"] >= 2]
    lines = [
        "# 전체 키워드 1차 전수 재검토",
        "",
        "작성일: 2026-09-23",
        "",
        "## 범위",
        "",
        f"- 통합 카드: {len(cards):,}장",
        f"- 출처 연결: {sum(len(value) for value in sources.values()):,}건",
        f"- 원문 문항 분석: {len(verified):,}문항",
        "- 이 단계는 모든 행을 구조적으로 검사한 결과다. 역사 사실의 독립 검증 완료 표시는 아니다.",
        "",
        "## 확정 정리 규칙",
        "",
        "- `폐비 윤씨 사사 사건 → 조선 전기 연산군` 카드는 제거한다.",
        "- 기존 `폐비 윤씨 사사 사건 → 갑자사화` 관계와 `갑자사화 → 조선 전기 연산군` 관계를 사용한다.",
        "- 따라서 학습 연결은 `폐비 윤씨 사사 사건 → 갑자사화 → 조선 전기 연산군`으로 정리한다.",
        "- 앞단 키워드를 더 구체화할 필요가 있으면 `폐비 윤씨 사사 사건을 빌미로 신하 숙청 → 갑자사화`로 변경하되, 동일 관계를 중복 생성하지 않는다.",
        "- `신유박해 원인 → 황사영 백서 사건`은 인과 방향이 잘못되었으므로 그대로 사용하지 않는다.",
        "- 이 카드는 타입을 `설명`으로 하고 `신유박해 중 피신하여 백서 작성 → 황사영 백서 사건`으로 수정한다.",
        "- 기존 `황사영 백서 사건 → 신유박해` 및 `황사영 백서 사건 → 조선 세도정치기 순조·1801년` 관계도 유지한다.",
        "- `김사미·효심의 난 → 경주`는 잘못된 지역 관계이므로 수정한다. 김사미만 가리키는 원문은 `김사미의 난 → 운문(청도)`로 정리하고, 두 봉기를 함께 다루면 `김사미·효심의 난 → 운문(청도)·초전(울산)`으로 구분한다.",
        "- `동양 척식 주식회사 → 토지 조사 사업`은 화폐 정리 사업 문항의 오답 문장에서 파생된 잘못된 관계이므로 카드를 제거하며 대체 카드를 만들지 않는다.",
        "- 동일한 `키워드 + 요구조건 + 세부`에 정답이 여러 개인 것은 허용하며, 복수 선택 문제의 정답 집합으로 사용한다.",
        "- 단, 임명자/임명 대상처럼 관계 역할이 다르거나 표기·범위만 다른 답은 복수 정답으로 처리하지 않고 관계 분리 또는 정규화한다.",
        "",
        "## 상태 집계",
        "",
        "| 상태 | 카드 수 |",
        "|---|---:|",
    ]
    for name in ("우선 재검토", "재검토", "주의", "구조상 정상"):
        lines.append(f"| {name} | {statuses[name]:,} |")
    lines.extend(["", "## 플래그 집계", "", "| 플래그 | 카드 수 |", "|---|---:|"])
    for name, count in flag_counts.most_common():
        lines.append(f"| {name} | {count:,} |")
    lines.extend([
        "",
        "## 우선 재검토 목록",
        "",
        "| 상태 | 키워드 | 요구조건 | 세부 | 정답 | 플래그 |",
        "|---|---|---|---|---|---|",
    ])
    for row in priority:
        vals = [row[k].replace("|", "/") for k in ("상태", "키워드", "요구조건", "세부", "정답", "플래그")]
        lines.append("| " + " | ".join(vals) + " |")
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"cards={len(cards)} sources={sum(len(value) for value in sources.values())} questions={len(verified)}")
    print("statuses", dict(statuses))
    print("flags", dict(flag_counts))
    print(f"wrote {OUT_CSV}")
    print(f"wrote {OUT_MD}")


if __name__ == "__main__":
    main()
