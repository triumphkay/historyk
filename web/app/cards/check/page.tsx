"use client";
// G-2 점검 모음 (HANDOFF H-1). 점검한 카드를 메모와 함께 보고 오답·연도 오답·질문을 고친다.
// 고쳐 저장하면 status 수정 + 고친 값만 판정 파일에 쓰고 build_all.sh 를 돌린다. 고칠 것이 없으면 확인.
// 재검토(질문·오답, H-8)는 태그로 보이고 거른다 — 데이터 세션이 모아 고친다. 여기서 켜고 끌 수도 있다
import { useCallback, useEffect, useState } from "react";
import type { CardDetail, CardList, CardRow, Decision } from "@/lib/cards";
import { RECHECK, srcClass, type Recheck } from "@/lib/review";
import { QuizCard, Details, StatusTag, CrossTag, RecheckTags, mainCount } from "../CardView";

type Rb = { running: boolean; again: boolean; at: number; ok?: boolean; log: string };
const same = (a: string[], b: string[]) => a.length === b.length && a.every((x, i) => x === b[i]);
// 재검토 거르개: 전체 · 질문 · 오답 · 없음(메모로만 점검한 장)
type Rc = "" | Recheck | "없음";
const RCS: Rc[] = ["", "질문", "오답", "없음"];
const rcOk = (r: CardRow, rc: Rc) => !rc || (rc === "없음" ? !r.recheck?.length : !!r.recheck?.includes(rc));

export default function Check() {
  const [list, setList] = useState<CardList | null>(null);
  const [tab, setTab] = useState<"점검" | "수정">("점검");
  const [rc, setRc] = useState<Rc>("");
  const [key, setKey] = useState<string | null>(null);
  const [card, setCard] = useState<CardDetail | null>(null);
  const [rb, setRb] = useState<Rb | null>(null);
  const [err, setErr] = useState("");

  const loadList = useCallback(async () => setList(await (await fetch("/api/cards")).json()), []);
  const loadCard = useCallback(async (k: string) => setCard(await (await fetch("/api/cards/one?k=" + encodeURIComponent(k))).json()), []);
  useEffect(() => { loadList(); fetch("/api/rebuild").then((r) => r.json()).then(setRb); }, [loadList]);
  useEffect(() => {
    const t = setInterval(async () => {
      const { version } = await (await fetch("/api/cards?v")).json();
      if (list && version !== list.version) { loadList(); if (key) loadCard(key); }
      if (rb?.running) setRb(await (await fetch("/api/rebuild")).json());
    }, 2000);
    return () => clearInterval(t);
  }, [list, key, rb, loadList, loadCard]);

  const inTab = (list?.rows ?? []).filter((r) => r.status === tab);
  const rows = inTab.filter((r) => rcOk(r, rc));
  useEffect(() => { if (key) loadCard(key); else setCard(null); }, [key, loadCard]);
  useEffect(() => { if (list && (!key || !rows.some((r) => r.key === key))) setKey(rows[0]?.key ?? null); },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [list, tab, rc]);

  async function save(d: Decision, rebuild: boolean) {
    if (!key) return;
    setErr("");
    const r = await fetch("/api/decide", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ key, decision: d, rebuild }) });
    if (!r.ok) { setErr("저장 실패: " + ((await r.json()).error ?? r.statusText)); return; }
    if (rebuild) setRb({ running: true, again: false, at: 0, log: "", ok: undefined });
    const i = rows.findIndex((x) => x.key === key);
    const next = rows[i + 1]?.key ?? rows[i - 1]?.key ?? null;
    await loadList(); setKey(d.status === tab ? key : next);
  }

  if (!list) return <main className="wrap">불러오는 중…</main>;
  const n = (s: string) => list.rows.filter((r) => r.status === s).length;
  return (
    <main className="wrap">
      <header>
        <h1>점검 모음</h1>
        <nav><a href="/cards">한 장씩 검토</a> · <a href="/cards/list">목록</a> · <a href="/">키워드</a></nav>
        {rb && (rb.running ? <span className="rb run">다시 만드는 중… (build_all.sh)</span>
          : rb.at ? <span className={"rb " + (rb.ok ? "ok" : "bad")}>다시 만들기 {rb.ok ? "끝" : "실패"} {new Date(rb.at).toLocaleTimeString("ko-KR")}</span> : null)}
      </header>
      {rb && rb.at > 0 && !rb.ok && !rb.running && <pre className="err">{rb.log}</pre>}
      {err && <pre className="err">{err}</pre>}
      <div className="bar">
        <button className={tab === "점검" ? "on" : ""} onClick={() => setTab("점검")}>점검 {n("점검")}</button>
        <button className={tab === "수정" ? "on" : ""} onClick={() => setTab("수정")}>수정 {n("수정")}</button>
        <span className="dim small" style={{ marginLeft: 12 }} title="한 장씩 화면의 질문 재검토(Q)·오답 재검토(W) — 판정 값 recheck (HANDOFF H-8)">재검토</span>
        {RCS.map((v) => <button key={v} className={rc === v ? "on" : ""} onClick={() => setRc(v)}>
          {v === "" ? "전체" : v === "없음" ? "재검토 없음 (메모만)" : v} {inTab.filter((r) => rcOk(r, v)).length}</button>)}
      </div>
      <div className="body check">
        <ul className="side">
          {rows.map((r) => (
            <li key={r.key} className={r.key === key ? "on" : ""} onClick={() => setKey(r.key)}>
              <div>{r.frontA ?? r.keyword} <span className="dim">· {r.cond}</span> → {r.display}</div>
              {(r.recheck || r.cross) && <div><RecheckTags r={r.recheck} /><CrossTag x={r.cross} /></div>}
              {r.note && <div className="small notetxt">{r.note}</div>}
            </li>))}
          {rows.length === 0 && <li className="dim">{tab}{rc && ` · ${rc === "없음" ? "재검토 없음" : rc + " 재검토"}`} 카드가 없다.</li>}
        </ul>
        <div className="pane">
          {card && card.row?.key === key ? <>
            <QuizCard c={card} />
            <Editor key={key + list.version} c={card} onSave={save} />
            <Details c={card} />
          </> : key ? <p className="dim">불러오는 중…</p> : null}
        </div>
      </div>
    </main>
  );
}

function Editor({ c, onSave }: { c: CardDetail; onSave: (d: Decision, rebuild: boolean) => void }) {
  const d = c.decision;
  const baseOpts = c.options.map((o) => o.name);
  const baseYears = c.yearOptions.map((o) => o.date);
  const baseQ = c.row.question ?? "";
  const baseYQ = c.year?.question ?? "";
  const [opts, setOpts] = useState<string[]>(d?.options ?? baseOpts);
  const [years, setYears] = useState<string[]>(d?.year_options ?? baseYears);
  const [q, setQ] = useState(d?.question ?? baseQ);
  const [yq, setYq] = useState(d?.year_question ?? baseYQ);
  const [note, setNote] = useState(d?.note ?? "");
  const [rc, setRc] = useState<Recheck[]>(d?.recheck ?? []);
  const [add, setAdd] = useState("");
  const [addY, setAddY] = useState("");
  const src = new Map(c.options.map((o) => [o.name, o.source]));
  const need = mainCount(c);   // 보기에 드는 오답 수 — 복수 정답 카드는 5 − 정답 수 (H-4)

  // 이미 판정에 들어 있던 고친 값은 DB 와 같아도 남긴다 (DB 가 그 값으로 만들어졌으므로). 재검토는 아래 단추대로 (H-8)
  const out: Decision = { status: "수정", note, recheck: rc };
  if (!same(opts, baseOpts) || d?.options) out.options = opts;
  if (c.year && (!same(years, baseYears) || d?.year_options)) out.year_options = years;
  if (q.trim() !== baseQ || d?.question) out.question = q.trim();
  if (c.year && (yq.trim() !== baseYQ || d?.year_question)) out.year_question = yq.trim();
  // 고치지 않고 확인·메모만 저장할 때도 전 판정의 고친 값은 지킨다 — 생성기는 고친 값을 status 와 상관없이 쓴다
  // (수정한 장에서 한 장씩 화면의 재검토를 누르면 고친 값을 가진 점검이 된다, lib/cards.ts mergeDecision)
  const vals: Partial<Decision> = { options: d?.options, year_options: d?.year_options, question: d?.question, year_question: d?.year_question };
  const hasVals = !!(d?.options || d?.year_options || d?.question || d?.year_question);
  const changed = !same(opts, baseOpts) || (c.year && !same(years, baseYears)) || q.trim() !== baseQ || (c.year && yq.trim() !== baseYQ);
  const rcChanged = !same(rc, d?.recheck ?? []);
  const noteOnly = d?.status === "수정" && (note.trim() !== (d.note ?? "") || rcChanged);
  const badYear = years.find((y) => !/^\d{3,4}(-\d{2})?$/.test(y));
  const move = <T,>(a: T[], i: number, j: number) => { if (j < 0 || j >= a.length) return a; const b = [...a]; [b[i], b[j]] = [b[j], b[i]]; return b; };
  const toggle = (x: Recheck) => setRc((a) => RECHECK.filter((y) => (y === x ? !a.includes(x) : a.includes(y))));

  return (
    <div className="editor">
      <div className="now">판정: <StatusTag s={c.row.status} />
        <span className="dim small" style={{ marginLeft: 12 }}>재검토</span>
        {RECHECK.map((x) => <button key={x} className={"small" + (rc.includes(x) ? " on" : "")} onClick={() => toggle(x)}
          title={`${x} 재검토 — 데이터 세션이 모아 고친다. 누르면 켜고 끈다 (저장해야 남는다)`}>{rc.includes(x) ? "✔ " : ""}{x}</button>)}
      </div>
      <label>메모<textarea value={note} onChange={(e) => setNote(e.target.value)} rows={2} /></label>

      <h3>오답 <span className="dim small">위에서부터 이 순서 (앞 {need}개가 보기, 나머지는 예비 — 앱은 문제마다 {need}개를 무작위로 쓴다{c.row.multi ? ` · 복수 정답 ${c.answers.length}개` : ""}) · 저장하면 출처 `K 지정`{c.row.multi ? " · 모든 정답에 같은 오답" : ""}</span></h3>
      <ol className="ed">{opts.map((o, i) => (
        <li key={i} className={i < need ? "" : "extra"}>
          <span className="nm">{o}{i >= need && <> <span className="sptag">예비</span></>}</span> <span className={"src " + srcClass(src.get(o) ?? "")}>{src.get(o) ?? "새로 씀"}</span>
          <span className="btns"><button onClick={() => setOpts(move(opts, i, i - 1))}>↑</button><button onClick={() => setOpts(move(opts, i, i + 1))}>↓</button>
            <button onClick={() => setOpts(opts.filter((_, j) => j !== i))}>빼기</button></span>
        </li>))}</ol>
      <form className="row" onSubmit={(e) => { e.preventDefault(); const v = add.trim(); if (v && !opts.includes(v)) setOpts([...opts, v]); setAdd(""); }}>
        <input value={add} onChange={(e) => setAdd(e.target.value)} placeholder="오답 직접 쓰기 — Enter" /><button type="submit">더하기</button>
        {!same(opts, baseOpts) && <button type="button" onClick={() => setOpts(baseOpts)}>처음대로</button>}
      </form>

      {c.year && <>
        <h3>연도 오답 <span className="dim small">`1950` 또는 `1950-01`</span></h3>
        <ol className="ed">{years.map((y, i) => (
          <li key={i} className={i < 4 ? "" : "extra"}><span className="nm">{y}{i >= 4 && <> <span className="sptag">예비</span></>}</span>
            <span className="btns"><button onClick={() => setYears(move(years, i, i - 1))}>↑</button><button onClick={() => setYears(move(years, i, i + 1))}>↓</button>
              <button onClick={() => setYears(years.filter((_, j) => j !== i))}>빼기</button></span></li>))}</ol>
        <form className="row" onSubmit={(e) => { e.preventDefault(); const v = addY.trim(); if (v && !years.includes(v)) setYears([...years, v]); setAddY(""); }}>
          <input value={addY} onChange={(e) => setAddY(e.target.value)} placeholder="연도 오답 — Enter" /><button type="submit">더하기</button>
          {!same(years, baseYears) && <button type="button" onClick={() => setYears(baseYears)}>처음대로</button>}
        </form>
        {badYear && <div className="err">연도 꼴이 아니다: {badYear}</div>}
      </>}

      <label>질문<input value={q} onChange={(e) => setQ(e.target.value)} /></label>
      {c.year && <label>연도 문제<input value={yq} onChange={(e) => setYq(e.target.value)} /></label>}

      <div className="row">
        <button className="ok" disabled={!(changed || noteOnly) || !!badYear || opts.length === 0} onClick={() => onSave(out, true)}
          title={changed || noteOnly ? "" : "고친 것이 없다"}>고쳐서 저장 (다시 만들기)</button>
        {/* 수정을 확인으로 바꾸면 K 지정 값이 사라진다 — 수정 탭에서는 내지 않는다. 고친 값을 가진 점검은 확인하면 수정으로 (값을 지킨다) */}
        {c.row.status !== "수정" && <button onClick={() => onSave(hasVals ? { ...vals, status: "수정", note } : { status: "확인", note }, false)}
          title="재검토는 지운다">고칠 것 없음 → 확인</button>}
        {c.row.status === "점검" && <button onClick={() => onSave({ ...vals, status: "점검", note, recheck: rc }, false)}>메모·재검토만 저장</button>}
      </div>
    </div>
  );
}
