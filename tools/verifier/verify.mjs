#!/usr/bin/env node
import { readFile } from "node:fs/promises";
import { verify } from "../../web/lib/verify/closed.ts";

try {
  const evidence = JSON.parse(await readFile(process.argv[2], "utf8"));
  const result = await verify(evidence);
  console.log(JSON.stringify({ outcome: result.ok ? "Pass" : "Check failed", ...result }, null, 2));
  process.exitCode = result.ok ? 0 : 1;
} catch {
  console.error("Cannot read auction evidence. Run node tools/verifier/verify.mjs auction-log.json");
  process.exitCode = 2;
}
