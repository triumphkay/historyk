// 검토 순서·우선순위 (HANDOFF H-5, PROJECT.md 3.2) — 서버(lib/cards.ts)와 화면이 같이 쓴다. node 모듈을 들이지 않는다.
import type { CardRow } from "./cards";

// 검토 사유를 걸러 보기 묶음으로 — 괄호·콜론 뒤를 뗀다 (생성기 보고서와 같은 방식)
// "연도 오답 부족 (3개)" → "연도 오답 부족", "손 지정 — 정답 바뀜: …" → "손 지정 — 정답 바뀜"
export const reasonKind = (r: string) => r.replace(/\s*\(.*|:.*/, "");

// 검토 순서의 띠. 우선순위는 DB review.priority — 1 K 가 직접 확인할 것 · 2 AI 가 채운 오답·모호한 기출.
// 3 은 검토 대상인데 우선순위가 없는 것 — 확인·수정한 정답은 다시 만든 DB 에서 사유와 우선순위가 지워진다 (판정이 있으면 검토 대상으로 친다)
// 0 은 판정 뒤 카드가 바뀐 장(H-7) — K 가 이미 본 것이 달라졌으니 맨 앞에 (K 11-27)
export type Band = 0 | 1 | 2 | 3 | 4;
export const band = (r: Pick<CardRow, "priority" | "group" | "changed" | "focus">): Band => (r.changed?.length || r.focus ? 0 : r.priority ?? (r.group < 3 ? 3 : 4));
export const BAND: Record<Band, string> = {
  0: "다시 볼 것 — 판정 뒤 바뀐 것 · AI 가 규칙으로 고친 것",
  1: "우선순위 1 — K 가 직접 확인할 것",
  2: "우선순위 2 — AI 가 채운 오답·모호한 기출",
  3: "검토 대상 — 우선순위 없음",
  4: "나머지 — 검토 사유 없음",
};
export const PRIO_TITLE = { 1: "K 가 직접 확인할 것 (오답 부족·상하위·질문 낱말과 다름·손 지정 정답 바뀜·K 점검)", 2: "AI 가 채운 오답·모호한 기출 (분류 풀·인접·상위 분류·연도 자동·기출 분류 다름)" } as const;

// 교차 검증 순위 (HANDOFF H-8 4번, PROJECT.md 8장 36번) — DB crosscheck.rank. 다른 AI(astra)가 정답을 모르고 푼 것과 Claude 검토를 맞춘 것
export const CROSS_TITLE: Record<1 | 2 | 3, string> = {
  1: "교차 1 — astra 답이 정답과 다르거나 큰 문제(A)로 본 것",
  2: "교차 2 — 답은 같은데 astra 등급 B·확신 중간·낮음, 또는 astra·Claude 한쪽이라도 문제를 적은 것",
  3: "교차 3 — astra·Claude 모두 문제 없음 (후순위 빠른 확인)",
};
// 한 장씩 화면의 거르개: 기본(우선순위 순) · 교차 1 · 교차 2 · 후순위(교차 3 이고 판정 없는 장). 주소 ?x=1|2|3
export type CrossView = "" | "1" | "2" | "3";
export const XVIEW: Record<CrossView, string> = { "": "기본 순서", "1": "교차 1", "2": "교차 2", "3": "후순위" };

// 재검토 (H-8 1번): 점검을 메모 없이 버튼 하나로 — 무엇을 다시 볼지. 데이터 세션이 모아 고친다. 판정 파일에는 이 순서로 쓴다
export const RECHECK = ["질문", "오답"] as const;
export type Recheck = (typeof RECHECK)[number];
export const normRecheck = (xs: readonly string[] = []): Recheck[] => RECHECK.filter((x) => xs.includes(x));

// 오답 출처 — AI 가 채운 것(분류 풀·인접·상위 분류·연도 자동)은 붉게, 기출·손 지정·K 보충·선사는 그대로, K 지정(검토에서 고친 것)은 파랗게.
// `기출 상위`(같은 문항에서 시험이 함께 낸 위 분류 이름, 11-17)는 기출과 상위 분류 사이 — 누렇게 (PROJECT.md 3.2)
export const AI_SOURCES = new Set(["분류", "인접", "상위 분류", "연도 자동"]);
export const MID_SOURCES = new Set(["기출 상위"]);
export const srcClass = (s: string) => (s === "K 지정" ? "k" : AI_SOURCES.has(s) ? "ai" : MID_SOURCES.has(s) ? "mid" : "exam");
export const SRC_TITLE: Record<string, string> = { ai: "AI 가 채운 오답", mid: "같은 문항에서 시험이 함께 낸 위 분류 이름 (AI 가 채움)" };
