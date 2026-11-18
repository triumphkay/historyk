"use client";
// G-2 카드 검토 — 한 장씩 (HANDOFF H-1). 확인(Enter) · 점검(Space → 메모 → Enter) · ← 이전 · → 다음.
// 판정은 누를 때마다 hardcodes/review-decisions.json 에 바로 쓴다(키 review_key, H-6). 확인·점검은 카드 내용을 바꾸지 않으므로 다시 만들지 않는다.
// 한 장 = 정답 하나. 복수 정답 카드는 카드 한 장이고 진행도 한 장으로 센다 (H-4).
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { CardDetail, CardList, CardRow, Decision } from "@/lib/cards";
import { BAND, PRIO_TITLE, band } from "@/lib/review";
import { QuizCard, Details, StatusTag } from "./CardView";

export default function Review() {
  const [list, setList] = useState<CardList | null>(null);
  const [key, setKey] = useState<string | null>(null);
  const [card, setCard] = useState<CardDetail | null>(null);
  const [note, setNote] = useState<string | null>(null);   // null 이면 메모 칸이 닫혀 있다
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const pre = useRef(new Map<string, Promise<CardDetail>>());
  const noteRef = useRef<HTMLInputElement>(null);

  const rows = list?.rows ?? [];
  const at = useMemo(() => rows.findIndex((r) => r.key === key), [rows, key]);

  const loadList = useCallback(async () => { const l: CardList = await (await fetch("/api/cards")).json(); setList(l); pre.current.clear(); return l; }, []);
  const fetchCard = (k: string) => {
    let p = pre.current.get(k);
    if (!p) { p = fetch("/api/cards/one?k=" + encodeURIComponent(k)).then((r) => r.json()); pre.current.set(k, p); }
    return p;
  };
  // 다음 카드: 판정 없는 카드가 남은 가장 높은 우선순위 띠에서 — 지금 자리 뒤 → 그 띠의 처음(→ 로 건너뛴 것)부터.
  // 지금 카드가 더 낮은 띠에 있으면 높은 띠로 돌아간다 (K 11-17: 우선 봐야 할 것이 먼저 — 데이터 세션이 다시 만들어
  // 보던 카드가 우선 1 → 2 로 바뀌자 우선 2 안에서 이어 가 우선 1 80장을 건너뛰었다)
  const nextOpen = (rs: CardRow[], from: number) => {
    let top = 5;
    for (const r of rs) if (r.status === "대기") top = Math.min(top, band(r));
    const ok = (r: CardRow) => r.status === "대기" && band(r) === top;
    for (let i = from + 1; i < rs.length; i++) if (ok(rs[i])) return rs[i].key;
    for (let i = 0; i <= from && i < rs.length; i++) if (ok(rs[i])) return rs[i].key;
    return null;
  };

  // 처음: 주소의 ?k= (판정 키 review_key. 옛 키 card_id|정답 도 그 장으로) 또는 판정 없는 첫 카드
  useEffect(() => {
    loadList().then((l) => {
      const k = new URLSearchParams(window.location.search).get("k");
      setKey((k && l.rows.find((r) => r.key === k || r.keys.includes(k))?.key) || nextOpen(l.rows, -1));
    });
  }, [loadList]);
  // 판정 파일·DB 가 바뀌면 다시 읽는다
  useEffect(() => {
    const t = setInterval(async () => {
      const { version } = await (await fetch("/api/cards?v")).json();
      if (list && version !== list.version) loadList();
    }, 3000);
    return () => clearInterval(t);
  }, [list, loadList]);

  useEffect(() => {
    if (!key) { setCard(null); return; }
    window.history.replaceState(null, "", "?k=" + encodeURIComponent(key));
    let live = true;
    fetchCard(key).then((c) => { if (live) { setCard(c); window.scrollTo(0, 0); } });
    const n = nextOpen(rows, at); if (n) fetchCard(n);   // 다음 카드를 미리 읽는다
    return () => { live = false; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  async function decide(d: Decision | null) {
    if (!key || busy) return;
    // 수정한 카드를 확인하면 K 가 고친 값(K 지정)이 사라진다 — 수정으로 그대로 다시 쓴다 (판정 뒤 바뀐 수정 카드를 다시 확인할 때, H-7)
    const prev = card?.row.key === key ? card.decision : undefined;
    if (d?.status === "확인" && prev?.status === "수정") d = { ...prev, seen: undefined };
    setBusy(true); setErr("");
    try {
      const r = await fetch("/api/decide", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ key, decision: d }) });
      if (!r.ok) throw new Error((await r.json()).error ?? r.statusText);
      const rs = rows.map((x) => x.key === key ? { ...x, status: d?.status ?? "대기", note: d?.note, was: undefined, changed: undefined } as CardRow : x);
      setList((l) => l && { ...l, rows: rs });
      pre.current.delete(key);
      setNote(null);
      if (d) setKey(nextOpen(rs, at)); else setCard((c) => c && { ...c, row: { ...c.row, status: "대기", note: undefined, was: undefined, changed: undefined }, decision: undefined });
    } catch (e: any) { setErr("저장 실패: " + e.message); }
    setBusy(false);
  }
  const go = (i: number) => { if (i >= 0 && i < rows.length) { setNote(null); setKey(rows[i].key); } };
  const openNote = () => { setNote(card?.decision?.note ?? ""); setTimeout(() => noteRef.current?.focus(), 0); };

  useEffect(() => {
    const h = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (note !== null || e.metaKey || e.ctrlKey || e.altKey || /INPUT|TEXTAREA|SELECT/.test(t.tagName)) return;
      if (e.key === "Enter") { e.preventDefault(); decide({ status: "확인" }); }
      else if (e.key === " ") { e.preventDefault(); openNote(); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); go(at - 1); }
      else if (e.key === "ArrowRight") { e.preventDefault(); go(at + 1); }
    };
    window.addEventListener("keydown", h);
    return () => window.removeEventListener("keydown", h);
  });

  // 진행은 우선순위별 (H-5) — 판정(확인·점검·수정)이 있는 장 / 그 우선순위의 장 전체 (학습 대상·제외 모두, 복수 정답 카드는 한 장)
  const prog = useMemo(() => {
    const of = (b: number) => { const rs = rows.filter((r) => band(r) === b); return { done: rs.filter((r) => r.status !== "대기").length, total: rs.length }; };
    return { p1: of(1), p2: of(2), none: of(3), chk: rows.filter((r) => r.status === "점검").length, left: rows.filter((r) => r.status === "대기").length };
  }, [rows]);

  if (!list) return <main className="wrap">불러오는 중…</main>;
  const row = at >= 0 ? rows[at] : null;
  const cur = card && card.row.key === key ? card : null;
  const status = row?.status ?? "대기";
  return (
    <main className="wrap review">
      <header>
        <h1>카드 검토</h1>
        {row && <span className="dim small">{BAND[band(row)]}{row.group < 3 && (row.excluded ? " · 학습 제외" : " · 학습 대상")} · 전체 {at + 1} / {rows.length.toLocaleString()} · 판정 없는 카드 {prog.left.toLocaleString()}</span>}
        <nav><a href="/cards/check">점검 모음 ({prog.chk})</a> · <a href="/cards/list">목록</a> · <a href="/">키워드</a></nav>
      </header>
      {list.error && <pre className="err">읽기 오류{"\n"}{list.error}</pre>}
      {err && <pre className="err">{err}</pre>}

      {!key ? <p className="done">판정 없는 카드가 없다. 끝.</p> : <>
        {cur ? <QuizCard c={cur} /> : <div className="quiz"><p className="dim">불러오는 중…</p></div>}

        {/* 버튼과 진행은 카드 바로 밑 — 상세를 펼쳐도 움직이지 않는다 */}
        <div className="actions">
          <button tabIndex={-1} className="ok" onClick={() => decide({ status: "확인" })} disabled={!key || busy}>확인 <kbd>Enter</kbd></button>
          <button tabIndex={-1} className="chk" onClick={openNote} disabled={!key || busy}>점검 <kbd>Space</kbd></button>
          <button tabIndex={-1} onClick={() => go(at - 1)} disabled={at <= 0}>← 이전</button>
          <button tabIndex={-1} onClick={() => go(at + 1)} disabled={at < 0 || at >= rows.length - 1}>다음 →</button>
          {row?.changed && <span className="now"><span className="tag stale">판정 뒤 바뀜</span><button tabIndex={-1} className="small" onClick={() => decide(null)} title="전 판정을 지운다">전 판정 지우기</button></span>}
          {row && status !== "대기" && <span className="now">판정 <StatusTag s={status} />{row.note && <span className="small"> {row.note}</span>}
            <button tabIndex={-1} className="small" onClick={() => decide(null)}>대기로</button></span>}
          <span className="prog">
            <span className="pp" title={PRIO_TITLE[1]}>우선 1 <b>{prog.p1.done} / {prog.p1.total}</b></span> · <span className="pp" title={PRIO_TITLE[2]}>우선 2 <b>{prog.p2.done} / {prog.p2.total.toLocaleString()}</b></span>
            {prog.none.total > 0 && <> · <span className="pp" title={BAND[3] + " — 확인·수정한 정답은 다시 만든 DB 에서 우선순위가 지워진다"}>우선순위 없음 {prog.none.done} / {prog.none.total}</span></>}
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

        {cur && <Details c={cur} onGo={(k) => { setNote(null); setKey(k); }} />}
      </>}
    </main>
  );
}
