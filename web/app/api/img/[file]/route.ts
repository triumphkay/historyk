import fs from "node:fs";
import path from "node:path";
import { IMG } from "@/lib/cards";
export const dynamic = "force-dynamic";
// sources/images/ 의 그림 (파일 이름만 받는다)
export async function GET(_: Request, { params }: { params: Promise<{ file: string }> }) {
  const { file } = await params;
  if (!/^[\w.-]+\.(png|jpe?g|gif|webp)$/i.test(file)) return new Response("bad", { status: 400 });
  const p = path.join(IMG, file);
  if (!fs.existsSync(p)) return new Response("없음", { status: 404 });
  const t = file.endsWith(".png") ? "image/png" : file.endsWith(".gif") ? "image/gif" : file.endsWith(".webp") ? "image/webp" : "image/jpeg";
  return new Response(fs.readFileSync(p), { headers: { "content-type": t, "cache-control": "max-age=3600" } });
}
