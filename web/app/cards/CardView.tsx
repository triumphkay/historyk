"use client";
// 카드 한 장 (G-2 "화면" 2, HANDOFF H-2·H-3·H-4·H-8): 위는 앱의 문제 화면처럼 — (이미지 카드만 그림) · 질문 · 5지선다(정답 ①부터 고정 — 복수 정답 카드는 정답 모두 — + 앞 오답) ·
// 예비 오답(같은 크기, H-8) · 연도 문제 · 교차 검증 1·2 의 astra·Claude 메모.
// 상세(제시 키워드·실제 문구 · 형·조건·분류·accept·나온 문항 원문·같은 제시 키워드의 다른 카드)는 아래에 접어 두고, 펼친 상태는 기억한다.
import { useState } from "react";
import type { CardDetail, Cross, ExamQ, Source } from "@/lib/cards";
import { CROSS_TITLE, PRIO_TITLE, SRC_TITLE, srcClass, type Recheck } from "@/lib/review";

const img = (f: string) => `/api/img/${encodeURIComponent(f)}`;
const NUM = ["①", "②", "③", "④", "⑤", "⑥", "⑦"];
// 오답 출처 (H-5): AI 가 채운 것(분류·인접·상위 분류·연도 자동)은 붉게 — K 가 먼저 볼 것. 기출 상위는 누렇게, K 지정은 파랗게
const Src = ({ s }: { s: string }) => <span className={"src " + srcClass(s)} title={SRC_TITLE[srcClass(s)]}>{s}</span>;

export function StatusTag({ s }: { s: string }) { return <span className={"tag st-" + s}>{s}</span>; }
// 교차 검증 순위 (H-8) — `교차 1 · 둘 다`. 누가 문제를 봤는지(who)가 없으면 순위만
export function CrossTag({ x }: { x: Cross | null | undefined }) {
  if (!x) return null;
  return <span className={"tag cross x" + x.rank} title={CROSS_TITLE[x.rank] + (x.qids.length ? `\n교차 검증 문항 ${x.qids.join(", ")}` : "")}>교차 {x.rank}{x.who ? ` · ${x.who}` : ""}</span>;
}
// 재검토 (H-8) — 판정 값 recheck. 데이터 세션이 모아 질문·오답을 고친다
export function RecheckTags({ r }: { r?: Recheck[] }) {
  return <>{(r ?? []).map((x) => <span key={x} className="tag recheck" title={`${x} 재검토 — 데이터 세션이 모아 고친다 (HANDOFF H-8)`}>{x}</span>)}</>;
}

// 보기 5개 = 정답(①부터, 복수 정답이면 모두 ✔) + 앞 오답 (5 − 정답 수)개. 나머지 오답은 예비 (PROJECT.md 5.1, HANDOFF H-4)
export const mainCount = (c: CardDetail) => 5 - c.answers.length;

export function QuizCard({ c }: { c: CardDetail }) {
  const r = c.row;
  const n = c.answers.length, need = mainCount(c);
  const main = c.options.slice(0, need), spare = c.options.slice(need);
  const ySpare = c.yearOptions.slice(4);
  return (
    <div className="quiz">
      <div className="qtop">
        {r.priority && <span className={"tag prio p" + r.priority} title={PRIO_TITLE[r.priority]}>우선 {r.priority}</span>}
        <CrossTag x={r.cross} />
        <span className="tag">{r.form} · {r.cond}</span>
        {r.multi &&<span className="tag multi" title="보기 5개에 정답을 모두 넣고 모두 골라야 맞다 (PROJECT.md 5.1)">복수 정답 {n}</span>}
        {r.excluded && <span className="tag warn">학습 제외</span>}
        {!r.asked && <span className="tag warn" title="양쪽 당사자 카드의 적게 나온 쪽 (D-11)">문제로 안 냄</span>}
        {r.changed && <span className="tag stale" title="판정한 뒤 카드의 보기·질문이 바뀌었다 — 다시 판정한다 (HANDOFF H-7)">판정 뒤 바뀜 · 전 판정 {r.was}</span>}
        {r.focus && <span className="tag stale" title="AI 가 규칙을 바꿔 고친 카드 — 다시 판정한다 (review-focus.json)">다시 볼 것 · {r.focus}</span>}
        {r.recheck && <span className="small dim">재검토</span>}<RecheckTags r={r.recheck} />
        <span className="reasons">{r.reasons.map((w, i) => <span key={i} className="tag reason" title={w}>{w.length > 30 ? w.slice(0, 30) + "…" : w}</span>)}</span>
      </div>

      {/* 바뀐 것 — 오답·연도 오답은 이름 모음으로 맞춰 보므로 빠진 것·새로 든 것을 보인다. 전·지금 목록 전체는 줄에 마우스를 올리면 */}
      {r.changed && <ul className="stalelist">{r.changed.map((x, i) => (
        <li key={i} title={`전 ${x.before}\n지금 ${x.now}`}><b>{x.what}</b>{" "}
          {x.gone || x.added ? <>
            {x.gone?.length ? <><span className="dim">빠짐</span> {x.gone.join(", ")} </> : null}
            {x.added?.length ? <><span className="dim">새로</span> {x.added.join(", ")}</> : null}
            {!x.gone?.length && !x.added?.length && <><span className="dim">전</span> {x.before} <span className="dim">→ 지금</span> {x.now}</>}
          </> : <><span className="dim">전</span> {x.before} <span className="dim">→ 지금</span> {x.now}</>}
        </li>))}
        {r.note && <li><b>메모</b> {r.note}</li>}</ul>}

      {/* 글 카드는 앞면(제시 키워드·실제 문구)을 보이지 않는다 — 질문에 이미 들어 있다. 상세 맨 위에 있다 (H-3).
          이미지 카드는 그림이 곧 문제라 카드에 남긴다 */}
      {r.kind === "이미지" && <div className="qimgs">{c.images.map((f) => <img key={f} src={img(f)} alt="" />)}</div>}

      {/* 연도만 묻는 정답 (K 12-02) — 연도 문제가 이 카드의 문제다. 왕·시기 질문은 내지 않고 답 확인에만 보인다 */}
      {r.yearOnly && c.year && (
        <div className="yearq">
          <div className="qq qmain">{c.year.question}</div>
          <div className="ychips">
            <span className="chip right">{NUM[0]} {c.year.display} ✔</span>
            {c.yearOptions.slice(0, 4).map((o, i) => <span key={i} className={"chip s-" + srcClass(o.source)}>{NUM[i + 1]} {o.display} <Src s={o.source} /></span>)}
            {ySpare.length > 0 && <span className="ysep">예비</span>}
            {ySpare.map((o, i) => <span key={"s" + i} className={"chip sp s-" + srcClass(o.source)}>{o.display} <Src s={o.source} /></span>)}
          </div>
          <div className="dim small" title="연도가 적힌 정답은 연도만 묻는다 (K 12-02) — 아래 질문과 오답은 문제로 내지 않는다">묻지 않음 (답 확인에만 보임): {r.question} → {r.display}</div>
        </div>
      )}
      {!r.yearOnly && <>
      <div className={"qq" + (r.kind === "이미지" ? "" : " qmain")}>{r.question ?? <span className="dim">(질문 없음)</span>}{r.questionSource && <span className="src">{r.questionSource}</span>}</div>
      {/* 예비 오답도 앞 오답과 같은 크기·같은 꼴 — 앱은 문제마다 오답 중 4개를 무작위로 쓰므로 예비도 문제에 나온다 (PROJECT.md 3.2, H-8 2번).
          옅은 구분선과 점선 테두리로만 가른다 */}
      <ol className="choices">
        {c.answers.map((a, i) => <li key={"a" + i} className="right"><span className="n">{NUM[i]}</span><span className="nm">{a.display}</span><span className="mark">✔ 정답</span></li>)}
        {main.map((o, i) => <li key={i} className={"s-" + srcClass(o.source)}><span className="n">{NUM[n + i]}</span><span className="nm">{o.display}</span><Src s={o.source} /></li>)}
        {c.options.length < need && <li className="dim">(오답 {c.options.length}개뿐 — {need}개가 필요)</li>}
        {spare.length > 0 && <li className="sparehead">예비 <span>앱은 문제마다 오답 {c.options.length}개 중 {need}개를 무작위로 쓴다</span></li>}
        {spare.map((o, i) => <li key={"s" + i} className={"sp s-" + srcClass(o.source)}><span className="n" /><span className="nm">{o.display}</span><Src s={o.source} /></li>)}
      </ol>

      {c.year && (
        <div className="yearq">
          <div className="qq small">{c.year.question}</div>
          <div className="ychips">
            <span className="chip right">{NUM[0]} {c.year.display} ✔</span>
            {c.yearOptions.slice(0, 4).map((o, i) => <span key={i} className={"chip s-" + srcClass(o.source)}>{NUM[i + 1]} {o.display} <Src s={o.source} /></span>)}
            {ySpare.length > 0 && <span className="ysep">예비</span>}
            {ySpare.map((o, i) => <span key={"s" + i} className={"chip sp s-" + srcClass(o.source)}>{o.display} <Src s={o.source} /></span>)}
          </div>
        </div>
      )}
      </>}

      {/* 교차 검증 1·2 (H-8 4번) — astra(정답을 모르고 푼 다른 AI)·Claude 가 적은 문제를 카드 밑에 펼쳐 둔다 */}
      {r.cross && r.cross.rank < 3 && (
        <div className={"xmemo x" + r.cross.rank}>
          <div className="xhead"><CrossTag x={r.cross} />{r.cross.qids.length > 0 && <span className="dim small">교차 검증 문항 {r.cross.qids.join(" · ")}</span>}</div>
          {r.cross.astra && <div><b>astra</b> {r.cross.astra}</div>}
          {r.cross.claude && <div><b>Claude</b> {r.cross.claude}</div>}
          {!r.cross.astra && !r.cross.claude && <div className="dim">적은 문제 없음 — astra 답은 정답과 같으나 확신이 중간·낮음이라 2순위</div>}
        </div>
      )}
    </div>
  );
}

// 상세 — 접어 두고, 펼친 상태는 브라우저에 기억한다 (다음 카드에서도 이어진다)
const OPEN_KEY = "historyk.cards.detailOpen";
export function Details({ c, onGo }: { c: CardDetail; onGo?: (key: string) => void }) {
  // 카드를 받은 뒤에만 그려지므로(서버에서 그리지 않는다) 처음부터 기억한 값을 읽는다 — 넘길 때 깜빡이지 않게
  const [open, setOpen] = useState(() => { try { return localStorage.getItem(OPEN_KEY) === "1"; } catch { return false; } });
  const toggle = () => setOpen((o) => { try { localStorage.setItem(OPEN_KEY, o ? "0" : "1"); } catch {} return !o; });
  const r = c.row;
  return (
    <div className="details">
      <button tabIndex={-1} className="dtoggle" onClick={toggle}>{open ? "▼" : "▶"} 상세 <span className="dim small">나온 문항 {c.sources.length}자리{c.siblings.length ? ` · 같은 제시의 다른 카드 ${c.siblings.length}` : ""}</span></button>
      {open && <div className="dbody">
        {r.kind === "글" && <dl className="front2">
          <dt>제시 키워드</dt><dd className="fa2">{r.frontA}</dd>
          <dt>실제 문구</dt><dd>{c.frontB.length ? <ul>{c.frontB.map((t, i) => <li key={i}>{t}</li>)}</ul> : <span className="dim">(없음)</span>}</dd>
        </dl>}
        <div className="meta">
          <span className="tag">{r.form}</span><span className="tag">{r.cond}</span>
          {r.category && <span className="dim">{r.category}</span>}
          {r.excluded && <span className="tag warn">학습 제외: {r.excluded}</span>}
          {r.noQuiz && <span className="tag warn">출제 안 함: {r.noQuiz}</span>}
          <span className="dim">{r.examCount}회차 · 중요도 {r.importance}</span>
          <code className="dim" title="card_id — 분류가 바뀌면 바뀐다">{r.id}</code>
          <code className="dim" title="판정 키 (review_key) — hardcodes/review-decisions.json">{r.key}</code>
        </div>
        {r.reasons.length > 0 && <div className="small">검토 사유: {r.reasons.join(" · ")}</div>}
        <div className="small">정답으로 받는 값: {c.answers.length > 1 ? c.answers.map((a) => `${a.display} (${a.accept.join(", ")})`).join(" · ") : c.answers[0]?.accept.join(", ")}</div>
        {r.kind === "이미지" && <div className="dim small">그림: {r.keyword} ({c.images.join(", ")}){r.textCard && <> · 정답을 가져온 글 카드 <code>{r.textCard}</code></>}</div>}

        <h3>나온 문항</h3>
        {c.sources.map((s, i) => <SourceView key={i} s={s} open={i < 2} />)}

        {c.siblings.length > 0 && <>
          <h3>같은 제시 키워드의 다른 카드</h3>
          <ul className="sib">{c.siblings.map((x) => (
            <li key={x.key} onClick={() => onGo?.(x.key)} className={onGo ? "link" : ""}>{x.cond} → {x.display} <StatusTag s={x.status} /></li>))}</ul>
        </>}
      </div>}
    </div>
  );
}

function SourceView({ s, open }: { s: Source & { q?: ExamQ }; open: boolean }) {
  const q = s.q;
  const head = <><code>{s.exam}-{s.no}</code> {s.place === "지문" ? `지문 ${s.line}줄` : s.place} · <span className={"tag " + s.side}>{s.side}</span> <span className="dim">{s.how} · {s.score}점</span></>;
  if (!q) return <div className="srcq">{head} <span className="dim">(원문 없음)</span></div>;
  const onPassage = s.place === "지문";
  const rows = q.timeline ?? q.options;
  return (
    <details className="srcq" open={open}>
      <summary>{head} <span className="small">{q.question}</span></summary>
      {q.passage.map((p, i) => <p key={i} className="passage">{p}</p>)}
      {q.statements && <ul className="small">{q.statements.map((t, i) => <li key={i}>{t}</li>)}</ul>}
      {q.passageAnalyze.length > 0 && <ul className="an">{q.passageAnalyze.map((l, i) => <li key={i} className={onPassage && s.line === i + 1 ? "hit" : ""}>{l}</li>)}</ul>}
      {q.timeline && <div className="dim small">선택지: {q.options.join(" ")} · 정답 {q.answer}</div>}
      <ol className="exopts">{rows.map((o, i) => (
        <li key={i} className={!onPassage && s.line === i + 1 ? "hit" : ""}>
          {q.optionImages[i] && !q.timeline ? <img src={img(q.optionImages[i]!)} alt={o} className="thumb" /> : null}
          <span>{o}</span>{!q.timeline && q.answer === i + 1 && <span className="tag 정답">정답</span>}{q.analyze[i] ? <div className="an1">{q.analyze[i]}</div> : null}
        </li>))}</ol>
    </details>
  );
}
