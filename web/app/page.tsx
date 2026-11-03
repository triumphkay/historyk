"use client";
import { useEffect, useMemo, useState } from "react";

type Seen = { q: string; side: string; line: string };
type Kw = { k: string; cat: string; src: string; ans: boolean; seen: Seen[] };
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
  const [side, setSide] = useState("정답");
  const [src, setSrc] = useState("");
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
  const srcs = useMemo(() => [...new Set(d?.rows.map((r) => r.src) ?? [])].sort(), [d]);
  const rows = useMemo(() => (d?.rows ?? []).filter((r) =>
    (!q || r.k.includes(q) || r.cat.includes(q)) &&
    (side === "" || (side === "정답" ? r.ans : !r.ans)) &&
    (!cat || (cat === "(빈칸)" ? !r.cat : cat === "고유키워드" ? r.cat === "고유키워드" : r.cat === cat || r.cat.startsWith(cat + " > "))) &&
    (!src || r.src === src)), [d, q, side, cat, src]);

  useEffect(() => { if (sel && d) setSel(d.rows.find((r) => r.k === sel.k) ?? null); }, [d]);

  if (!d) return <main className="wrap">불러오는 중…</main>;
  const nAns = d.rows.filter((r) => r.ans).length;
  return (
    <main className="wrap">
      <header>
        <h1>키워드 목록</h1>
        <span className={"stamp" + (fresh ? " fresh" : "")}>
          전체 {d.rows.length.toLocaleString()} · 정답 {nAns.toLocaleString()} · 제시만 {(d.rows.length - nAns).toLocaleString()} · 갱신 {new Date(d.builtAt).toLocaleTimeString("ko-KR")}
        </span>
      </header>
      {d.error && <pre className="err">목록 생성 오류{"\n"}{d.error}</pre>}
      <div className="bar">
        <input placeholder="키워드·분류 검색" value={q} onChange={(e) => setQ(e.target.value)} autoFocus />
        <select value={side} onChange={(e) => setSide(e.target.value)}>
          <option value="정답">정답 키워드</option><option value="제시">제시만</option><option value="">전체</option>
        </select>
        <select value={cat} onChange={(e) => setCat(e.target.value)}>
          <option value="">분류 전체</option><option value="(빈칸)">(빈칸)</option>
          {cats.map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <select value={src} onChange={(e) => setSrc(e.target.value)}>
          <option value="">출처 전체</option>{srcs.map((s) => <option key={s} value={s}>{s || "(없음)"}</option>)}
        </select>
        <b>{rows.length.toLocaleString()}개</b>
      </div>
      <div className="body">
        <table>
          <thead><tr><th>키워드</th><th>분류</th><th>출처</th><th>등장</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.k} onClick={() => setSel(r)} className={sel?.k === r.k ? "on" : ""}>
                <td>{r.k}</td><td>{r.cat}</td><td className="dim">{r.src}</td><td className="num">{r.seen.length}</td>
              </tr>))}
          </tbody>
        </table>
        <aside>
          {sel ? <>
            <h2>{sel.k}</h2>
            <p className="dim">{sel.cat || "분류 없음"} · {sel.src} · {sel.ans ? "정답 키워드" : "제시만"}</p>
            <ul>{sel.seen.map((s, i) => (
              <li key={i}><span className={"tag " + s.side}>{s.side}</span><code>{s.q}</code> {s.line}</li>))}</ul>
          </> : <p className="dim">키워드를 누르면 등장한 문항과 분석 줄이 나온다.</p>}
        </aside>
      </div>
    </main>);
}
