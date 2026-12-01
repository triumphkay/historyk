"use client";
// G-2 카드 검토 — 한 장씩 (HANDOFF H-1). 확인(Enter) · 질문 재검토(Q) · 오답 재검토(W) · 점검 메모(Space → 메모 → Enter) · ← 이전 · → 다음.
// 판정은 누를 때마다 hardcodes/review-decisions.json 에 바로 쓴다(키 review_key, H-6). 확인·점검은 카드 내용을 바꾸지 않으므로 다시 만들지 않는다.
// 한 장 = 정답 하나. 복수 정답 카드는 카드 한 장이고 진행도 한 장으로 센다 (H-4).
// 거르개 (H-8 4번, 주소 ?x=1|2|3): 기본 순서(우선순위) · 교차 1 · 교차 2 · 후순위(교차 3) — 그 교차 검증 순위의 판정 없는 장만 돈다.
// 후순위는 확인과 재검토 버튼만 크게 둔다 (astra·Claude 모두 문제 없다고 본 1,505장을 빨리 훑는다)
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CardDetail, CardList, CardRow, Decision } from "@/lib/cards";
import { BAND, CROSS_TITLE, PRIO_TITLE, XVIEW, band, type CrossView, type Recheck } from "@/lib/review";
import { QuizCard, Details, StatusTag, RecheckTags } from "./CardView";

const XS: CrossView[] = ["", "1", "2", "3"];
const readX = (): CrossView => { const v = new URLSearchParams(window.location.search).get("x") ?? ""; return (XS as string[]).includes(v) ? (v as CrossView) : ""; };

export default function Review() {
  const [list, setList] = useState<CardList | null>(null);
  const [x, setX] = useState<CrossView>("");
  const [key, setKey] = useState<string | null>(null);
  const [card, setCard] = useState<CardDetail | null>(null);
  const [note, setNote] = useState<string | null>(null);   // null 이면 메모 칸이 닫혀 있다
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const pre = useRef(new Map<string, Promise<CardDetail>>());
  const noteRef = useRef<HTMLInputElement>(null);
  // 거르개에서 이번에 본 장 — 판정해도 거르개에 남아 ← 로 돌아갈 수 있다. 거르개를 바꾸면 비운다
  const stick = useRef(new Set<string>());
  const show = (k: string | null) => { if (k) stick.current.add(k); setKey(k); };

  const all = list?.rows ?? [];
  // 거르개: 교차 검증 순위가 맞고 판정 없는 장(판정 뒤 바뀐 장 포함) + 이번에 본 장. 순서는 기본 순서 그대로
  const inView = (r: CardRow, xv: CrossView) => !xv || (r.cross?.rank === Number(xv) && (r.status === "대기" || stick.current.has(r.key)));
  const viewOf = (rs: CardRow[], xv: CrossView) => (xv ? rs.filter((r) => inView(r, xv)) : rs);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const view = useMemo(() => viewOf(all, x), [all, x, key]);   // key: 본 장(stick)이 바뀌면 다시
  const at = useMemo(() => view.findIndex((r) => r.key === key), [view, key]);

  const loadList = useCallback(async () => { const l: CardList = await (await fetch("/api/cards")).json(); setList(l); pre.current.clear(); return l; }, []);
  const fetchCard = (k: string) => {
    let p = pre.current.get(k);
    if (!p) { p = fetch("/api/cards/one?k=" + encodeURIComponent(k)).then((r) => r.json()); pre.current.set(k, p); }
    return p;
  };
  // 다음 카드: 판정 없는 카드가 남은 가장 높은 우선순위 띠에서 — 지금 자리 뒤 → 그 띠의 처음(→ 로 건너뛴 것)부터.
  // 지금 카드가 더 낮은 띠에 있으면 높은 띠로 돌아간다 (K 11-17: 우선 봐야 할 것이 먼저 — 데이터 세션이 다시 만들어
  // 보던 카드가 우선 1 → 2 로 바뀌자 우선 2 안에서 이어 가 우선 1 80장을 건너뛰었다). 거르개에서는 그 거르개 안에서
  const nextOpen = (rs: CardRow[], from: number) => {
    let top = 5;
    for (const r of rs) if (r.status === "대기") top = Math.min(top, band(r));
    const ok = (r: CardRow) => r.status === "대기" && band(r) === top;
    for (let i = from + 1; i < rs.length; i++) if (ok(rs[i])) return rs[i].key;
    for (let i = 0; i <= from && i < rs.length; i++) if (ok(rs[i])) return rs[i].key;
    return null;
  };

  // 처음: 주소의 ?x= 거르개와 ?k= (판정 키 review_key. 옛 키 card_id|정답 도 그 장으로) 또는 판정 없는 첫 카드.
  // 주소의 장은 거르개 순위가 맞으면 판정이 있어도 연다 (목록에서 누른 장)
  useEffect(() => {
    loadList().then((l) => {
      const xv = l.hasCross ? readX() : "";
      setX(xv);
      const k = new URLSearchParams(window.location.search).get("k");
      const r = k ? l.rows.find((r) => r.key === k || r.keys.includes(k)) : undefined;
      if (r && (!xv || r.cross?.rank === Number(xv))) show(r.key);
      else show(nextOpen(viewOf(l.rows, xv), -1));
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [loadList]);
  // 판정 파일·DB 가 바뀌면 다시 읽는다
  useEffect(() => {
    const t = setInterval(async () => {
      const { version } = await (await fetch("/api/cards?v")).json();
      if (list && version !== list.version) loadList();
    }, 3000);
    return () => clearInterval(t);
  }, [list, loadList]);
  // 주소에 거르개와 지금 장을 남긴다 — 다시 열어도 그 자리
  useEffect(() => {
    if (!list) return;
    const p = new URLSearchParams(); if (x) p.set("x", x); if (key) p.set("k", key);
    const s = p.toString();
    window.history.replaceState(null, "", s ? "?" + s : window.location.pathname);
  }, [list, x, key]);

  useEffect(() => {
    if (!key) { setCard(null); return; }
    let live = true;
    fetchCard(key).then((c) => { if (live) { setCard(c); window.scrollTo(0, 0); } });
    const n = nextOpen(view, at); if (n) fetchCard(n);   // 다음 카드를 미리 읽는다
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  // 판정을 쓴다. 확인·점검·재검토는 지금 판정에 얹는다(merge) — 재검토는 전 것에 더하고, K 가 고친 값(수정)은 지킨다 (lib/cards.ts mergeDecision).
  // null 은 판정을 지운다(대기로)
  async function decide(d: Decision | null) {
    if (!key || busy) return;
    setBusy(true); setErr("");
    try {
      const res = await fetch("/api/decide", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ key, decision: d, merge: !!d }) });
      const j = await res.json();
      if (!res.ok) throw new Error(j.error ?? res.statusText);
      const w: Decision | null = j.decision;
      const rs = all.map((r) => r.key === key ? { ...r, status: w?.status ?? "대기", note: w?.note, recheck: w?.recheck, was: undefined, changed: undefined, focus: w ? undefined : r.focus } as CardRow : r);
      setList((l) => l && { ...l, rows: rs });
      pre.current.delete(key);
      setNote(null);
      if (d) { const v = viewOf(rs, x); show(nextOpen(v, v.findIndex((r) => r.key === key))); }
      else setCard((c) => c && { ...c, row: { ...c.row, status: "대기", note: undefined, recheck: undefined, was: undefined, changed: undefined }, decision: undefined });
    } catch (e: any) { setErr("저장 실패: " + e.message); }
    setBusy(false);
  }
  // 재검토 (H-8 1번): 메모 없이 점검으로 쓰고 다음 카드로. 이미 재검토가 있는 장(← 로 돌아온 장)에서 누르면 그 판정에 더한다
  const recheck = (w: Recheck) => decide({ status: "점검", recheck: [w] });
  const go = (i: number) => { if (i >= 0 && i < view.length) { setNote(null); show(view[i].key); } };
  const openNote = () => { setNote(card?.decision?.note ?? ""); setTimeout(() => noteRef.current?.focus(), 0); };
  // 거르개를 바꾸면 그 거르개의 판정 없는 첫 장으로. 기본 순서로 돌아갈 때는 지금 장에 머문다
  const pickX = (xv: CrossView) => {
    stick.current.clear(); setX(xv); setNote(null);
    show(xv ? nextOpen(viewOf(all, xv), -1) : key ?? nextOpen(all, -1));
  };

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (note !== null || e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(t.tagName)) return;
      // 판정 키는 누르고 있어도 한 번만 — 여러 장이 한꺼번에 넘어가지 않게. Q·W 는 자판 자리(code)로 본다 — 한글 자판(ㅂ·ㅈ)에서도 된다
      if (e.repeat && (e.key === "Enter" || e.key === " " || e.code === "KeyQ" || e.code === "KeyW")) { e.preventDefault(); return; }
      if (e.key === "Enter") { e.preventDefault(); decide({ status: "확인" }); }
      else if (e.key === " ") { e.preventDefault(); openNote(); }
      else if (e.code === "KeyQ") { e.preventDefault(); recheck("질문"); }
      else if (e.code === "KeyW") { e.preventDefault(); recheck("오답"); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(at - 1); }
      else if (e.key === "ArrowRight") { e.preventDefault(); go(at + 1); }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  });

  // 진행 — 판정(확인·점검·수정)이 있는 장 / 그 묶음의 장 전체 (학습 대상·제외 모두, 복수 정답 카드는 한 장).
  // 기본 순서에서는 우선순위별(H-5), 거르개에서는 교차 검증 순위별(H-8)
  const prog = useMemo(() => {
    const of = (f: (r: CardRow) => boolean) => { const rs = all.filter(f); return { done: rs.filter((r) => r.status !== "대기").length, total: rs.length }; };
    const b = (n: number) => of((r) => band(r) === n), c = (n: number) => of((r) => r.cross?.rank === n);
    return { p1: b(1), p2: b(2), none: b(3), x1: c(1), x2: c(2), x3: c(3), chk: all.filter((r) => r.status === "점검").length, left: all.filter((r) => r.status === "대기").length };
  }, [all]);

  if (!list) return <main className="wrap">불러오는 중…</main>;
  const row = at >= 0 ? view[at] : null;
  const cur = card && card.row.key === key ? card : null;
  const status = row?.status ?? "대기";
  const fast = x === "3";   // 후순위 — 확인·재검토만 크게
  const big = fast ? " big" : "", small = fast ? " small" : "";
  const xp = { "1": prog.x1, "2": prog.x2, "3": prog.x3 } as const;
  const left = x ? xp[x].total - xp[x].done : prog.left;
  return (
    <main className="wrap review">
      <header>
        <h1>카드 검토</h1>
        {list.hasCross && <span className="xview">{XS.map((v) => (
          <button key={v} tabIndex={-1} className={x === v ? "on" : ""} onClick={() => pickX(v)}
            title={v ? `${CROSS_TITLE[Number(v) as 1 | 2 | 3]} · 판정 없는 장 ${xp[v].total - xp[v].done} / ${xp[v].total}` : "우선순위 1 → 2 → 검토 대상 → 나머지 (H-5)"}>
            {XVIEW[v]}{v && <> <b>{xp[v].total - xp[v].done}</b></>}</button>))}</span>}
        {row && <span className="dim small">{x ? XVIEW[x] + " · " : ""}{BAND[band(row)]}{row.group < 3 && (row.excluded ? " · 학습 제외" : " · 학습 대상")} · {x ? "거르개" : "전체"} {at + 1} / {view.length.toLocaleString()} · 판정 없는 카드 {left.toLocaleString()}</span>}
        <nav><a href="/cards/check">점검 모음 ({prog.chk})</a> · <a href="/cards/list">목록</a> · <a href="/">키워드</a></nav>
      </header>
      {list.error && <pre className="err">읽기 오류{"\n"}{list.error}</pre>}
      {err && <pre className="err">{err}</pre>}

      {!key ? <p className="done">{x ? `${XVIEW[x]} 에 판정 없는 카드가 없다. 끝.` : "판정 없는 카드가 없다. 끝."}</p> : <>
        {cur ? <QuizCard c={cur} /> : <div className="quiz"><p className="dim">불러오는 중…</p></div>}

        {/* 버튼과 진행은 카드 바로 밑 — 상세를 펼쳐도 움직이지 않는다 */}
        <div className={"actions" + (fast ? " fast" : "")}>
          <button tabIndex={-1} className={"ok" + big} onClick={() => decide({ status: "확인" })} disabled={!key || busy}>확인 <kbd>Enter</kbd></button>
          <button tabIndex={-1} className={"rc" + big} onClick={() => recheck("질문")} disabled={!key || busy} title="질문을 다시 본다 — 메모 없이 점검으로 쓰고 다음 카드 (이미 재검토가 있으면 더한다)">질문 재검토 <kbd>Q</kbd></button>
          <button tabIndex={-1} className={"rc" + big} onClick={() => recheck("오답")} disabled={!key || busy} title="오답을 다시 본다 — 메모 없이 점검으로 쓰고 다음 카드 (이미 재검토가 있으면 더한다)">오답 재검토 <kbd>W</kbd></button>
          <button tabIndex={-1} className={"chk" + small} onClick={openNote} disabled={!key || busy}>점검 메모 <kbd>Space</kbd></button>
          <button tabIndex={-1} className={small.trim()} onClick={() => go(at - 1)} disabled={at <= 0}>← 이전</button>
          <button tabIndex={-1} className={small.trim()} onClick={() => go(at + 1)} disabled={at < 0 || at >= view.length - 1}>다음 →</button>
          {row?.changed && <span className="now"><span className="tag stale">판정 뒤 바뀜</span><button tabIndex={-1} className="small" onClick={() => decide(null)} title="전 판정을 지운다">전 판정 지우기</button></span>}
          {row && status !== "대기" && <span className="now">판정 <StatusTag s={status} /><RecheckTags r={row.recheck} />{row.note && <span className="small"> {row.note}</span>}
            <button tabIndex={-1} className="small" onClick={() => decide(null)}>대기로</button></span>}
          <span className="prog">
            {x ? <>
              {(["1", "2", "3"] as const).map((v, i) => <span key={v}>{i > 0 && " · "}<span className="pp" title={CROSS_TITLE[Number(v) as 1 | 2 | 3]}>교차 {v} <b>{xp[v].done} / {xp[v].total.toLocaleString()}</b></span></span>)}
            </> : <>
              <span className="pp" title={PRIO_TITLE[1]}>우선 1 <b>{prog.p1.done} / {prog.p1.total}</b></span> · <span className="pp" title={PRIO_TITLE[2]}>우선 2 <b>{prog.p2.done} / {prog.p2.total.toLocaleString()}</b></span>
              {prog.none.total > 0 && <> · <span className="pp" title={BAND[3] + " — 확인·수정한 정답은 다시 만든 DB 에서 우선순위가 지워진다"}>우선순위 없음 {prog.none.done} / {prog.none.total}</span></>}
            </>}
            {" "}· 점검 {prog.chk}
          </span>
        </div>
        {note !== null && (
          <form className="note" onSubmit={(e) => { e.preventDefault(); decide({ status: "점검", note }); }}>
            <input ref={noteRef} value={note} onChange={(e) => setNote(e.target.value)} placeholder="점검 메모 — Enter 로 저장하고 다음 카드, Esc 로 닫기"
              onKeyDown={(e) => { if (e.key === "Escape") setNote(null); }} />
            <button type="submit" disabled={busy}>점검 저장</button>
          </form>
        )}

        {/* 같은 제시의 다른 카드가 거르개 밖이면 기본 순서로 돌아가 연다 */}
        {cur && <Details c={cur} onGo={(k) => { setNote(null); if (x && !view.some((r) => r.key === k)) { stick.current.clear(); setX(""); } show(k); }} />}
      </>}
    </main>
  );
}
