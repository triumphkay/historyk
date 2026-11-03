// 정본(json)을 읽어 키워드 목록을 만든다. json 이 바뀌면 다시 만든다.
import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";

const DP = path.resolve(process.cwd(), "..", "data-pipeline");
const WATCH = ["sources/handchecked", "hardcodes", "analysis/scripts"];

export type Seen = { q: string; side: "제시" | "정답" | "오답"; line: string };
export type Kw = { k: string; cat: string; src: string; ans: boolean; role: "정답" | "오답풀" | "제시"; acts: string[]; inner: string[]; seen: Seen[] };
export type Data = { version: number; builtAt: string; tree: unknown; rows: Kw[]; error?: string };

function stamp(): number {
  let m = 0;
  for (const d of WATCH) {
    const dir = path.join(DP, d);
    for (const f of fs.readdirSync(dir)) {
      if (!/\.(json|tsv|txt|py)$/.test(f)) continue;
      m = Math.max(m, fs.statSync(path.join(dir, f)).mtimeMs);
    }
  }
  return Math.floor(m);
}

let cache: Data | null = null;

function lines(q: any): { side: Seen["side"]; line: string }[] {
  const out: { side: Seen["side"]; line: string }[] = [];
  for (const l of q["passage-analyze"] ?? []) out.push({ side: "제시", line: String(l) });
  (q.analyze ?? []).forEach((l: any, i: number) =>
    out.push({ side: i + 1 === q.answer ? "정답" : "오답", line: String(l) }));
  return out;
}

function build(version: number): Data {
  const sd = path.join(DP, "analysis/scripts");
  let error: string | undefined;
  try {
    for (const s of ["build_registry_a.py", "build_registry_b.py", "build_registry_c.py"])
      execFileSync("python3", [path.join(sd, s)], { cwd: DP, stdio: "pipe" });
  } catch (e: any) {
    error = String(e.stderr || e.stdout || e.message).slice(-1500);
  }
  const tsv = fs.readFileSync(path.join(DP, "analysis/keyword-registry-draft.tsv"), "utf8").trim().split("\n");
  const rows: Kw[] = tsv.slice(1).map((r) => {
    const [k, cat = "", src = "", ans = ""] = r.split("\t");
    return { k, cat, src, ans: ans === "정답", role: (ans === "정답" ? "정답" : ans === "오답풀" ? "오답풀" : "제시") as Kw["role"], acts: [], inner: [], seen: [] };
  });
  // 행위: 대표 키워드에 붙어 쓰인 행위
  const byK = new Map(rows.map((r) => [r.k, r]));
  for (const l of fs.readFileSync(path.join(DP, "analysis/split-applied.tsv"), "utf8").trim().split("\n").slice(1)) {
    const [, rep, act] = l.split("\t");
    const r = byK.get(rep); if (r && act && !r.acts.includes(act)) r.acts.push(act);
  }
  // 포함 관계: 이 키워드 안에 들어 있는 다른 키워드 (국가·시대 접두는 표기 규칙이라 뺀다)
  const PRE = new Set(["고구려","고려","조선","신라","백제","발해","고조선","대한민국","대한제국","후백제","후고구려","일제강점기"]);
  const esc0 = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const a of rows) {
    if (a.k.length < 2) continue;
    const re = new RegExp(`(^|[\\s·,\\[\\]>])${esc0(a.k)}($|[\\s·,\\[\\]])`);
    for (const b of rows)
      if (a !== b && b.k.includes(a.k) && re.test(b.k) && !(PRE.has(a.k) && b.k.startsWith(a.k + " "))) b.inner.push(a.k);
  }
  // 등장 문항: 분석 줄에 키워드가 낱말 단위로 들어 있으면 기록
  const all: { q: string; side: Seen["side"]; line: string }[] = [];
  const hd = path.join(DP, "sources/handchecked");
  for (const f of fs.readdirSync(hd).filter((f) => f.endsWith(".json")).sort((a, b) => parseInt(a) - parseInt(b))) {
    const r = f.replace(".json", "");
    for (const q of JSON.parse(fs.readFileSync(path.join(hd, f), "utf8")))
      for (const l of lines(q)) all.push({ q: `${r}-${q.number}`, ...l });
  }
  const esc = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  for (const row of rows) {
    const re = new RegExp(`(^|[\\[,\\]·\\s-])${esc(row.k)}($|[\\[,\\]·\\s:])`);
    for (const a of all) if (a.line.includes(row.k) && re.test(a.line)) row.seen.push(a);
  }
  const tree = JSON.parse(fs.readFileSync(path.join(DP, "hardcodes/categories.json"), "utf8"))["트리"];
  return { version, builtAt: new Date().toISOString(), tree, rows, error };
}

export function getData(): Data {
  const v = stamp();
  if (!cache || cache.version !== v) cache = build(v);
  return cache;
}
export function getVersion(): number { return stamp(); }
