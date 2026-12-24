import { buildSha } from "../../lib/env";

export function GET() {
  return Response.json({ sha: buildSha() }, { headers: { "Cache-Control": "no-store" } });
}
