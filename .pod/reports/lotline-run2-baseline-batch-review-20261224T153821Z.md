role: batch-review
story: lotline-run2-baseline
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-24T15:38:21Z
finished: 2026-12-24T15:43:11Z
exit: 0
tokens: input=2104868 cached=1929475 cache_write=0 output=9816
turns: 1
cost_usd: 2.57
verdict: pass
commits:
tests:
screenshots:
---
Static review of STR-0, the supplied batch diff, trusted requirements, stack rules, backlog and independent reports. Tests-first commit 8b140b2 preceded implementation. QA recorded 58 passing tests. This review ran no tests.

The prior backup credential, replacement-worker readiness, production startup, upstream logging and artifact identity blockers are resolved. Owner filtering and session revocation remain intact. No open bug requires a higher rating. BUG-33’s requested assertions are present at api/tests/test_baseline.py:148–171.

No critical or high fix finding or invalid locked-test change remains. The following integration and coverage gaps belong in the backlog.

## Locked-test rulings

test-change: a57448d valid Explicit trigger installation preserves both mutation refusals without requiring superuser-only PostgreSQL event triggers.

test-change: 86a3f31 valid Adds regression coverage without removing or bypassing existing assertions.

test-change: a1eb441 valid Adds deployment, CSRF, setup, email and outage coverage while preserving existing checks.

test-change: da847b8 valid Adds artifact identity and standalone alert transport assertions without weakening earlier coverage.

## Findings

fix — STR-0, STR-1 — api/tests/test_baseline.py:289. The fixture creates permanent log_entries and admin_actions tables after migrations. STR-1 will already have created both, causing duplicate-table errors. Isolate the fixture schema and independently verify the migrated triggers when STR-1 lands. Current baseline CI remains unaffected.
Likely: 99%
Severity: medium
Category: test

fix — STR-0 — web/e2e/baseline.spec.ts:29. The browser assertion searches for the configuration variable’s name while test mode leaves its value undefined. A serialized production alert address would escape this check. Assert absence of a synthetic configured value from browser payloads.
Likely: 100%
Severity: medium
Category: test

fix — STR-0 — api/tests/test_baseline.py:220. Direct heartbeat insertion and manual aging verify freshness but leave the worker’s recurring ten-second schedule untested. Assert a second heartbeat from the running worker.
Likely: 100%
Severity: medium
Category: test

fix — STR-0, STR-8, STR-11 — web/proxy.ts:9. The same-origin default CSP excludes the separate API WebSocket and private R2 upload origins specified in docs/spec.md:136–141. Include the required connection origins and browser coverage when those features land.
Likely: 99%
Severity: medium
Category: prd

fix — STR-0, STR-1 — api/app/generate_client.py:52–60. Client generation rejects request bodies and non-path parameters. STR-1 requires feature contract registration, but its file list omits the generator. Include generator support and contract tests in that work.
Likely: 99%
Severity: medium
Category: prd

## Previously tracked findings

fix — STR-0, BUG-32 — web/lib/env.ts:15. Numeric top-level domains still pass web alert-address validation. QA confirmed the mismatch.
Severity: medium
Category: prd

fix — STR-0, BUG-34 — api/tests/test_root_commands.py:174. The setup fixture substitutes Alembic and cannot establish the resulting database revision.
Severity: medium
Category: test

fix — STR-0, BUG-35 — web/next.config.ts:6. QA confirmed development request logging retains synthetic query values.
Severity: medium
Category: prd

fix — STR-0, STR-1, BUG-36 — web/app/api/[...path]/route.ts:3. Forwarding supports only GET and POST. Other planned methods can fail before reaching FastAPI.
Severity: medium
Category: prd

## Founder findings

founder — STR-0 — checks/test:2. Replaces the placeholder with the full regression, isolation, teardown and outage checks.
Severity: medium
Category: prd

founder — STR-0 — checks/lint:2. Introduces stack lint, dependency audits and repository rule enforcement.
Severity: medium
Category: prd

founder — STR-0 — checks/types:2. Introduces strict type checking and generated-client drift detection.
Severity: medium
Category: prd

founder — STR-0 — .github/dependabot.yml:1. Adds weekly npm and uv dependency updates.
Severity: low
Category: prd

founder — STR-0 — rules/fastapi.md:1. Establishes backend architecture, database and CI enforcement rules.
Severity: medium
Category: prd

founder — STR-0 — rules/nextjs.md:1. Establishes frontend architecture, generated-client and CI enforcement rules.
Severity: medium
Category: prd

founder — STR-0 — release.config:1–6. Adds migration-triggered backup and release verification commands. Deployment remains disabled.
Severity: medium
Category: prd

founder — STR-0 — docs/spec.md:4. Establishes GitHub as the full regression location, consistent with the recorded founder decision.
Severity: medium
Category: prd

## Findings set aside

set aside — STR-0 — web/lib/alert-probe.ts:9. The suspected module interoperability failure did not reproduce on either documented Node version. The standalone transport regression confirms capture and flush.
Likely: 10%
Severity: high
Category: deploy

set aside — STR-0 — web/instrumentation.ts:1 and web/proxy.ts:1. Both files fall outside the story’s explicit file list. Next.js discovers monitoring and request CSP through these framework entry points, justifying their inclusion.
Severity: low
Category: prd

Live mailbox delivery and production storage verification remain launch checks.
