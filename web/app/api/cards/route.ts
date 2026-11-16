import { getCards, getVersion } from "@/lib/cards";
export const dynamic = "force-dynamic";
export async function GET(req: Request) {
  if (new URL(req.url).searchParams.has("v")) return Response.json({ version: getVersion() });
  return Response.json(getCards());
}
