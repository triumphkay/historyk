// 검토 순서·우선순위 (HANDOFF H-5, PROJECT.md 3.2) — 서버(lib/cards.ts)와 화면이 같이 쓴다. node 모듈을 들이지 않는다.
import type { CardRow } from "./cards";

// 검토 사유를 걸러 보기 묶음으로 — 괄호·콜론 뒤를 뗀다 (생성기 보고서와 같은 방식)
// "연도 오답 부족 (3개)" → "연도 오답 부족", "손 지정 — 정답 바뀜: …" → "손 지정 — 정답 바뀜"
export const reasonKind = (r: string) => r.replace(/\s*\(.*|:.*/, "");

// 검토 순서의 띠. 우선순위는 DB review.priority — 1 K 가 직접 확인할 것 · 2 AI 가 채운 오답·모호한 기출.
// 3 은 검토 대상인데 우선순위가 없는 것 — 확인·수정한 정답은 다시 만든 DB 에서 사유와 우선순위가 지워진다 (판정이 있으면 검토 대상으로 친다)
export type Band = 1 | 2 | 3 | 4;
export const band = (r: Pick<CardRow, "priority" | "group">): Band => r.priority ?? (r.group < 3 ? 3 : 4);
export const BAND: Record<Band, string> = {
  1: "우선순위 1 — K 가 직접 확인할 것",
  2: "우선순위 2 — AI 가 채운 오답·모호한 기출",
  3: "검토 대상 — 우선순위 없음",
  4: "나머지 — 검토 사유 없음",
};
export const PRIO_TITLE = { 1: "K 가 직접 확인할 것 (오답 부족·상하위·질문 낱말과 다름·손 지정 정답 바뀜·K 점검)", 2: "AI 가 채운 오답·모호한 기출 (분류 풀·인접·상위 분류·연도 자동·기출 분류 다름)" } as const;

// 오답 출처 — AI 가 채운 것(분류 풀·인접·상위 분류·연도 자동)은 붉게, 기출·손 지정·K 보충·선사는 그대로, K 지정(검토에서 고친 것)은 파랗게.
// `기출 상위`(같은 문항에서 시험이 함께 낸 위 분류 이름, 11-17)는 기출과 상위 분류 사이 — 누렇게 (PROJECT.md 3.2)
export const AI_SOURCES = new Set(["분류", "인접", "상위 분류", "연도 자동"]);
export const MID_SOURCES = new Set(["기출 상위"]);
export const srcClass = (s: string) => (s === "K 지정" ? "k" : AI_SOURCES.has(s) ? "ai" : MID_SOURCES.has(s) ? "mid" : "exam");
export const SRC_TITLE: Record<string, string> = { ai: "AI 가 채운 오답", mid: "같은 문항에서 시험이 함께 낸 위 분류 이름 (AI 가 채움)" };
