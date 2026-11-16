"use client";
import { useEffect, useMemo, useState } from "react";

type Seen = { q: string; side: string; line: string };
type Kw = { k: string; cat: string; src: string; ans: boolean; role: string; acts: string[]; inner: string[]; seen: Seen[] };
type Data = { version: number; builtAt: string; tree: any; rows: Kw[]; error?: string };

function flat(node: any, pre: string[], out: string[]) {
  if (Array.isArray(node)) node.forEach((n) => typeof n === "string" ? out.push([...pre, n].join(" > ")) : flat(n, pre, out));
  else if (node && typeof node === "object")
    for (const [k, v] of Object.entries(node)) { out.push([...pre, k].join(" > ")); flat(v, [...pre, k], out); }
}

export default function Page() {
  const [d, setD] = useState<Data | null>(null);
  const [q, setQ] = useState("");
  const [cat, setCat] = useState("");
  const [side, setSide] = useState("");
  const [inc, setInc] = useState(false);
  const [sel, setSel] = useState<Kw | null>(null);
  const [fresh, setFresh] = useState(false);

  async function load() { const r = await fetch("/api/keywords"); setD(await r.json()); setFresh(true); setTimeout(() => setFresh(false), 1500); }
  useEffect(() => { load(); }, []);
  useEffect(() => {
    const t = setInterval(async () => {
      const r = await fetch("/api/keywords?v"); const { version } = await r.json();
      if (d && version !== d.version) load();
    }, 3000);
    return () => clearInterval(t);
  }, [d]);

  const cats = useMemo(() => {
    const o: string[] = []; if (d) flat(d.tree["고유키워드"], [], o); return ["고유키워드", ...o];
  }, [d]);
  const rows = useMemo(() => (d?.rows ?? []).filter((r) =>
    (!q || r.k.includes(q) || r.cat.includes(q)) &&
    (!inc || r.inner.length > 0) &&
    (side === "" || r.role === side) &&
    (!cat || (cat === "(빈칸)" ? !r.cat : cat === "고유키워드" ? r.cat === "고유키워드" : r.cat === cat || r.cat.startsWith(cat + " > ")))), [d, q, side, cat, inc]);

  useEffect(() => { if (sel && d) setSel(d.rows.find((r) => r.k === sel.k) ?? null); }, [d]);

  if (!d) return <main className="wrap">불러오는 중…</main>;
  const nAns = d.rows.filter((r) => r.role === "정답").length;
  const nWr = d.rows.filter((r) => r.role === "오답풀").length;
  return (
    <main className="wrap">
      <header>
        <h1>키워드 목록</h1>
        <nav><a href="/cards">카드 검토</a></nav>
        <span className={"stamp" + (fresh ? " fresh" : "")}>
          전체 {d.rows.length.toLocaleString()} · 정답 {nAns.toLocaleString()} · 오답풀 {nWr.toLocaleString()} · 제시만 {(d.rows.length - nAns - nWr).toLocaleString()} · 갱신 {new Date(d.builtAt).toLocaleTimeString("ko-KR")}
        </span>
      </header>
      {d.error && <pre className="err">목록 생성 오류{"\n"}{d.error}</pre>}
      <div className="bar">
        <input placeholder="키워드·분류 검색" value={q} onChange={(e) => setQ(e.target.value)} autoFocus />
        <select value={side} onChange={(e) => setSide(e.target.value)}>
          <option value="">정답·제시 전체</option><option value="정답">정답 키워드</option><option value="오답풀">오답풀 전용</option><option value="제시">제시 키워드만</option>
        </select>
        <select value={cat} onChange={(e) => setCat(e.target.value)}>
          <option value="">분류 전체</option><option value="(빈칸)">(빈칸)</option>
          {cats.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <label><input type="checkbox" checked={inc} onChange={(e) => setInc(e.target.checked)} style={{minWidth:0,flex:"none"}} /> 다른 키워드 포함</label>
        <b>{rows.length.toLocaleString()}개</b>
      </div>
      <div className="body">
        <table>
          <thead><tr><th className="num">#</th><th>키워드</th><th>구분</th><th>분류</th><th>행위</th>{inc && <th>포함된 키워드</th>}<th className="num">정답</th><th className="num">제시</th><th className="num">오답</th></tr></thead>
          <tbody>
            {rows.map((r, i) => {
              const n = (s: string) => r.seen.filter((x) => x.side === s).length || "";
              return (
              <tr key={r.k} onClick={() => setSel(r)} className={sel?.k === r.k ? "on" : ""}>
                <td className="num dim">{i + 1}</td><td>{r.k}</td>
                <td><span className={"tag " + r.role}>{r.role}</span></td>
                <td>{r.cat}</td><td className="dim">{r.acts.join(", ")}</td>{inc && <td>{r.inner.join(", ")}</td>}
                <td className="num">{n("정답")}</td><td className="num">{n("제시")}</td><td className="num">{n("오답")}</td>
              </tr>);})}
          </tbody>
        </table>
        <aside>
          {sel ? <>
            <h2>{sel.k}</h2>
            <p className="dim">{sel.role === "정답" ? "정답 키워드" : sel.role === "오답풀" ? "오답풀 전용 (학습 제외)" : "제시 키워드"} · {sel.cat || "분류 없음"}{sel.acts.length ? " · 행위: " + sel.acts.join(", ") : ""}</p>
            <ul>{sel.seen.map((s, i) => (
              <li key={i}><span className={"tag " + s.side}>{s.side}</span><code>{s.q}</code> {s.line}</li>))}</ul>
          </> : <p className="dim">키워드를 누르면 등장한 문항과 분석 줄이 나온다.</p>}
        </aside>
      </div>
    </main>);
}
