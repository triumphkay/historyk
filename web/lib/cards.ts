// 검토 웹(G-2): 카드 결과물(output/historyk.db)과 판정 파일(hardcodes/review-decisions.json)을 읽는다.
// DB 는 결과물이다 — 읽기만 한다. 쓰는 것은 판정 파일 하나뿐이다 (PROJECT.md 8장 G-2, HANDOFF H-1).
import fs from "node:fs";
import path from "node:path";
import { execFileSync, spawn } from "node:child_process";
import { band, normRecheck, reasonKind, type Recheck } from "./review";

export const DP = path.resolve(process.cwd(), "..", "data-pipeline");
const DB = path.join(DP, "output/historyk.db");
const DEC = path.join(DP, "hardcodes/review-decisions.json");
// 다시 볼 카드 (K 11-30): AI 가 규칙을 바꿔 고친 카드 — 판정이 없거나 판정 뒤 바뀌었으면 맨 앞 띠(0)에, 파일에 적은 순서대로
const FOCUS = path.join(DP, "hardcodes/review-focus.json");
function readFocus(): Map<string, { why: string; ord: number }> {
  try { const j = JSON.parse(fs.readFileSync(FOCUS, "utf8"))["카드"] ?? {}; return new Map(Object.entries(j).map(([k, v], i) => [k, { why: String(v), ord: i }])); } catch { return new Map(); }
}
const HC = path.join(DP, "sources/handchecked");
export const IMG = path.join(DP, "sources/images");

// 대기: 판정 없음 · 확인: 이상 없음 · 점검: 나중에 다시 볼 것(메모) · 수정: 점검한 것을 고침
export type Status = "대기" | "확인" | "점검" | "수정";
// seen: 판정할 때 K 가 본 것 (HANDOFF H-7·H-8) — 오답 이름·연도 오답 날짜(모두, 예비 포함)·질문 문구. 웹이 쓰고 웹만 읽는다(생성기는 읽지 않는다).
// front = 그때 보기에 나온 오답 수(5 − 정답 수). front 가 없는 옛 seen(H-7, 11-18 H-8 전)은 앞 front 개 오답·앞 4개 연도 오답만 담았다
export type Seen = { options?: string[]; front?: number; year_options?: string[]; question?: string; year_question?: string };
// recheck: 재검토 — 점검을 메모 없이 버튼으로, 무엇을 다시 볼지 (H-8). 생성기는 읽지 않고 데이터 세션이 모아 고친다
export type Decision = { status: Exclude<Status, "대기">; note?: string; options?: string[]; year_options?: string[]; question?: string; year_question?: string; recheck?: Recheck[]; seen?: Seen };
export type Changed = { what: string; before: string; now: string; gone?: string[]; added?: string[] };
// 교차 검증 (H-8 4번) — DB crosscheck. rank 1 큰 문제 · 2 한쪽이라도 문제를 적음 · 3 astra·Claude 모두 문제 없음. who: astra / Claude / 둘 다
export type Cross = { rank: 1 | 2 | 3; who: string | null; astra: string | null; claude: string | null; qids: string[] };
export type Opt = { name: string; display: string; source: string };
export type YearOpt = { date: string; display: string; source: string };
export type Source = { exam: number; no: number; place: string; line: number; step: number; side: string; score: number; how: string };
export type Ans = { answer: string; display: string; key: string };
// 검토 한 장. 정답마다 한 장이고, 복수 정답 카드(multi)만 카드 한 장에 정답을 모두 담는다 (HANDOFF H-4, PROJECT.md 5.1)
export type CardRow = {
  key: string;      // 판정 키 = DB card_answers.review_key (글 `제시|조건|정답`, 이미지 `img|그림|묻는 것|정답`). 복수 정답 카드는 첫 정답의 키 (H-4·H-6)
  keys: string[];   // 이 장의 판정을 찾는 키 — 정답 순서대로 review_key, 옛 키 `card_id|정답`. 생성기(dec_get)가 찾는 순서와 같다
  id: string; kind: "글" | "이미지"; form: string; keyword: string; act: string | null; frontA: string | null; cond: string;
  category: string | null; excluded: string | null; noQuiz: string | null; importance: number; examCount: number; textCard: string | null;
  ord: number; answer: string; display: string; question: string | null; questionSource: string | null; asked: boolean;
  yearOnly: boolean;   // 연도만 묻는 정답 (K 12-02) — 연도 문제만 내고 question(왕·시기 질문)은 내지 않는다
  dates: string[]; answerSources: string[]; frontB: string | null;
  multi: boolean; answers: Ans[];   // answer·display 는 첫 정답 (display 는 복수 정답이면 `장인환, 전명운`), answers 는 정답 모두
  reasons: string[]; reasonKinds: string[]; status: Status; note?: string; recheck?: Recheck[];
  // 판정 뒤 카드가 바뀐 장 (H-7): 판정 때 본 것(seen)과 지금 DB 가 다르다 — status 는 대기로 돌리고, 전 판정은 was, 바뀐 것은 changed
  was?: Exclude<Status, "대기">; changed?: Changed[];
  focus?: string; focusOrd?: number;   // 다시 볼 카드 (review-focus.json, K 11-30) — 왜 다시 보는지
  priority: 1 | 2 | null;   // 검토 우선순위 (DB review.priority, H-5): 1 K 가 직접 확인할 것 · 2 AI 가 채운 오답·모호한 기출
  group: 1 | 2 | 3;   // 1 검토 사유 있는 학습 대상 · 2 검토 사유 있는 학습 제외 · 3 나머지. 검토 순서는 우선순위 띠(lib/review.ts band) → group
  cross: Cross | null;   // 교차 검증 (H-8). 표가 없는 DB 나 검증하지 않은 장은 null. 복수 정답 카드는 정답 중 가장 앞 순위
};
type RawRow = Omit<CardRow, "key" | "keys" | "answers" | "reasonKinds" | "status" | "note" | "recheck" | "group" | "was" | "changed" | "focus" | "focusOrd"> & { reviewKey: string | null };
type Detail = { frontB: string[]; sources: Source[]; images: string[]; accept: Record<string, string[]>; options: Record<string, Opt[]>;
  year: Record<string, { question: string; date: string; display: string }>; yearOptions: Record<string, YearOpt[]> };
export type CardList = { version: string; builtAt: string; rows: CardRow[]; hasCross: boolean; error?: string };
export type ExamQ = { exam: number; no: number; form: string; question: string; type?: string; req?: string; passage: string[]; passageAnalyze: string[];
  options: string[]; analyze: string[]; answer: number; timeline?: string[]; statements?: string[]; optionImages: (string | null)[] };
export type CardDetail = {
  row: CardRow; decision?: Decision; decisionKey?: string; frontB: string[]; images: string[];
  answers: (Ans & { accept: string[] })[]; options: Opt[];   // 복수 정답 카드의 오답은 모든 정답 줄에 같다 — 첫 정답 것을 쓴다
  year?: { question: string; date: string; display: string }; yearOptions: YearOpt[];
  sources: (Source & { q?: ExamQ })[]; siblings: { key: string; cond: string; display: string; status: Status }[];
};

const normStatus = (s?: string): Status => (s === "통과" ? "확인" : (s as Status)) || "대기";

const mtime = (f: string) => { try { return Math.floor(fs.statSync(f).mtimeMs); } catch { return 0; } };
const hcStamp = () => Math.max(0, ...fs.readdirSync(HC).filter((f) => f.endsWith(".json")).map((f) => mtime(path.join(HC, f))));
export const getVersion = () => `${mtime(DB)}-${mtime(DEC)}-${mtime(FOCUS)}-${rebuild.at}`;

// ── 판정 파일 ───────────────────────────────────────────
function readDecFile(): { 안내?: string; 판정: Record<string, Decision> } {
  const j = JSON.parse(fs.readFileSync(DEC, "utf8"));
  return { ...j, 판정: j["판정"] ?? {} };
}
export const readDecisions = () => readDecFile()["판정"];

// 한 장씩 화면의 판정을 지금 판정에 얹는다 (merge, H-8). 생성기는 판정의 고친 값(수정의 K 지정 오답·연도 오답·질문)을 status 와 상관없이 쓴다 —
// 그 값은 지킨다. 확인: 고친 값이 있으면 수정으로 다시 쓰고(H-7) 재검토는 지운다 · 점검(메모·재검토): 메모는 새로 적은 것(안 적었으면 전 메모),
// 재검토는 전 것에 더한다 (`질문` 을 누른 장에서 `오답` 을 누르면 ["질문", "오답"]).
// 판정 뒤 바뀐 장(H-7, stale)은 전 재검토와 (고친 값이 없는 판정의) 전 메모를 얹지 않는다 — 바뀌기 전 카드에 대한 것이다
// (점검 메모대로 고쳐진 장이면 이미 풀린 것). 고친 값과 그 메모는 지킨다 — 고친 값은 지금도 카드에 쓰인다
const VALS = ["options", "year_options", "question", "year_question"] as const;
function mergeDecision(prev: Decision | undefined, d: Decision, stale: boolean): Decision {
  const vals: Partial<Decision> = {};
  for (const k of VALS) if (prev?.[k] != null) Object.assign(vals, { [k]: prev[k] });
  const hasVals = Object.keys(vals).length > 0;
  const note = stale && !hasVals ? undefined : prev?.note, rc = stale ? [] : prev?.recheck ?? [];
  if (d.status === "확인") return hasVals ? { ...vals, status: "수정", note } : { status: "확인" };
  if (d.status === "점검") return { ...vals, status: "점검", note: d.note ?? note, recheck: normRecheck([...rc, ...(d.recheck ?? [])]) };
  return d;
}

// 판정 한 개를 쓴다 (d 가 null 이면 판정을 지운다 — 대기로 되돌림). 파일은 웹만 쓰므로 통째로 쓴다, 들여쓰기 2칸.
// 키는 그 장의 review_key (H-6). 같은 장의 다른 키(옛 키 `card_id|정답`, 복수 정답 카드의 다른 정답 키)에 남은 판정은 지운다 — 한 장에 판정 하나.
// 받는 key 는 그 장의 어느 키든 된다. merge 면 지금 판정에 얹는다(위). 없는 카드면 null, 아니면 쓴 키와 쓴 판정
export function writeDecision(key: string, d: Decision | null, merge = false): { key: string; decision: Decision | null } | null {
  const row = findRow(key);
  if (!row) return null;
  const j = readDecFile();
  const pk = row.keys.find((k) => j["판정"][k]), prev = pk ? j["판정"][pk] : undefined;
  if (d && merge) d = mergeDecision(prev && { ...prev, status: normStatus(prev.status) as Decision["status"] }, d, !!row.changed?.length);
  for (const k of row.keys) if (k !== row.key) delete j["판정"][k];
  let clean: Decision | null = null;
  if (d) {
    const c: Record<string, unknown> = { status: d.status };
    const v0 = { ...d, recheck: d.recheck && normRecheck(d.recheck) };
    for (const k of ["options", "year_options", "question", "year_question", "note", "recheck"] as const) {
      const v = v0[k];
      if (Array.isArray(v) ? v.length : typeof v === "string" && v.trim()) c[k] = typeof v === "string" ? v.trim() : v;
    }
    c.seen = seenNow(row, row.answers.length, d);
    j["판정"][row.key] = clean = c as Decision;
  } else delete j["판정"][row.key];
  fs.writeFileSync(DEC, JSON.stringify(j, null, 2) + "\n", "utf8");
  cache = null;
  return { key: row.key, decision: clean };
}

// ── DB ───────────────────────────────────────────────
let base: { at: number; rows: RawRow[]; detail: Record<string, Detail>; hasCross: boolean } | null = null;
let cache: CardList | null = null;
let index = new Map<string, CardRow>();   // 판정 키(옛 키 포함) → 장
let baseError: string | undefined;
export function findRow(key: string) { getCards(); return index.get(key) ?? null; }

// 지금 카드에 있는 것 (H-7·H-8): 오답 이름 모두 — 예비 포함, 앱은 문제를 낼 때마다 오답 중 4개를 무작위로 쓴다(PROJECT.md 3.2) ·
// 그때 보기에 나온 오답 수(front = 5 − 정답 수) · 연도 오답 날짜 모두 · 질문 문구.
// 판정이 고친 값(수정의 K 지정)은 고친 것이 곧 본 것이다 — 다시 만들기 전이라 DB 가 아직 옛 값이어도
function seenNow(r: { id: string; answer: string; question: string | null }, nAnswers: number, d?: Decision): Seen {
  const det = base?.detail[r.id];
  const yr = det?.year?.[r.answer];
  const s: Seen = { options: d?.options ?? (det?.options?.[r.answer] ?? []).map((o) => o.name), front: 5 - nAnswers };
  const q = d?.question ?? r.question; if (q) s.question = q;
  if (yr || d?.year_options) s.year_options = d?.year_options ?? (det?.yearOptions?.[r.answer] ?? []).map((o) => o.date);
  const yq = d?.year_question ?? yr?.question; if (yq) s.year_question = yq;
  return s;
}
// 판정 때 본 것과 지금을 맞춰 본다. 오답은 이름 모음으로 — 순서만 바뀐 것은 같다. seen 이 없는 옛 판정은 맞춰 보지 않는다.
// front 가 없는 옛 seen(H-7)은 앞 오답(front 개)·앞 연도 오답 4개만 담았으므로 지금 것도 앞에서 그만큼만 맞춰 본다 (H-8 3번)
function diffSeen(seen: Seen | undefined, now: Seen): Changed[] {
  if (!seen) return [];
  const old = seen.front == null;
  const cut = (a: string[] = [], n: number) => (old ? a.slice(0, n) : a);
  const out: Changed[] = [];
  const set = (what: string, a: string[] = [], b: string[] = []) => {
    if (a.length === b.length && [...a].sort().join("\n") === [...b].sort().join("\n")) return;
    out.push({ what, before: a.join(", ") || "(없음)", now: b.join(", ") || "(없음)", gone: a.filter((x) => !b.includes(x)), added: b.filter((x) => !a.includes(x)) });
  };
  const str = (what: string, a = "", b = "") => { if (a !== b) out.push({ what, before: a || "(없음)", now: b || "(없음)" }); };
  set("오답", seen.options, cut(now.options, now.front ?? 4)); str("질문", seen.question, now.question);
  set("연도 오답", seen.year_options, cut(now.year_options, 4)); str("연도 문제", seen.year_question, now.year_question);
  return out;
}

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
  const focus = readFocus();
  const raws = base?.rows ?? [];   // card_id · ord 순
  const rows: CardRow[] = [];
  const keyOf = (x: RawRow) => x.reviewKey || `${x.id}|${x.answer}`;
  for (let i = 0; i < raws.length; ) {
    // 복수 정답 카드는 정답을 모두 묶어 한 장 (H-4). 아니면 정답마다 한 장
    let j = i + 1;
    if (raws[i].multi) while (j < raws.length && raws[j].id === raws[i].id) j++;
    const grp = raws.slice(i, j); i = j;
    const { reviewKey: _rk, ...r } = grp[0];
    // 판정은 정답 순서대로 review_key → 옛 키 `card_id|정답` 로 찾는다 — 생성기가 카드 전체에 쓰는 판정과 같은 것 (build_distractors.py dec_get·a0)
    const keys = grp.flatMap((x) => [x.reviewKey, `${x.id}|${x.answer}`]).filter((k): k is string => !!k);
    const dk = keys.find((k) => dec[k]), d = dk ? dec[dk] : undefined;
    // 검토 사유는 복수 정답 카드면 첫 정답 줄에만 있다 (생성기) — 모두 모아 둔다
    const reasons = [...new Set(grp.flatMap((x) => x.reasons))];
    // `K 점검` 은 점검 판정이 붙인 사유다 — 원래 검토 대상인지 가를 때는 뺀다. 판정이 있으면 검토 대상으로 친다
    // (확인·수정한 정답은 다시 만든 DB 에서 사유가 지워지므로)
    const has = reasons.some((w) => w !== "K 점검") || !!d;
    const ps = grp.map((x) => x.priority).filter((p): p is 1 | 2 => p != null);
    // 판정 뒤 카드가 바뀌었으면 판정 없음으로 다룬다 (H-7) — 검토 대상에는 그대로 남는다
    const changed = d ? diffSeen(d.seen, seenNow(r, grp.length, d)) : [];
    const stale = changed.length > 0;
    const fk = keys.find((k) => focus.has(k)), fo = fk && (!d || stale) ? focus.get(fk) : undefined;
    // 교차 검증은 정답마다 (review_key) — 복수 정답 카드는 가장 앞 순위
    const cross = grp.reduce<Cross | null>((a, x) => (x.cross && (!a || x.cross.rank < a.rank) ? x.cross : a), null);
    rows.push({ ...r, key: keyOf(grp[0]), keys: [...new Set(keys)], answers: grp.map((x) => ({ answer: x.answer, display: x.display, key: keyOf(x) })),
      display: grp.map((x) => x.display).join(", "), reasons, reasonKinds: [...new Set(reasons.map(reasonKind))], status: stale ? "대기" : normStatus(d?.status), note: d?.note,
      ...(d?.recheck?.length ? { recheck: normRecheck(d.recheck) } : {}),
      ...(fo ? { focus: fo.why, focusOrd: fo.ord } : {}),
      ...(stale ? { was: normStatus(d!.status) as Exclude<Status, "대기">, changed } : {}),
      priority: ps.length ? (Math.min(...ps) as 1 | 2) : null, group: (has ? (r.excluded ? 2 : 1) : 3) as CardRow["group"], cross });
  }
  // 검토 순서 (H-5): 우선순위 1 → 2 → 우선순위 없는 검토 대상 → 나머지. 같은 띠 안은 그전 순서 — 학습 대상 → 학습 제외, 형 · 제시 · 조건
  const ko = (a: string, b: string) => a.localeCompare(b, "ko");
  rows.sort((a, b) => band(a) - band(b) || (a.focusOrd ?? 1e9) - (b.focusOrd ?? 1e9) || a.group - b.group || ko(formKey(a.form), formKey(b.form)) || ko(a.frontA ?? a.keyword, b.frontA ?? b.keyword) || ko(a.cond, b.cond) || ko(a.id, b.id) || a.ord - b.ord);
  index = new Map(rows.flatMap((r) => r.keys.map((k) => [k, r] as const)));
  cache = { version: v, builtAt: new Date().toISOString(), rows, hasCross: !!base?.hasCross, error };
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

// 장 하나. key 는 그 장의 어느 판정 키든 된다 (옛 키 `card_id|정답` 로 연 주소도 연다)
export function getCard(key: string): CardDetail | null {
  const list = getCards();
  const row = index.get(key);
  if (!row || !base) return null;
  const d = base.detail[row.id];
  const ex = getExams();
  const decs = readDecisions();
  const dk = row.keys.find((k) => decs[k]), dec = dk ? decs[dk] : undefined;
  return {
    row, decision: dec ? { ...dec, status: normStatus(dec.status) as Decision["status"] } : undefined, decisionKey: dk,
    frontB: d?.frontB ?? [], images: d?.images ?? [], answers: row.answers.map((a) => ({ ...a, accept: d?.accept?.[a.answer] ?? [a.answer] })),
    options: d?.options?.[row.answer] ?? [], year: d?.year?.[row.answer], yearOptions: d?.yearOptions?.[row.answer] ?? [],
    sources: (d?.sources ?? []).map((s) => ({ ...s, q: ex.get(`${s.exam}-${s.no}`) })),
    siblings: row.kind === "글" ? list.rows.filter((r) => r.frontA === row.frontA && r.key !== row.key).map((r) => ({ key: r.key, cond: r.cond, display: r.display, status: r.status })) : [],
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
