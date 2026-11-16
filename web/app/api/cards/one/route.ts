import { getCard } from "@/lib/cards";
export const dynamic = "force-dynamic";
// 카드 한 장 (정답 단위): /api/cards/one?k=<card_id|정답>
export async function GET(req: Request) {
  const k = new URL(req.url).searchParams.get("k") ?? "";
  const c = getCard(k);
  return c ? Response.json(c) : Response.json({ error: "카드 없음" }, { status: 404 });
}
