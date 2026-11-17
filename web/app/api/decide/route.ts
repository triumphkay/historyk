import { writeDecision, startRebuild, type Decision } from "@/lib/cards";
export const dynamic = "force-dynamic";
// 판정 쓰기: { key, decision: {status, note?, options?, ...} | null, rebuild?: true }
// key 는 그 장의 판정 키(review_key) — 옛 키 `card_id|정답` 도 받지만 파일에는 review_key 로 쓴다 (HANDOFF H-6)
const OK = new Set(["확인", "점검", "수정"]);
export async function POST(req: Request) {
  const b = await req.json();
  const d = b.decision as Decision | null;
  if (typeof b.key !== "string" || !b.key.includes("|")) return Response.json({ error: "key" }, { status: 400 });
  if (d && !OK.has(d.status)) return Response.json({ error: "status" }, { status: 400 });
  const key = writeDecision(b.key, d);
  if (!key) return Response.json({ error: "카드 없음: " + b.key }, { status: 404 });
  if (b.rebuild) startRebuild();
  return Response.json({ ok: true, key });
}
