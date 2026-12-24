import { execFile } from "node:child_process";
import { promisify } from "node:util";

export default async function verifyDatabase() {
  await promisify(execFile)(".venv/bin/python", ["-m", "app.db.isolation"], { cwd: "../api" });
}
