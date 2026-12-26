import { execFileSync } from "node:child_process";

// Keep these four sales out of the live catalog bidders’ per-minute limits.
export const orderBuyer = "order-winner";

export function closedOrderLot() {
  function run(...args: string[]) {
    return execFileSync(".venv/bin/python", args, { cwd: "../api", encoding: "utf8" }).trim();
  }

  const lot = run("-c", `
import asyncio, sys
from app.db.engine import create_database
from app.fixtures.closing import seed
from app.settings import Settings

async def sale():
    settings = Settings.load()
    settings.require_local()
    database = create_database(settings)
    try:
        print(await seed(settings, database, bidders=("order-runner", sys.argv[1])))
    finally:
        await database.dispose()

asyncio.run(sale())
`, orderBuyer);
  run("-m", "app.fixtures.closing", "cutoff", lot);
  return lot;
}
