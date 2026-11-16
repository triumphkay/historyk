"use client";
// 카드 한 장 (G-2 "화면" 2): 앞면 · 질문 · 정답 · 오답 · 연도 문제 · 나온 문항 원문 · 같은 제시 키워드의 다른 카드
import type { CardDetail, ExamQ, Source } from "@/lib/cards";

const img = (f: string) => `/api/img/${encodeURIComponent(f)}`;

export function StatusTag({ s }: { s: string }) { return <span className={"tag st-" + s}>{s}</span>; }

export default function CardView({ c, onGo }: { c: CardDetail; onGo?: (key: string) => void }) {
  const r = c.row;
  return (
    <div className="card">
      <div className="meta">
        <span className="tag">{r.form}</span><span className="tag">{r.cond}</span>
        {r.category && <span className="dim">{r.category}</span>}
        {r.excluded && <span className="tag warn">학습 제외: {r.excluded}</span>}
        {r.noQuiz && <span className="tag warn">출제 안 함: {r.noQuiz}</span>}
        {!r.asked && <span className="tag warn" title="양쪽 당사자 카드의 적게 나온 쪽 (D-11)">문제로 안 냄</span>}
        <span className="dim">{r.examCount}회차 · 중요도 {r.importance}</span>
        <code className="dim">{r.id}</code>
      </div>
      {r.reasons.length > 0 && <div className="reasons">{r.reasons.map((w, i) => <span key={i} className="tag reason">{w}</span>)}</div>}

      <section className="front">
        {r.kind === "이미지" ? (
          <div className="imgs">{c.images.map((f) => <img key={f} src={img(f)} alt={r.keyword} />)}
            <div className="dim small">그림: {r.keyword}{r.textCard && <> · 정답을 가져온 글 카드 <code>{r.textCard}</code></>}</div></div>
        ) : (
          <>
            <div className="fa">{r.frontA}</div>
            {c.frontB.length > 0 && <ul className="fb">{c.frontB.map((t, i) => <li key={i}>{t}</li>)}</ul>}
          </>
        )}
      </section>

      <section className="qa">
        <div className="q">{r.question ?? <span className="dim">(질문 없음)</span>} {r.questionSource && <span className="src">{r.questionSource}</span>}</div>
        <div className="ans">→ <b>{r.display}</b>
          {c.accept.filter((a) => a !== r.display).length > 0 && <span className="dim small"> · 정답으로 받는 값: {c.accept.join(", ")}</span>}</div>
      </section>

      <section>
        <h3>오답 <span className="dim small">앞 4개가 기본</span></h3>
        <ol className="opts">{c.options.map((o, i) => (
          <li key={i} className={i < 4 ? "" : "spare"}>{o.display} <span className={"src s-" + o.source.replace(/\s/g, "")}>{o.source}</span></li>))}
          {c.options.length === 0 && <li className="dim">(오답 없음)</li>}
        </ol>
      </section>

      {c.year && (
        <section>
          <h3>연도 문제</h3>
          <div className="q">{c.year.question} → <b>{c.year.display}</b></div>
          <ol className="opts">{c.yearOptions.map((o, i) => <li key={i} className={i < 4 ? "" : "spare"}>{o.display} <span className="src">{o.source}</span></li>)}</ol>
        </section>
      )}

      <section>
        <h3>나온 문항 <span className="dim small">{c.sources.length}자리</span></h3>
        {c.sources.map((s, i) => <SourceView key={i} s={s} open={i < 2} />)}
      </section>

      {c.siblings.length > 0 && (
        <section>
          <h3>같은 제시 키워드의 다른 카드</h3>
          <ul className="sib">{c.siblings.map((x) => (
            <li key={x.key} onClick={() => onGo?.(x.key)} className={onGo ? "link" : ""}>{x.cond} → {x.display} <StatusTag s={x.status} /></li>))}</ul>
        </section>
      )}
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
        <li key={i} className={(!onPassage && s.line === i + 1 ? "hit " : "") + (!q.timeline && q.answer === i + 1 ? "right" : "")}>
          {q.optionImages[i] && !q.timeline ? <img src={img(q.optionImages[i]!)} alt={o} className="thumb" /> : null}
          <span>{o}</span>{!q.timeline && q.answer === i + 1 && <span className="tag 정답">정답</span>}{q.analyze[i] ? <div className="an1">{q.analyze[i]}</div> : null}
        </li>))}</ol>
    </details>
  );
}
