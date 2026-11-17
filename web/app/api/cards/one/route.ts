import { getCard } from "@/lib/cards";
export const dynamic = "force-dynamic";
// 검토 한 장: /api/cards/one?k=<review_key> (옛 키 card_id|정답 도 받는다). 정답마다 한 장, 복수 정답 카드는 카드 한 장
export async function GET(req: Request) {
  const k = new URL(req.url).searchParams.get("k") ?? "";
  const c = getCard(k);
  return c ? Response.json(c) : Response.json({ error: "카드 없음" }, { status: 404 });
}
