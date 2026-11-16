import { writeDecision, startRebuild, type Decision } from "@/lib/cards";
export const dynamic = "force-dynamic";
// 판정 쓰기: { key, decision: {status, note?, options?, ...} | null, rebuild?: true }
const OK = new Set(["확인", "점검", "수정"]);
export async function POST(req: Request) {
  const b = await req.json();
  const d = b.decision as Decision | null;
  if (typeof b.key !== "string" || !b.key.includes("|")) return Response.json({ error: "key" }, { status: 400 });
  if (d && !OK.has(d.status)) return Response.json({ error: "status" }, { status: 400 });
  writeDecision(b.key, d);
  if (b.rebuild) startRebuild();
  return Response.json({ ok: true });
}
