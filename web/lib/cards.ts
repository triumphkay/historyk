// 검토 웹(G-2): 카드 결과물(output/historyk.db)과 판정 파일(hardcodes/review-decisions.json)을 읽는다.
// DB 는 결과물이다 — 읽기만 한다. 쓰는 것은 판정 파일 하나뿐이다 (PROJECT.md 8장 G-2, HANDOFF H-1).
import fs from "node:fs";
import path from "node:path";
import { execFileSync, spawn } from "node:child_process";

export const DP = path.resolve(process.cwd(), "..", "data-pipeline");
const DB = path.join(DP, "output/historyk.db");
const DEC = path.join(DP, "hardcodes/review-decisions.json");
const HC = path.join(DP, "sources/handchecked");
export const IMG = path.join(DP, "sources/images");

// 대기: 판정 없음 · 확인: 이상 없음 · 점검: 나중에 다시 볼 것(메모) · 수정: 점검한 것을 고침
export type Status = "대기" | "확인" | "점검" | "수정";
export type Decision = { status: Exclude<Status, "대기">; note?: string; options?: string[]; year_options?: string[]; question?: string; year_question?: string };
export type Opt = { name: string; display: string; source: string };
export type YearOpt = { date: string; display: string; source: string };
export type Source = { exam: number; no: number; place: string; line: number; step: number; side: string; score: number; how: string };
export type CardRow = {
  key: string; id: string; kind: "글" | "이미지"; form: string; keyword: string; act: string | null; frontA: string | null; cond: string;
  category: string | null; excluded: string | null; noQuiz: string | null; importance: number; examCount: number; textCard: string | null;
  ord: number; answer: string; display: string; question: string | null; questionSource: string | null; asked: boolean;
  dates: string[]; answerSources: string[]; frontB: string | null;
  reasons: string[]; reasonKinds: string[]; status: Status; note?: string;
  group: 1 | 2 | 3;   // 검토 순서 묶음: 1 검토 사유 있는 학습 대상 · 2 검토 사유 있는 학습 제외 · 3 나머지
};
type Detail = { frontB: string[]; sources: Source[]; images: string[]; accept: Record<string, string[]>; options: Record<string, Opt[]>;
  year: Record<string, { question: string; date: string; display: string }>; yearOptions: Record<string, YearOpt[]> };
export type CardList = { version: string; builtAt: string; rows: CardRow[]; error?: string };
export type ExamQ = { exam: number; no: number; form: string; question: string; type?: string; req?: string; passage: string[]; passageAnalyze: string[];
  options: string[]; analyze: string[]; answer: number; timeline?: string[]; statements?: string[]; optionImages: (string | null)[] };
export type CardDetail = {
  row: CardRow; decision?: Decision; frontB: string[]; images: string[]; accept: string[]; options: Opt[];
  year?: { question: string; date: string; display: string }; yearOptions: YearOpt[];
  sources: (Source & { q?: ExamQ })[]; siblings: { key: string; cond: string; display: string; status: Status }[];
};

// 검토 사유를 걸러 보기 묶음으로 ("연도 보충 필요 (3개)" → "연도 보충 필요", "손 지정 — 정답 바뀜: …" → "손 지정 — 정답 바뀜")
export const REASON_KINDS = ["기출 밖 오답", "연도 자동", "연도 보충 필요", "손 지정 — 정답 바뀜", "K 점검"] as const;
export const reasonKind = (r: string) => REASON_KINDS.find((k) => r.startsWith(k)) ?? r;
const normStatus = (s?: string): Status => (s === "통과" ? "확인" : (s as Status)) || "대기";

const mtime = (f: string) => { try { return Math.floor(fs.statSync(f).mtimeMs); } catch { return 0; } };
const hcStamp = () => Math.max(0, ...fs.readdirSync(HC).filter((f) => f.endsWith(".json")).map((f) => mtime(path.join(HC, f))));
export const getVersion = () => `${mtime(DB)}-${mtime(DEC)}-${rebuild.at}`;

// ── 판정 파일 ───────────────────────────────────────────
function readDecFile(): { 안내?: string; 판정: Record<string, Decision> } {
  const j = JSON.parse(fs.readFileSync(DEC, "utf8"));
  return { ...j, 판정: j["판정"] ?? {} };
}
export const readDecisions = () => readDecFile()["판정"];

// 판정 한 개를 쓴다 (d 가 null 이면 판정을 지운다 — 대기로 되돌림). 파일은 웹만 쓰므로 통째로 쓴다, 들여쓰기 2칸.
export function writeDecision(key: string, d: Decision | null) {
  const j = readDecFile();
  if (d) {
    const clean: Record<string, unknown> = { status: d.status };
    for (const k of ["options", "year_options", "question", "year_question", "note"] as const) {
      const v = d[k];
      if (Array.isArray(v) ? v.length : typeof v === "string" && v.trim()) clean[k] = typeof v === "string" ? v.trim() : v;
    }
    j["판정"][key] = clean as Decision;
  } else delete j["판정"][key];
  fs.writeFileSync(DEC, JSON.stringify(j, null, 2) + "\n", "utf8");
  cache = null;
}

// ── DB ───────────────────────────────────────────────
let base: { at: number; rows: Omit<CardRow, "key" | "reasonKinds" | "status" | "note" | "group">[]; detail: Record<string, Detail> } | null = null;
let cache: CardList | null = null;
let baseError: string | undefined;

function loadBase() {
  const at = mtime(DB);
  if (base && base.at === at) return;
  try {
    const out = execFileSync("python3", [path.join(process.cwd(), "lib/cards_list.py"), DB], { maxBuffer: 256 << 20 }).toString();
    base = { at, ...JSON.parse(out) }; baseError = undefined;
  } catch (e: any) {
    baseError = String(e.stderr || e.message).slice(-1500);
  }
}

const formKey = (f: string) => f;   // "1형" < "2형" < "3형"
export function getCards(): CardList {
  const v = getVersion();
  if (cache && cache.version === v) return cache;
  loadBase();
  let error = baseError;
  let dec: Record<string, Decision> = {};
  try { dec = readDecisions(); } catch (e: any) { error = (error ? error + "\n" : "") + "판정 파일: " + e.message; }
  const rows: CardRow[] = (base?.rows ?? []).map((r) => {
    const key = `${r.id}|${r.answer}`, d = dec[key];
    // `K 점검` 은 점검 판정이 붙인 사유다 — 원래 검토 대상인지 가를 때는 뺀다. 판정이 있으면 검토 대상으로 친다
    // (확인·수정한 정답은 다시 만든 DB 에서 사유가 지워지므로)
    const real = r.reasons.filter((w) => w !== "K 점검");
    const has = real.length > 0 || !!d;
    return { ...r, key, reasonKinds: [...new Set(r.reasons.map(reasonKind))], status: normStatus(d?.status), note: d?.note,
      group: (has ? (r.excluded ? 2 : 1) : 3) as CardRow["group"] };
  });
  const ko = (a: string, b: string) => a.localeCompare(b, "ko");
  rows.sort((a, b) => a.group - b.group || ko(formKey(a.form), formKey(b.form)) || ko(a.frontA ?? a.keyword, b.frontA ?? b.keyword) || ko(a.cond, b.cond) || ko(a.id, b.id) || a.ord - b.ord);
  cache = { version: v, builtAt: new Date().toISOString(), rows, error };
  return cache;
}

// ── 원문 문항 ───────────────────────────────────────────
let exams: { at: number; map: Map<string, ExamQ> } | null = null;
let imgSet: Set<string> | null = null;
function getExams() {
  const at = hcStamp();
  if (exams && exams.at === at) return exams.map;
  imgSet = new Set(fs.readdirSync(IMG));
  const map = new Map<string, ExamQ>();
  for (const f of fs.readdirSync(HC).filter((f) => /^\d+\.json$/.test(f))) {
    const exam = parseInt(f);
    for (const q of JSON.parse(fs.readFileSync(path.join(HC, f), "utf8"))) {
      const pad = (n: number) => String(n).padStart(2, "0");
      const options: string[] = (q.options ?? []).map(String);
      map.set(`${exam}-${q.number}`, {
        exam, no: q.number, form: q.form, question: q.question, type: q.type, req: q.req,
        passage: (q.passage ?? []).map(String), passageAnalyze: (q["passage-analyze"] ?? []).map((l: unknown) => typeof l === "string" ? l : JSON.stringify(l)),
        options, analyze: (q.analyze ?? []).map((l: unknown) => typeof l === "string" ? l : JSON.stringify(l)), answer: q.answer,
        timeline: q.timeline, statements: q.statements,
        optionImages: options.map((o, i) => { const n = `i${exam}${pad(q.number)}${pad(i + 1)}.png`; return o.startsWith("(이미지") && imgSet!.has(n) ? n : null; }),
      });
    }
  }
  exams = { at, map };
  return map;
}

export function getCard(key: string): CardDetail | null {
  const list = getCards();
  const row = list.rows.find((r) => r.key === key);
  if (!row || !base) return null;
  const d = base.detail[row.id];
  const ex = getExams();
  const dec = readDecisions()[key];
  return {
    row, decision: dec ? { ...dec, status: normStatus(dec.status) as Decision["status"] } : undefined,
    frontB: d?.frontB ?? [], images: d?.images ?? [], accept: d?.accept?.[row.answer] ?? [row.answer],
    options: d?.options?.[row.answer] ?? [], year: d?.year?.[row.answer], yearOptions: d?.yearOptions?.[row.answer] ?? [],
    sources: (d?.sources ?? []).map((s) => ({ ...s, q: ex.get(`${s.exam}-${s.no}`) })),
    siblings: row.kind === "글" ? list.rows.filter((r) => r.frontA === row.frontA && r.key !== key).map((r) => ({ key: r.key, cond: r.cond, display: r.display, status: r.status })) : [],
  };
}

// ── 다시 만들기 (build_all.sh) — 한 번에 하나만 돈다. 도는 중에 또 부르면 끝난 뒤 한 번 더 돈다 ──
// Next 는 라우트마다 모듈을 따로 올린다 — 상태를 globalThis 에 둬야 /api/decide 가 시작한 것을 /api/rebuild 가 본다
type Rebuild = { running: boolean; again: boolean; at: number; ok?: boolean; log: string };
const g = globalThis as unknown as { __historykRebuild?: Rebuild };
export const rebuild: Rebuild = (g.__historykRebuild ??= { running: false, again: false, at: 0, log: "" });
export function startRebuild() {
  if (rebuild.running) { rebuild.again = true; return; }
  rebuild.running = true; rebuild.again = false; rebuild.log = "";
  const p = spawn("sh", [path.join(DP, "analysis/scripts/build_all.sh")], { cwd: path.resolve(DP, "..") });
  const add = (b: Buffer) => { rebuild.log = (rebuild.log + b.toString()).slice(-6000); };
  p.stdout.on("data", add); p.stderr.on("data", add);
  p.on("close", (code) => {
    rebuild.running = false; rebuild.ok = code === 0; rebuild.at = Date.now(); cache = null;
    if (rebuild.again) startRebuild();
  });
}
