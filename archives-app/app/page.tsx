'use client';

import { Fragment, useEffect, useMemo, useState } from 'react';

type Problem = {
  id: string;
  session: string;
  number: number;
  form: string;
  question: string;
  type: string;
  timeline: string[];
  statements: string[];
  passage: string[];
  passageEmphasize: string[];
  passageAnalyze: string[];
  passageResult: string[];
  options: string[];
  analyze: string[];
  optionEmphasize: string[];
  optionAnalyze: string[];
  optionResult: string[];
  answer: number;
  actualAnswer: string[];
};

const CIRCLED_NUMBERS = ['①', '②', '③', '④', '⑤'];

function escapeRegExp(value: string): string {
  return value.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

function buildHighlightTerms(rawTerms: string[]): string[] {
  const parts = rawTerms
    .flatMap((term) => [term, ...term.split(/[,\u00b7/]/g)])
    .map((term) => term.trim())
    .filter((term) => term.length >= 1);

  return Array.from(new Set(parts)).sort((a, b) => b.length - a.length);
}

function renderHighlightedText(
  text: string,
  rawTerms: string[],
  enabled: boolean,
  firstOnly = false,
  sharedSeen?: Set<string>,
) {
  if (!enabled) return text;
  const terms = buildHighlightTerms(rawTerms).filter((term) => text.includes(term));
  if (terms.length === 0) return text;

  const pattern = new RegExp(`(${terms.map(escapeRegExp).join('|')})`, 'g');
  const seen = sharedSeen ?? new Set<string>();
  const pieces = text.split(pattern);

  return pieces.map((piece, index) => {
    const shouldHighlight = terms.includes(piece) && (!firstOnly || !seen.has(piece));
    if (shouldHighlight) {
      seen.add(piece);
      return (
        <mark
          key={`${piece}-${index}`}
          className="inline-block rounded bg-amber-200 py-0.5 leading-none"
        >
          {piece}
        </mark>
      );
    }

    return <Fragment key={`${piece}-${index}`}>{piece}</Fragment>;
  });
}

function getDisplayKeywords(values: string[]): string[] {
  return Array.from(
    new Set(
      values
        .flatMap((value) => value.split(","))
        .map((value) => value.trim().replace(/:[^:]+$/, ""))
        .filter((value) => value.length > 0),
    ),
  );
}

export default function Home() {
  const [problems, setProblems] = useState<Problem[]>([]);
  const [selectedSession, setSelectedSession] = useState('57');
  const [index, setIndex] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/problems')
      .then((res) => res.json())
      .then((data) => {
        setProblems(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => {
        setProblems([]);
        setLoading(false);
      });
  }, []);

  const sessions = useMemo(
    () =>
      Array.from(new Set(problems.map((problem) => problem.session))).sort(
        (a, b) => Number(a) - Number(b),
      ),
    [problems],
  );

  const sessionProblems = useMemo(
    () => problems.filter((problem) => problem.session === selectedSession),
    [problems, selectedSession],
  );

  const problem = sessionProblems[index];

  const resetAnswerState = () => {
    setPicked(null);
    setSubmitted(false);
  };

  if (loading) {
    return <main className="min-h-screen p-8">Loading...</main>;
  }

  if (!problem) {
    return <main className="min-h-screen p-8">문제를 찾을 수 없습니다.</main>;
  }

  const hasAnswer = problem.answer !== 0;
  const isCorrect = submitted && hasAnswer && picked === problem.answer;
  const passageSeen = new Set<string>();

  return (
    <main className="min-h-screen bg-stone-100 text-stone-900">
      <div className="mx-auto max-w-4xl p-6 md:p-10">
        <div className="mb-6 flex items-center justify-between rounded-2xl border border-stone-300 bg-white p-5 shadow-sm">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => {
                setIndex((value) => Math.max(0, value - 1));
                resetAnswerState();
              }}
              disabled={index === 0}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 disabled:cursor-not-allowed disabled:opacity-40"
            >
              이전
            </button>

            <button
              type="button"
              onClick={() => {
                setIndex((value) => Math.min(sessionProblems.length - 1, value + 1));
                resetAnswerState();
              }}
              disabled={index >= sessionProblems.length - 1}
              className="rounded-lg border border-stone-300 bg-white px-3 py-2 disabled:cursor-not-allowed disabled:opacity-40"
            >
              다음
            </button>
          </div>

          <select
            className="rounded-lg border border-stone-300 bg-white px-3 py-2"
            value={selectedSession}
            onChange={(e) => {
              setSelectedSession(e.target.value);
              setIndex(0);
              resetAnswerState();
            }}
          >
            {sessions.map((session) => (
              <option key={session} value={session}>
                {session}회
              </option>
            ))}
          </select>
        </div>

        <section className="rounded-2xl border border-stone-300 bg-white p-6 shadow-sm">
          <h2 className="mb-6 text-xl font-semibold leading-8">
            {problem.number}. {problem.question}
          </h2>

          <div className="mb-8 rounded-xl bg-stone-50 p-5">
            <div className="space-y-5">
              {problem.passage.map((line, lineIndex) => {
                const analyzeKeywords = getDisplayKeywords(
                  problem.passageAnalyze[lineIndex]
                    ? [problem.passageAnalyze[lineIndex]]
                    : [],
                );
                const resultText = (problem.passageResult[lineIndex] || "").trim();

                return (
                  <div key={`${problem.id}-passage-block-${lineIndex}`} className="space-y-3">
                    <div className="space-y-1 leading-6">
                      {line.split("\n").map((segment, segmentIndex) => (
                        <p key={`${problem.id}-p-${lineIndex}-${segmentIndex}`}>
                          {renderHighlightedText(
                            segment,
                            problem.passageEmphasize[lineIndex]
                              ? [problem.passageEmphasize[lineIndex]]
                              : [],
                            true,
                            true,
                            passageSeen,
                          )}
                        </p>
                      ))}
                    </div>

                    {(analyzeKeywords.length > 0 || resultText) && (
                      <div className="flex flex-wrap gap-2">
                        {analyzeKeywords.map((keyword, keywordIndex) => (
                          <span
                            key={`${problem.id}-pk-${lineIndex}-${keywordIndex}`}
                            className="rounded-md bg-amber-100 px-2 py-1 text-sm text-stone-700"
                          >
                            {keyword}
                          </span>
                        ))}
                        {analyzeKeywords.length > 0 && resultText && (
                          <span
                            aria-hidden="true"
                            className="flex items-center px-1 text-sm text-stone-400"
                          >
                            →
                          </span>
                        )}
                        {resultText && (
                          <span
                            className="rounded-md bg-sky-100 px-2 py-1 text-sm text-sky-800"
                          >
                            {resultText}
                          </span>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {problem.form === "보기형식" && problem.statements.length > 0 && (
            <div className="mb-8 rounded-xl bg-stone-50 p-5">
              <div className="space-y-2">
                {problem.statements.map((statement, statementIndex) => {
                  const analyzeKeywords = getDisplayKeywords(
                    problem.optionAnalyze[statementIndex]
                      ? [problem.optionAnalyze[statementIndex]]
                      : [],
                  );
                  const resultText = (problem.optionResult[statementIndex] || "").trim();

                  return (
                    <div
                      key={`${problem.id}-statement-${statementIndex}`}
                      className="rounded-md bg-white px-3 py-2 text-sm text-stone-700"
                    >
                      <div className="leading-6">
                        {renderHighlightedText(
                          statement,
                          problem.optionEmphasize[statementIndex]
                            ? [problem.optionEmphasize[statementIndex]]
                            : [],
                          true,
                        )}
                      </div>
                      {(analyzeKeywords.length > 0 || resultText) && (
                        <div className="mt-1 flex flex-wrap items-center gap-1.5">
                          {analyzeKeywords.map((keyword, keywordIndex) => (
                            <span
                              key={`${problem.id}-sk-${statementIndex}-${keywordIndex}`}
                              className="rounded-md bg-amber-100 px-1.5 py-0.5 text-xs text-stone-700"
                            >
                              {keyword}
                            </span>
                          ))}
                          {analyzeKeywords.length > 0 && resultText && (
                            <span
                              aria-hidden="true"
                              className="flex items-center px-1 text-xs text-stone-400"
                            >
                              →
                            </span>
                          )}
                          {resultText && (
                            <span className="rounded-md bg-sky-100 px-1.5 py-0.5 text-xs text-sky-800">
                              {resultText}
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {problem.form === "연표형식" && problem.timeline.length > 0 && (
            <div className="mb-8 rounded-xl bg-stone-50 p-5">
              <div className="space-y-0">
                {problem.timeline.map((item, itemIndex) => {
                  const analyzeKeywords = getDisplayKeywords(
                    problem.optionAnalyze[itemIndex]
                      ? [problem.optionAnalyze[itemIndex]]
                      : [],
                  );
                  const resultText = (problem.optionResult[itemIndex] || "").trim();

                  return (
                    <div
                      key={`${problem.id}-timeline-${itemIndex}`}
                      className="rounded-none bg-white px-2.5 py-1 text-sm text-stone-700"
                    >
                      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                        <div className="leading-6">{item}</div>
                        {(analyzeKeywords.length > 0 || resultText) && (
                          <div className="flex flex-wrap items-center gap-1.5">
                            {analyzeKeywords.map((keyword, keywordIndex) => (
                              <span
                                key={`${problem.id}-tk-${itemIndex}-${keywordIndex}`}
                                className="rounded-md bg-amber-100 px-1.5 py-0.5 text-xs text-stone-700"
                              >
                                {keyword}
                              </span>
                            ))}
                            {analyzeKeywords.length > 0 && resultText && (
                              <span
                                aria-hidden="true"
                                className="flex items-center px-1 text-xs text-stone-400"
                              >
                                →
                              </span>
                            )}
                            {resultText && (
                              <span className="rounded-md bg-sky-100 px-1.5 py-0.5 text-xs text-sky-800">
                                {resultText}
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <div
            className={
              problem.form === "연표형식" || problem.form === "보기형식"
                ? "flex flex-wrap gap-x-4 gap-y-1"
                : "space-y-1"
            }
          >
            {problem.options.map((option, optionIndex) => {
              const number = optionIndex + 1;
              const active = picked === number;
              const showCorrect = submitted && hasAnswer && number === problem.answer;
              const showWrong = submitted && active && (!hasAnswer || number !== problem.answer);

              return (
                <button
                  key={`${problem.id}-o-${optionIndex}`}
                  type="button"
                  onClick={() => setPicked(number)}
                  className={[
                    problem.form === "연표형식" || problem.form === "보기형식"
                      ? 'flex items-start gap-1 rounded-lg px-0.5 py-1 text-left transition-colors'
                      : 'flex w-full items-start gap-1 rounded-lg px-0.5 py-1 text-left transition-colors',
                    showCorrect
                      ? 'bg-emerald-50'
                      : showWrong
                        ? 'bg-rose-50'
                        : active
                          ? 'bg-blue-50'
                          : 'bg-transparent hover:bg-stone-50',
                  ].join(' ')}
                >
                  <div className="pt-0.5 text-base font-semibold text-stone-600">
                    {CIRCLED_NUMBERS[optionIndex] ?? `${number}.`}
                  </div>
                  <div className="leading-7">
                    {renderHighlightedText(
                      option,
                      problem.optionEmphasize[optionIndex]
                        ? [problem.optionEmphasize[optionIndex]]
                        : [],
                      true,
                    )}

                    {problem.form !== "연표형식" &&
                      problem.form !== "보기형식" &&
                      ((problem.optionAnalyze[optionIndex] || "").trim().length > 0 ||
                        (problem.optionResult[optionIndex] || "").trim().length > 0) && (
                      <div className="mt-1 flex flex-wrap items-center gap-2">
                        {getDisplayKeywords(
                          problem.optionAnalyze[optionIndex]
                            ? [problem.optionAnalyze[optionIndex]]
                            : [],
                        ).map((keyword, keywordIndex) => (
                          <span
                            key={`${problem.id}-ok-${optionIndex}-${keywordIndex}`}
                            className="rounded-md bg-amber-100 px-2 py-1 text-xs text-stone-700"
                          >
                            {keyword}
                          </span>
                        ))}
                        {(problem.optionAnalyze[optionIndex] || "").trim().length > 0 &&
                          (problem.optionResult[optionIndex] || "").trim().length > 0 && (
                            <span
                              aria-hidden="true"
                              className="flex items-center px-1 text-xs text-stone-400"
                            >
                              →
                            </span>
                          )}
                        {((problem.optionResult[optionIndex] || "").trim().length > 0
                          ? [problem.optionResult[optionIndex]]
                          : []
                        ).map((result, resultIndex) => (
                          <span
                            key={`${problem.id}-or-${optionIndex}-${resultIndex}`}
                            className="rounded-md bg-sky-100 px-2 py-1 text-xs text-sky-800"
                          >
                            {result}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => setSubmitted(true)}
              disabled={picked === null}
              className="rounded-lg bg-stone-900 px-4 py-2 text-white disabled:cursor-not-allowed disabled:opacity-40"
            >
              정답 확인
            </button>

          </div>

          {submitted && (
            <div
              className={[
                'mt-6 rounded-xl border px-4 py-4',
                isCorrect
                  ? 'border-emerald-400 bg-emerald-50 text-emerald-900'
                  : 'border-rose-400 bg-rose-50 text-rose-900',
              ].join(' ')}
            >
              <div className="font-semibold">
                {hasAnswer
                  ? isCorrect
                    ? '정답입니다.'
                    : `오답입니다. 정답은 ${problem.answer}번입니다.`
                  : '정답 번호가 지정되지 않은 문제입니다.'}
              </div>
              <div className="mt-2 text-sm text-stone-700">
                선택한 보기: {picked ?? '-'}번
              </div>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
