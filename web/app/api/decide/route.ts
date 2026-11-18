import { writeDecision, startRebuild, type Decision } from "@/lib/cards";
import { RECHECK } from "@/lib/review";
export const dynamic = "force-dynamic";
// 판정 쓰기: { key, decision: {status, note?, options?, recheck?, ...} | null, merge?: true, rebuild?: true }
// key 는 그 장의 판정 키(review_key) — 옛 키 `card_id|정답` 도 받지만 파일에는 review_key 로 쓴다 (HANDOFF H-6)
// merge: 지금 판정에 얹는다 — 한 장씩 화면의 확인·점검·재검토 (H-8, lib/cards.ts mergeDecision). 점검 모음은 고친 판정을 통째로 쓴다
// 돌려주는 것: { ok, key, decision } — decision 은 실제로 쓴 판정(얹은 결과, seen 포함). 지웠으면 null
const OK = new Set(["확인", "점검", "수정"]);
export async function POST(req: Request) {
  const b = await req.json();
  const d = b.decision as Decision | null;
  if (typeof b.key !== "string" || !b.key.includes("|")) return Response.json({ error: "key" }, { status: 400 });
  if (d && !OK.has(d.status)) return Response.json({ error: "status" }, { status: 400 });
  if (d?.recheck != null && (!Array.isArray(d.recheck) || d.recheck.some((x) => !(RECHECK as readonly string[]).includes(x))))
    return Response.json({ error: "recheck — " + RECHECK.join("·") + " 만" }, { status: 400 });
  const w = writeDecision(b.key, d, !!b.merge);
  if (!w) return Response.json({ error: "카드 없음: " + b.key }, { status: 404 });
  if (b.rebuild) startRebuild();
  return Response.json({ ok: true, ...w });
}
