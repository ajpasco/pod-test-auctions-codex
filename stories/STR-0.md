# STR-0: Establish the production baseline
Requirements: REQ-12, REQ-13, REQ-14
Visible: no
Product: no
Files: README.md docs/runbooks/launch.md docs/runbooks/operations.md .env.example .gitignore .github/dependabot.yml compose.yaml bin/setup bin/rules bin/backup bin/deployed-commit bin/live-check checks/test checks/lint checks/types api/pyproject.toml api/uv.lock api/alembic.ini api/alembic/env.py api/alembic/script.py.mako api/alembic/versions/0000_baseline.py api/app/** api/tests/** web/package.json web/package-lock.json web/tsconfig.json web/next.config.ts web/eslint.config.mjs web/playwright.config.ts web/app/** web/components/** web/lib/** web/e2e/baseline.spec.ts tests/vectors/baseline.test.mjs tools/verifier/baseline.test.mjs

## What

- A developer can clone Lotline, install hooks and locked tooling with `bin/setup`, and start isolated PostgreSQL, Next.js, FastAPI and the worker. The README covers purpose, audience, prerequisites, environment names, sample data, startup, checks, founder-managed release, rollback and runbooks.
- Provide a typed owner-scoped read through both apps and PostgreSQL as the worked example. Both apps expose `/healthz` and `/version`. API readiness checks PostgreSQL and reports worker heartbeat age. JSON error logging and Sentry omit sensitive data.
- Local sample seeding creates a development admin from `ADMIN_EMAIL`. Local sent-message inspection is available. Document separate initial production admin setup. Keep production values out of the repository and validate founder-only settings at startup, including the alert address and test-only Stripe settings.
- Use Node.js LTS, Next.js 16.5 with the December fix, npm, TypeScript, Python 3.14, uv and FastAPI 0.168. Give each worktree separate ports, Docker project and database, leaving 54329 and 25000–26999 reserved.
- Require `checks/test`, `checks/lint`, `checks/types` and the existing kit secret scan in GitHub CI. Each check prepares its own tools. Document portable release migration, private R2 backup, rolling handoff, restore, health, alert delivery and version commands.

## Out of scope

Feature data and stubs belong to STR-1. The founder manages deployment. Hosting, deploy previews, production provisioning and external provider calls are outside this story.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Fresh clone and local developer tools | works | Hooks are active, locked dependencies install, the database migrates, sample admin loads and local sent messages are readable. |
| Full regression from the repository root | works | `checks/test` runs an Alembic upgrade/downgrade/upgrade, pytest contracts, Node vectors, web build and Chromium E2E with both apps and worker. Cleanup runs even on failure. |
| Lint, types and security | works | Ruff rules S/B/ASYNC/DTZ and format, mypy strict, pip-audit, Next ESLint, npm audit at high severity, tsc strict, deterministic OpenAPI generation, `bin/rules`, headers, cookies, CSRF, permissions and the existing Gitleaks/kit scan enforce the baseline. |
| Signed-out or different account reads example | fails properly | Protected data is refused and no other owner’s data is returned. |
| Missing, blank or invalid production settings, unhealthy dependencies or local-only command in production | fails properly | Startup or readiness fails safely as applicable. Sample seeding, load fixtures and mail inspection refuse production. |
| Founder switches Full tests on to this computer | edge | Only with `GITHUB_ACTIONS=true` and that exact setting, skip Chromium and print the approved notice. The current GitHub setting runs everything. |
| Release fixtures | edge | Backup must confirm private storage, mismatched `/version` SHAs fail, and live-check requires both health endpoints and verifies the newest closed log when present. |
| Health, heartbeat and safe error logs | works | Both apps report health and a common built SHA. Unavailable PostgreSQL fails API readiness. A worker heartbeat every 10 seconds is reported stale after 30 seconds. Synthetic web, API and worker errors record safe request metadata and omit emails, tokens, private bid values and query data. |
| Refuse invalid production settings | fails properly | Both settings modules reject a missing, blank, placeholder or malformed SENTRY_ALERT_EMAIL. Reject live Stripe credentials and keep server-only settings out of browser payloads. |
| README fresh-clone and operator walkthrough | works | A new developer can identify purpose, audience, prerequisites and variable names, load isolated sample data, start all processes and run checks. The operator can find backup, release, rollback, initial-admin and five-minute alert procedures. |

## Notes

Needs none.

Apply [the chosen baseline](../docs/spec.md#baseline-for-story-0) in full. Use one `PLAYWRIGHT_BROWSER` setting in `web/lib/env.ts`, default Chromium, read by the Playwright config in local QA and CI. Read `Full tests on:` on every test invocation. The exact skip notice is “Slow tests skipped on GitHub; they run on this computer before each merge.” Run `uv run alembic upgrade head`, `uv run alembic downgrade base` and another upgrade, then `uv run pytest` in `api/`. Run `node --test "tools/verifier/**/*.test.mjs" "tests/vectors/**/*.test.mjs"` and `npm --prefix web run test:e2e` from the root. `checks/lint` runs the commands in the spec and `bin/rules` enumerates with `git ls-files --cached --others --exclude-standard`. Inspect `web/next.config.ts` manually for environment reads. Keep kit workflows and the existing `release.config` intact. `release.deploy=no` leaves the version and live-check commands inactive in the release launcher. The operator runbook specifies alerts from web, API and worker to `SENTRY_ALERT_EMAIL` within five minutes. The coordinator’s separate GitHub CI proof and the founder’s build approval gate all implementation.

### Founder’s STR-0 release verification decision

Orca decision `msg_fd85171d26f6`. One bounded correction with the current stock author and a fresh independent review. The prior upstream logging and replacement-worker readiness outcomes are accepted on the reported evidence. Retain their assertions. The two release findings are in the approved baseline.

- Prove both findings locally before altering implementation. Run the exact documented web alert command under the supported Node version using a local transport and verify capture and flush. Verify that the API reports the built revision even when the runtime value differs, and that the combined version check rejects mismatched artifacts.
- Record before and after outcomes. Give a nonreproducing static finding and the observed evidence to independent review for disposition.
- Exercise the existing release checklist together. Keep tests first and locked, use isolated fixtures, and keep prior approvals and BUG-32–36 tracking intact. No live delivery, deployment, external service, settings, kit, model or scope changes.
