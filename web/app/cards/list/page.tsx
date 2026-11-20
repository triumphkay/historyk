"use client";
// G-2 카드 목록 (걸러 보기). 검토 한 장이 한 줄이다 — 정답마다 한 줄, 복수 정답 카드는 한 줄 (H-4).
// 줄을 누르면 한 장씩 검토 화면으로 간다 (판정 키 review_key, H-6). 교차 검증 순위로 거르고 있으면 그 거르개로 연다 (H-8)
import { useEffect, useMemo, useState } from "react";
import type { CardList, CardRow } from "@/lib/cards";
import { BAND, CROSS_TITLE, PRIO_TITLE, band } from "@/lib/review";
import { CrossTag, RecheckTags } from "../CardView";

// 기본은 검토할 것 = 한 장씩 화면이 도는 차례와 같다: 검토 사유 있음 · 대기 · 학습 대상과 제외 모두, 우선순위 1 → 2 순 (H-5)
// x: 교차 검증 순위 1·2·3 · 없음 (H-8) · rc: 재검토 있음 · 질문 · 오답 (H-8)
type F = { p: string; x: string; form: string; cond: string; reason: string; status: string; rc: string; ex: string; q: string; r: string };
const DEF: F = { p: "", x: "", form: "", cond: "", reason: "있음", status: "대기", rc: "", ex: "", q: "", r: "" };

function readUrl(): F {
  if (typeof window === "undefined") return DEF;
  const p = new URLSearchParams(window.location.search);
  return Object.fromEntries(Object.entries(DEF).map(([k, v]) => [k, p.get(k) ?? v])) as F;
}

function match(r: CardRow, f: F, kinds: Set<string>) {
  if (f.p && String(r.priority ?? "") !== f.p) return false;
  if (f.x === "없음" && r.cross) return false;
  if (f.x && f.x !== "없음" && String(r.cross?.rank ?? "") !== f.x) return false;
  if (f.form && r.form !== f.form) return false;
  if (f.cond && r.cond !== f.cond) return false;
  if (f.ex === "대상" && r.excluded) return false;
  if (f.ex === "제외" && !r.excluded) return false;
  if (f.status && r.status !== f.status) return false;
  // r: 회차 — 그 회차 문항에서 나온 정답이 있는 장 (80회 초안 확인용, K 11-20)
  if (f.r && !r.answerSources.some((s) => s.startsWith(f.r + "-"))) return false;
  if (f.rc === "있음" && !r.recheck?.length) return false;
  if ((f.rc === "질문" || f.rc === "오답") && !r.recheck?.includes(f.rc)) return false;
  // 확인·수정한 정답은 다시 만든 DB 에서 검토 사유가 지워진다 — 판정이 있으면 검토 대상으로 친다 (lib/cards.ts group)
  const has = r.group < 3;
  if (f.reason === "있음" && !has) return false;
  if (f.reason === "없음" && has) return false;
  if (kinds.has(f.reason) && !r.reasonKinds.includes(f.reason)) return false;
  if (f.q) {
    const hay = [r.frontA, r.keyword, r.frontB, r.answer, r.display].join("\n");
    if (!hay.includes(f.q)) return false;
  }
  return true;
}

export default function Cards() {
  const [d, setD] = useState<CardList | null>(null);
  const [f, setF] = useState<F>(DEF);
  const [fresh, setFresh] = useState(false);
  const set = (k: keyof F) => (e: { target: { value: string } }) => setF((o) => {
    const v = e.target.value, n = { ...o, [k]: v };
    // 교차 검증 순위로 거를 때는 검토 사유와 상관없이 (교차 3 의 반은 검토 사유가 없다). 재검토는 판정(점검)이라 판정 `대기` 를 풀어 준다
    if (k === "x" && v && o.reason === DEF.reason) n.reason = "";
    if (k === "rc" && v && o.status === DEF.status) n.status = "";
    return n;
  });

  async function load() { const r = await fetch("/api/cards"); setD(await r.json()); setFresh(true); setTimeout(() => setFresh(false), 1500); }
  useEffect(() => { setF(readUrl()); load(); }, []);
  useEffect(() => {
    const t = setInterval(async () => {
      const { version } = await (await fetch("/api/cards?v")).json();
      if (d && version !== d.version) load();
    }, 3000);
    return () => clearInterval(t);
  }, [d]);
  // 걸러 보기를 주소에 남긴다 — 카드 화면에서 돌아와도 그대로다
  useEffect(() => {
    const p = new URLSearchParams();
    for (const [k, v] of Object.entries(f)) if (v !== DEF[k as keyof F]) p.set(k, v);
    const s = p.toString();
    window.history.replaceState(null, "", s ? `?${s}` : window.location.pathname);
  }, [f]);

  const conds = useMemo(() => [...new Set((d?.rows ?? []).filter((r) => !f.form || r.form === f.form).map((r) => r.cond))].sort(), [d, f.form]);
  // 검토 사유 묶음은 DB 에 있는 것으로 — 우선순위(그 사유가 든 장의 가장 낮은 우선순위)별로, 많은 것부터
  const kinds = useMemo(() => {
    const m = new Map<string, { n: number; p: number }>();
    for (const r of d?.rows ?? []) for (const k of r.reasonKinds) {
      const x = m.get(k) ?? { n: 0, p: 0 }; x.n++; x.p = Math.max(x.p, r.priority ?? 3); m.set(k, x);
    }
    return [...m].sort((a, b) => a[1].p - b[1].p || b[1].n - a[1].n).map(([k, x]) => ({ k, ...x }));
  }, [d]);
  const kindSet = useMemo(() => new Set(kinds.map((x) => x.k)), [kinds]);
  // 교차 검증 표가 없는 옛 DB 에서는 주소에 남은 교차 거르개를 쓰지 않는다
  const rows = useMemo(() => (d?.rows ?? []).filter((r) => match(r, d?.hasCross ? f : { ...f, x: "" }, kindSet)), [d, f, kindSet]);
  const n = useMemo(() => {
    const rs = d?.rows ?? [];
    const of = (g: (r: CardRow) => boolean) => { const x = rs.filter(g); return { total: x.length, done: x.filter((r) => r.status !== "대기").length }; };
    const cnt = (g: (r: CardRow) => boolean) => rs.filter(g).length;
    return { p1: of((r) => band(r) === 1), p2: of((r) => band(r) === 2), none: of((r) => band(r) === 3), x1: of((r) => r.cross?.rank === 1), x2: of((r) => r.cross?.rank === 2), x3: of((r) => r.cross?.rank === 3),
      chk: cnt((r) => r.status === "점검"), fix: cnt((r) => r.status === "수정"), rcq: cnt((r) => !!r.recheck?.includes("질문")), rco: cnt((r) => !!r.recheck?.includes("오답")), rc: cnt((r) => !!r.recheck?.length) };
  }, [d]);
  // 줄을 누르면 한 장씩 화면 — 교차 검증 순위로 거르고 있으면 그 거르개로 (교차 3 은 후순위)
  const open = (r: CardRow) => {
    const xv = ["1", "2", "3"].includes(f.x) ? `&x=${f.x}` : "";
    window.location.href = `/cards?k=${encodeURIComponent(r.key)}${xv}`;
  };

  if (!d) return <main className="wrap">불러오는 중…</main>;
  return (
    <main className="wrap">
      <header>
        <h1>카드 목록</h1>
        <nav><a href="/cards">한 장씩 검토</a> · <a href="/cards/check">점검 모음</a> · <a href="/">키워드 목록</a></nav>
        <span className={"stamp" + (fresh ? " fresh" : "")}>
          판정 <span title={PRIO_TITLE[1]}>우선 1 {n.p1.done} / {n.p1.total}</span> · <span title={PRIO_TITLE[2]}>우선 2 {n.p2.done} / {n.p2.total.toLocaleString()}</span>
          {n.none.total > 0 && <> · <span title={BAND[3]}>우선순위 없음 {n.none.done} / {n.none.total}</span></>}
          {d.hasCross && <> · <span title={CROSS_TITLE[1]}>교차 1 {n.x1.done} / {n.x1.total}</span> · <span title={CROSS_TITLE[2]}>교차 2 {n.x2.done} / {n.x2.total}</span> · <span title={CROSS_TITLE[3]}>교차 3 {n.x3.done} / {n.x3.total.toLocaleString()}</span></>}
          {" "}· 점검 {n.chk} (재검토 {n.rc}) · 수정 {n.fix} · 갱신 {new Date(d.builtAt).toLocaleTimeString("ko-KR")}
        </span>
      </header>
      {d.error && <pre className="err">읽기 오류{"\n"}{d.error}</pre>}
      <div className="bar">
        <input placeholder="제시·정답 검색" value={f.q} onChange={set("q")} autoFocus />
        <select value={f.p} onChange={set("p")} title="검토 우선순위 (DB review.priority)">
          <option value="">우선순위 전체</option><option value="1">우선순위 1 — K 가 직접 확인</option><option value="2">우선순위 2 — AI 가 채운 오답·모호한 기출</option>
        </select>
        {d.hasCross && <select value={f.x} onChange={set("x")} title="교차 검증 순위 (DB crosscheck.rank, HANDOFF H-8)">
          <option value="">교차 검증 전체</option>
          <option value="1">교차 1 — 큰 문제 ({n.x1.total})</option><option value="2">교차 2 — 한쪽이라도 문제 ({n.x2.total})</option>
          <option value="3">교차 3 — 둘 다 문제 없음 ({n.x3.total.toLocaleString()})</option><option value="없음">교차 검증 안 함</option>
        </select>}
        <select value={f.form} onChange={set("form")}>
          <option value="">형 전체</option><option value="1형">1형 대상 추론</option><option value="2형">2형 시기</option><option value="3형">3형 이미지</option>
        </select>
        <select value={f.cond} onChange={set("cond")}>
          <option value="">조건 전체</option>{conds.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={f.reason} onChange={set("reason")}>
          <option value="">검토 사유 전체</option><option value="있음">검토 사유 있음</option>
          {[1, 2, 3].map((p) => kinds.some((x) => x.p === p) && (
            <optgroup key={p} label={p < 3 ? `우선순위 ${p}` : "우선순위 없음"}>
              {kinds.filter((x) => x.p === p).map((x) => <option key={x.k} value={x.k}>{x.k} ({x.n})</option>)}
            </optgroup>))}
          <option value="없음">검토 사유 없음</option>
        </select>
        <select value={f.status} onChange={set("status")}>
          <option value="">판정 전체</option><option value="대기">대기</option><option value="확인">확인</option><option value="점검">점검</option><option value="수정">수정</option>
        </select>
        <select value={f.rc} onChange={set("rc")} title="재검토 (판정 값 recheck, HANDOFF H-8)">
          <option value="">재검토 전체</option><option value="있음">재검토 있음 ({n.rc})</option><option value="질문">질문 재검토 ({n.rcq})</option><option value="오답">오답 재검토 ({n.rco})</option>
        </select>
        <select value={f.ex} onChange={set("ex")}>
          <option value="대상">학습 대상</option><option value="제외">학습 제외</option><option value="">학습 대상·제외</option>
        </select>
        <select value={f.r} onChange={set("r")} title="회차 — 그 회차 문항에서 나온 정답이 있는 장">
          <option value="">회차 전체</option>
          {Array.from({ length: 24 }, (_, i) => String(80 - i)).map((x) => <option key={x} value={x}>{x}회</option>)}
        </select>
        <button onClick={() => setF(DEF)}>기본</button>
        <b>{rows.length.toLocaleString()}장</b>
      </div>
      <div className="body single">
        <table>
          <thead><tr>
            <th className="num">#</th><th title="검토 우선순위">우선</th>{d.hasCross && <th title="교차 검증 순위 · 누가 문제를 봤는지 (마우스를 올리면 메모)">교차</th>}<th>형</th><th>조건</th><th>제시 키워드</th><th>정답</th><th>질문</th><th>검토 사유</th><th>판정</th><th className="num">회차</th>
          </tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.key} onClick={() => open(r)}>
                <td className="num dim">{i + 1}</td>
                <td>{r.priority && <span className={"tag prio p" + r.priority} title={PRIO_TITLE[r.priority]}>{r.priority}</span>}</td>
                {d.hasCross && <td title={r.cross ? [r.cross.astra && "astra: " + r.cross.astra, r.cross.claude && "Claude: " + r.cross.claude].filter(Boolean).join("\n") : ""}><CrossTag x={r.cross} /></td>}
                <td className="dim">{r.form}</td>
                <td>{r.cond}</td>
                <td>{r.kind === "이미지" ? <><span className="tag">그림</span>{r.keyword}</> : r.frontA}
                  {r.frontB && r.frontB !== r.frontA && <div className="dim small">{r.frontB}</div>}</td>
                <td>{r.display}{r.multi && <span className="tag multi" title="복수 정답 — 모두 골라야 맞다 (5.1)">복수</span>}{!r.asked && <span className="tag" title="문제로 내지 않는다 (D-11)">안 냄</span>}
                  {r.excluded && <div className="dim small">제외: {r.excluded}</div>}</td>
                <td className="small">{r.question}{r.questionSource && <span className="dim"> · {r.questionSource}</span>}</td>
                <td>{r.reasons.map((w, j) => <div key={j} className="tag reason" title={w}>{w.length > 24 ? w.slice(0, 24) + "…" : w}</div>)}</td>
                <td><span className={"tag st-" + r.status}>{r.status}</span><RecheckTags r={r.recheck} />{r.changed && <span className="tag stale" title={r.changed.map((x) => `${x.what}: ${x.before} → ${x.now}`).join("\n")}>판정 뒤 바뀜</span>}{r.note && <div className="dim small" title={r.note}>{r.note.slice(0, 20)}</div>}</td>
                <td className="num dim">{r.examCount}</td>
              </tr>))}
          </tbody>
        </table>
      </div>
    </main>);
}
