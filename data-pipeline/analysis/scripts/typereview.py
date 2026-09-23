# -*- coding: utf-8 -*-
"""HOLD.csv 의 타입 미정 키워드를 하나씩 보며 고르는 페이지 -> sources/original/TYPE_REVIEW.html
   고른 결과는 페이지의 "CSV 저장" -> TYPE_REVIEW_checked.csv 로 같은 폴더에 넣는다."""
import csv, json, os, sys, ast
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiz as Q
B = os.path.expanduser("~/mnt/historyk/data-pipeline")
D = f"{B}/sources/original"
TYPES = [("인물", ["인물", "인물>별칭"]),
         ("단체", ["단체", "단체>국가", "단체>기관", "단체>신분"]),
         ("사건", ["사건", "사건>활동"]),
         ("제도", ["제도", "제도>정책", "제도>법령", "제도>조약", "제도>기구"]),
         ("문화", ["문화", "문화>유산", "문화>기록", "문화>풍속", "문화>사상"]),
         ("장소", ["장소", "장소>지역"]),
         ("시대", ["시대", "시대>왕", "시대>정권"]),
         ("설명", ["설명", "설명>연호"])]
ALLT = [t for _, ts in TYPES for t in ts]
# Claude 가 붙인 후보 (틀릴 수 있다 — 고르는 사람이 판단). 두 번째 값은 참고 메모
SUG = {
 "12배 배상": ("제도>법령", "부여의 법"), "38선": ("장소>지역", ""), "국자감 7재 개설": ("제도>정책", ""),
 "기벌포": ("장소>지역", ""), "기이편": ("문화>기록", "삼국유사의 편"), "도살성·금현성": ("장소>지역", ""),
 "도약정·부약정": ("제도>기구", "향약의 임원"), "러시아": ("단체>국가", ""), "별자리": ("문화", "천문"),
 "보통학교 4년": ("제도>정책", "수업 연한"), "삼국 간섭 결과": ("사건", ""), "삼국 간섭 배경": ("사건", ""),
 "삼국 시대 학습 활동": ("설명", "키워드로 쓸 만한지 점검"), "서양의 상선": ("사건", "이양선 출몰"),
 "서인": ("단체", "붕당"), "세계 기록 유산": ("문화>기록", "키워드로 쓸 만한지 점검"),
 "세계 기록 유산 등재": ("사건", ""), "소부리 벌판": ("장소>지역", ""), "식민지 근대 도시": ("설명", "키워드로 쓸 만한지 점검"),
 "신경향파": ("문화>사상", "문학 경향"), "신한국 최초의 1일": ("설명", "키워드로 쓸 만한지 점검"),
 "신흥 무인 세력": ("단체>신분", ""), "씨름": ("문화>유산", "김홍도 그림"), "양반": ("단체>신분", ""),
 "여각": ("단체>기관", "상인·숙박 시설"), "영국 상인 100리 활동 제약": ("제도>조약", ""), "왕건": ("인물", ""),
 "외부 세계에 대한 인식": ("설명", "키워드로 쓸 만한지 점검"), "원종·애노 사벌주 반란": ("사건", ""),
 "유·불·도 삼교": ("문화>사상", ""), "윤지충": ("인물", ""), "이사금": ("설명", "왕호"), "이인좌": ("인물", ""),
 "일길찬·사찬": ("제도", "관등"), "일본 상인 10리 활동 제약": ("제도>조약", ""), "일부 지역": ("설명", "키워드로 쓸 만한지 점검"),
 "자유부인": ("문화>기록", "소설"), "자치통감 참조": ("문화>기록", ""), "저화": ("제도>정책", "지폐"),
 "전차": ("문화>풍속", "근대 문물"), "정과정": ("문화>기록", "고려 가요"), "조선 중립화론을 건의": ("사건", ""),
 "조선인 본위 교육": ("사건", "요구 사항"), "종묘 제향 의식": ("문화>풍속", ""), "중국 연": ("단체>국가", ""),
 "척화주전론 주장": ("문화>사상", ""), "청계 피복 노동 조합": ("단체>기관", ""), "한일 관계 사료집": ("문화>기록", ""),
 "혁명적 농민 조합": ("단체>기관", ""), "호족 세력 성장": ("사건", ""), "호족 세력이 성장": ("사건", ""),
 "호족 약화": ("사건", ""), "인구 비례": ("제도>정책", "총선거 원칙"), "후금": ("단체>국가", ""),
}
def lst(v):
    if isinstance(v, list): return v
    try: return ast.literal_eval(v)
    except Exception: return [str(v)]
RAW, VER = {}, {}
def raw(s, n):
    if s not in RAW:
        RAW[s] = {str(q["number"]): q for q in json.load(open(f"{D}/{s}.json", encoding="utf-8"))}
        VER[s] = {str(q["number"]): q for q in json.load(open(f"{B}/analysis/verified/{s}.json", encoding="utf-8"))}
    return RAW[s].get(str(n)), VER[s].get(str(n))
cards = {}
for f in ("all.csv", "all_wrong.csv"):
    for r in csv.DictReader(open(f"{D}/{f}", encoding="utf-8-sig")): cards.setdefault((r["키워드"], r["정답"]), r)
rows = []
for h in csv.DictReader(open(f"{D}/HOLD.csv", encoding="utf-8-sig")):
    if h["타입"].strip(): continue
    k = h["고유 키워드"]; c = cards.get((k, h["정답"]), {})
    sub = c.get("세부") or "-"
    qs = {}
    for t in ALLT:
        card = {"키워드": k, "타입": t, "요구조건": h["표준 요구조건"], "세부": sub, "정답": h["정답"]}
        try: qs[t] = Q.ask(card, "text")
        except Exception: qs[t] = ""
    ctx = []
    for m in h["매핑 ID"].split():
        s, n, o = m[:2], int(m[2:4]), int(m[4])
        rq, vq = raw(s, n)
        if not rq: continue
        opts = lst(rq.get("options", []))
        hint = ""
        if vq:
            if o == 0:
                i = int(m[5:7]) - 1; ps = vq.get("passage", [])
                hint = ps[i]["hint"] if 0 <= i < len(ps) else ""
            else:
                hint = next((x["hint"] for x in vq.get("options", []) if x["n"] == o), "")
        ctx.append({"id": f"{s}회 {n}번" + (" " + "①②③④⑤"[o - 1] if o else " 지문"), "q": rq.get("question", ""),
                    "p": lst(rq.get("passage-origin", [])), "o": opts, "on": o, "ans": int(rq.get("answer") or 0), "hint": hint})
    sg = SUG.get(k, ("", ""))
    rows.append({"k": k, "gu": h["구분"], "req": h["표준 요구조건"], "sub": sub, "a": h["정답"], "map": h["매핑 ID"],
                 "sug": sg[0], "note": sg[1], "qs": qs, "ctx": ctx})
html = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "typereview_tpl.html"), encoding="utf-8").read()
html = html.replace("__ROWS__", json.dumps(rows, ensure_ascii=False)).replace("__TYPES__", json.dumps(TYPES, ensure_ascii=False))
open(f"{D}/TYPE_REVIEW.html", "w", encoding="utf-8").write(html)
print(f"타입 검토 {len(rows)}건 -> TYPE_REVIEW.html  (후보 없는 키워드: {[r['k'] for r in rows if not r['sug']]})")
