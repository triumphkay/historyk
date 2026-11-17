"use client";
// G-2 카드 목록 (걸러 보기). 검토 한 장이 한 줄이다 — 정답마다 한 줄, 복수 정답 카드는 한 줄 (H-4).
// 줄을 누르면 한 장씩 검토 화면으로 간다 (판정 키 review_key, H-6).
import { useEffect, useMemo, useState } from "react";
import type { CardList, CardRow } from "@/lib/cards";

const KINDS = ["기출 밖 오답", "연도 자동", "연도 보충 필요", "손 지정 — 정답 바뀜", "K 점검"];
type F = { form: string; cond: string; reason: string; status: string; ex: string; q: string };
const DEF: F = { form: "", cond: "", reason: "있음", status: "대기", ex: "대상", q: "" };

function readUrl(): F {
  if (typeof window === "undefined") return DEF;
  const p = new URLSearchParams(window.location.search);
  return Object.fromEntries(Object.entries(DEF).map(([k, v]) => [k, p.get(k) ?? v])) as F;
}

function match(r: CardRow, f: F) {
  if (f.form && r.form !== f.form) return false;
  if (f.cond && r.cond !== f.cond) return false;
  if (f.ex === "대상" && r.excluded) return false;
  if (f.ex === "제외" && !r.excluded) return false;
  if (f.status && r.status !== f.status) return false;
  // 확인·수정한 정답은 다시 만든 DB 에서 검토 사유가 지워진다 — 판정이 있으면 검토 대상으로 친다 (lib/cards.ts group)
  const has = r.group < 3;
  if (f.reason === "있음" && !has) return false;
  if (f.reason === "없음" && has) return false;
  if (KINDS.includes(f.reason) && !r.reasonKinds.includes(f.reason)) return false;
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
  const set = (k: keyof F) => (e: { target: { value: string } }) => setF((o) => ({ ...o, [k]: e.target.value }));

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
  const rows = useMemo(() => (d?.rows ?? []).filter((r) => match(r, f)), [d, f]);
  const n = useMemo(() => {
    const all = (d?.rows ?? []).filter((r) => r.group === 1);
    const c = (s: string) => all.filter((r) => r.status === s).length;
    return { all: all.length, wait: c("대기"), ok: c("확인"), chk: c("점검"), fix: c("수정") };
  }, [d]);

  if (!d) return <main className="wrap">불러오는 중…</main>;
  return (
    <main className="wrap">
      <header>
        <h1>카드 목록</h1>
        <nav><a href="/cards">한 장씩 검토</a> · <a href="/cards/check">점검 모음</a> · <a href="/">키워드 목록</a></nav>
        <span className={"stamp" + (fresh ? " fresh" : "")}>
          학습 대상 검토 {n.all.toLocaleString()} · 대기 {n.wait} · 확인 {n.ok} · 점검 {n.chk} · 수정 {n.fix} · 갱신 {new Date(d.builtAt).toLocaleTimeString("ko-KR")}
        </span>
      </header>
      {d.error && <pre className="err">읽기 오류{"\n"}{d.error}</pre>}
      <div className="bar">
        <input placeholder="제시·정답 검색" value={f.q} onChange={set("q")} autoFocus />
        <select value={f.form} onChange={set("form")}>
          <option value="">형 전체</option><option value="1형">1형 대상 추론</option><option value="2형">2형 시기</option><option value="3형">3형 이미지</option>
        </select>
        <select value={f.cond} onChange={set("cond")}>
          <option value="">조건 전체</option>{conds.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={f.reason} onChange={set("reason")}>
          <option value="">검토 사유 전체</option><option value="있음">검토 사유 있음</option>
          {KINDS.map((k) => <option key={k} value={k}>{k}</option>)}<option value="없음">검토 사유 없음</option>
        </select>
        <select value={f.status} onChange={set("status")}>
          <option value="">판정 전체</option><option value="대기">대기</option><option value="확인">확인</option><option value="점검">점검</option><option value="수정">수정</option>
        </select>
        <select value={f.ex} onChange={set("ex")}>
          <option value="대상">학습 대상</option><option value="제외">학습 제외</option><option value="">학습 대상·제외</option>
        </select>
        <button onClick={() => setF(DEF)}>기본</button>
        <b>{rows.length.toLocaleString()}정답</b>
      </div>
      <div className="body single">
        <table>
          <thead><tr>
            <th className="num">#</th><th>형</th><th>조건</th><th>제시 키워드</th><th>정답</th><th>질문</th><th>검토 사유</th><th>판정</th><th className="num">회차</th>
          </tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.key} onClick={() => { window.location.href = `/cards?k=${encodeURIComponent(r.key)}`; }}>
                <td className="num dim">{i + 1}</td>
                <td className="dim">{r.form}</td>
                <td>{r.cond}</td>
                <td>{r.kind === "이미지" ? <><span className="tag">그림</span>{r.keyword}</> : r.frontA}
                  {r.frontB && r.frontB !== r.frontA && <div className="dim small">{r.frontB}</div>}</td>
                <td>{r.display}{r.multi && <span className="tag multi" title="복수 정답 — 모두 골라야 맞다 (5.1)">복수</span>}{!r.asked && <span className="tag" title="문제로 내지 않는다 (D-11)">안 냄</span>}
                  {r.excluded && <div className="dim small">제외: {r.excluded}</div>}</td>
                <td className="small">{r.question}{r.questionSource && <span className="dim"> · {r.questionSource}</span>}</td>
                <td>{r.reasons.map((w, j) => <div key={j} className="tag reason" title={w}>{w.length > 24 ? w.slice(0, 24) + "…" : w}</div>)}</td>
                <td><span className={"tag st-" + r.status}>{r.status}</span>{r.note && <div className="dim small" title={r.note}>{r.note.slice(0, 20)}</div>}</td>
                <td className="num dim">{r.examCount}</td>
              </tr>))}
          </tbody>
        </table>
      </div>
    </main>);
}
