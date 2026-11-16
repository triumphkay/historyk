import { rebuild, startRebuild } from "@/lib/cards";
export const dynamic = "force-dynamic";
export async function GET() { return Response.json(rebuild); }
export async function POST() { startRebuild(); return Response.json(rebuild); }
