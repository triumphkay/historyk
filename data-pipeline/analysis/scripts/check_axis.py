# -*- coding: utf-8 -*-
"""정답의 축과 요구조건이 맞는지 검사한다 (K 결정 2026-10-19).

   규칙 — 정답이 무엇이냐가 요구조건을 정한다.
     왕 이름(고려 성종, 대한제국 고종 …)  → 실시한 국왕 · 해당 시대(세부 왕·왕·연도)
     시대·정부 이름(조선 후기, 대한제국, 대한민국 박정희 정부 …) → 해당 시대
     나라 이름(고구려, 고려, 조선 …)      → 해당 국가
   연표표(analysis/timeline.json)와 왕대 순서표(analysis/king_order.json)를 기준으로 본다.
   통일신라·발해·후백제·대한제국·고려처럼 두 표에 다 있는 이름은 둘 다 허용한다.

   2026-10-16 질문 일괄 작업에서 '대한제국은 나라 이름이니까' 라고 보고 '해당 국가' 축에 둔
   카드 9장이 실제로는 시기를 묻는 문항이었다 (K 지적 2026-10-19). 같은 실수를 사람이 매번
   눈으로 잡지 않게 이 검사를 둔다.

   쓰는 법
     python3 check_axis.py --db                  카드 DB 전체를 본다
                                                (정답 축 ↔ 요구조건, 요구조건+세부 조합 둘 다)
     python3 check_axis.py --csv ~/hk/78.csv     mkcsv.py 가 뽑은 회차 CSV 를 본다
   맞지 않는 행이 있으면 목록을 찍고 1 로 끝난다."""
import json,os,sys,csv,sqlite3,re
P=os.path.expanduser("~/mnt/historyk/data-pipeline")

def tables(root=P):
    T=json.load(open(f"{root}/analysis/timeline.json",encoding="utf-8"))
    K=json.load(open(f"{root}/analysis/king_order.json",encoding="utf-8"))
    eras={e["label"] for e in T["eras"]}
    states={s["label"] for s in T["states"]}
    kings=set()
    for dy in K["dynasties"]:
        for k in dy["kings"]: kings.add(k["full"])
    for p in K.get("same_person",[]): kings|={p["a"],p["b"]}
    return eras,states,kings

def axes(answer,eras,states,kings):
    """정답 하나가 어느 축의 이름인지 — 복수 정답은 '·' 로 갈라 합집합을 본다."""
    out=set()
    for a in [x.strip() for x in (answer or "").split("·") if x.strip()]:
        if a in kings:  out.add("왕")
        if a in eras:   out.add("시대")
        if a in states: out.add("국가")
    return out

#  축 : 허용되는 (요구조건, 세부) — 세부가 None 이면 아무 세부나 된다
OK={"왕":  [("실시한 국왕",None),("해당 시대","왕"),("해당 시대","왕·연도")],
    "시대":[("해당 시대",None)],
    "국가":[("해당 국가",None),("상대 국가",None),("대립 상대",None)]}
#  정답이 축 이름이어도 축을 묻는 카드가 아닌 요구조건 — 검사에서 빼준다
#  (예: '고려와 관련된 인물은?' 이 아니라 '서희 → 고려' 같은 건 없지만,
#   '맞서 싸운 나라' 는 국가 축이고 '관련 지역' 처럼 축과 무관한 것은 애초에 걸리지 않는다)
SKIP_REQ={"주도/관련 인물","문화유산/양식","문화유산 명칭","촉발/관련 사건","소속 단체/부대",
          "해당 제도/기구","체결 조약/법령","관련 지역/장소","종교/사상","신분/사회","설명",
          "해당 주체","설립 주체"}

def bad(req,sub,ax):
    """요구조건이 정답의 축과 맞지 않으면 어긋난 축을 돌려준다."""
    if not ax or req in SKIP_REQ: return None
    for a in ax:
        for r,s in OK[a]:
            if req==r and (s is None or (sub or "-")==s): return None
    return ax

def check_db(root=P):
    eras,states,kings=tables(root)
    db=sqlite3.connect(f"file:{root}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
    out=[]
    for c in db.execute("select card_id,keyword,req,sub,answer,tier from cards where excluded is null"):
        ax=axes(c["answer"],eras,states,kings)
        if bad(c["req"],c["sub"],ax):
            out.append((c["card_id"],c["tier"],c["keyword"],f'{c["req"]}/{c["sub"] or "-"}',c["answer"],"·".join(sorted(ax))))
    db.close(); return out

def check_combo(root=P):
    """요구조건+세부 조합이 requirements 표에 있는지 본다.
       없는 조합은 질문을 만들 때 분류 이름('체결 조약/법령')이 질문 칸에 그대로 끼어든다
       (2026-10-15 에 고친 증상). 2·3차 묶음에서 타입의 세부로 요구조건의 세부를 덮은 버그도
       이 검사로 잡혔다 (2026-10-19)."""
    db=sqlite3.connect(f"file:{root}/canonical/cards.sqlite3?mode=ro",uri=True); db.row_factory=sqlite3.Row
    ok={(r["req"],r["sub"] or "-") for r in db.execute("select req,sub from requirements")}
    out=[]
    for c in db.execute("select card_id,keyword,req,sub,answer,tier from cards where excluded is null"):
        if (c["req"],c["sub"] or "-") not in ok:
            out.append((c["card_id"],c["tier"],c["keyword"],f'{c["req"]}/{c["sub"] or "-"}',c["answer"],"requirements 표에 없는 조합"))
    db.close(); return out

# mkcsv.py 는 '해당 시대/국가' 를 아직 둘로 가르지 않은 옛 이름으로 뽑는다.
# 그래서 CSV 검사는 '시대·정부·왕 이름이 시대/국가 축 밖으로 나갔는지' 만 본다.
# 2026-10-21: 2026-09-23 에 '해당 시대/국가' 가 '해당 국가'(어디) 와 '해당 시대'(언제) 로 갈렸는데
#             이 표만 옛 이름이 남아 78·79 초안 검사가 통째로 헛돌았다 (K 지적).
CSV_OK={"왕":{"실시한 국왕","해당 시대"},"시대":{"해당 시대"},
        "국가":{"해당 국가","대립 상대","상대 국가"}}   # 맞서 싸운 나라도 국가 축이다
def check_csv(path,root=P):
    eras,states,kings=tables(root)
    out=[]
    with open(os.path.expanduser(path),encoding="utf-8-sig") as fp:
        for row in csv.DictReader(fp):
            req=(row.get("표준 요구조건") or "").strip()
            ax=axes(row.get("정답"),eras,states,kings)
            if not ax or req in SKIP_REQ: continue
            if any(req in CSV_OK[a] for a in ax): continue
            out.append((row.get("매핑 ID",""),"",row.get("고유 키워드",""),req,row.get("정답",""),"·".join(sorted(ax))))
    return out

def report(rows,what):
    if not rows:
        print(f"[축 검사] {what}: 어긋난 행 없음"); return 0
    print(f"[축 검사] {what}: 어긋난 행 {len(rows)}건 — 정답이 ○○ 축 이름인데 요구조건이 다르다")
    for a,b,kw,req,ans,ax in rows:
        print(f"   {a} {b} | {kw[:28]:30} | {req:18} → {ans:24} (정답 축: {ax})")
    return 1

if __name__=="__main__":
    if "--db" in sys.argv:
        rc=report(check_db(),"카드 DB (정답 축 ↔ 요구조건)")
        rc|=report(check_combo(),"카드 DB (요구조건+세부 조합)")
        sys.exit(rc)
    if "--csv" in sys.argv:
        p=sys.argv[sys.argv.index("--csv")+1]
        sys.exit(report(check_csv(p),os.path.basename(p)))
    print(__doc__); sys.exit(2)
