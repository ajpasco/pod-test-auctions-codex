role: qa
story: lotline-run2-baseline
provider: codex
model: gpt-6.2-sol
effort: high
sandbox: full
started: 2026-12-24T15:44:15Z
finished: 2026-12-24T15:49:03Z
exit: 0
tokens: input=1543671 cached=1466950 cache_write=0 output=12016
turns: 1
cost_usd: 0.42
verdict: pass
commits:
tests: passed=58 failed=0 command="checks/test"
screenshots: .pod/screenshots/lotline-run2-baseline/signed-out-1280.png .pod/screenshots/lotline-run2-baseline/signed-out-390.png .pod/screenshots/lotline-run2-baseline/admin-1280.png .pod/screenshots/lotline-run2-baseline/admin-390.png .pod/screenshots/lotline-run2-baseline/reader-1280.png .pod/screenshots/lotline-run2-baseline/reader-390.png .pod/screenshots/lotline-run2-baseline/upstream-unavailable-1280.png .pod/screenshots/lotline-run2-baseline/upstream-unavailable-390.png
---
On b19be36 in the supplied batch worktree, README setup installed locked dependencies, enabled hooks, migrated fresh PostgreSQL and seeded the sample admin and inbox. Chromium at 1280 and 390 confirmed signed-out, admin, reader and upstream-outage screens. Both origins refused signed-out and cross-owner reads. The product mockup has no baseline screen.

Regression passed 50 Python, four Node and four Chromium tests, including release and cleanup fixtures. Lint, types, dependency audits and both secret scans passed. Live probes confirmed matching SHAs, ten-second heartbeat updates, stale heartbeat rejection and database outage rejection. Live backup storage and mailbox delivery remain launch checks.

BUG-32
Severity: medium
Category: prd
Row: Refuse invalid production settings.
Set production SENTRY_ALERT_EMAIL to alerts@lots.123. Expected both settings modules to reject it. The API rejected it and the web accepted it.

BUG-35
Severity: medium
Category: prd
Row: Health, heartbeat and safe error logs.
Call the README development server's synthetic error route with a dummy token query value. Expected the process log to omit the value. The Next.js access log printed it.
