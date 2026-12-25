# Lotline launch

The founder supplies deployment credentials and operates separate staging and production environments. Install Node.js LTS with npm, Python 3.14 with uv, and the matching PostgreSQL client tools. Set `APP_ENV=production` for both apps, the worker and production backups. Startup requires an explicit environment. Inject values from the environment’s secret store using [.env.example](../../.env.example) as the variable inventory. Give `APP_HOST` and `API_HOST` their canonical HTTPS origins. Use test-mode Stripe keys and the test endpoint’s webhook secret. Generate distinct random 32-byte hex values for `CSRF_SECRET` and `SEAL_KEY` in each environment. Keep `SENTRY_ALERT_EMAIL` and service credentials within the server environment.

## Initial administrator

Set `ADMIN_EMAIL` to the founder-approved, individually controlled mailbox for initial admin enrollment. Use the account enrollment and email confirmation flow when it ships. Keep this as a launch gate until the operator can confirm that this account has administrator access through that flow. The repository seed and local session commands refuse production.

## Release handoff

1. Check out the approved commit and export its full SHA as `BUILD_SHA`. Install dependencies with `(cd api && uv sync --locked --no-dev)` and `npm --prefix web ci`. Stamp the Python release with `(cd api && uv run --locked --no-dev python -m app.build_info)` and build the web release in the target environment with `npm --prefix web run build`. Package the generated `api/app/_built_revision.txt` with the candidate API and worker code. Keep it with that artifact through rollout and rollback. Generate a fresh deployment ID with `(cd api && uv run --locked python -c 'from secrets import token_urlsafe; print(token_urlsafe(16))')`. Set the same `WORKER_DEPLOYMENT_ID` in the candidate API and worker environments and for production Python operator commands. Generate a new ID on every rollout, including a redeploy of the same commit or a rollback that starts replacement processes.
2. Run `bin/backup` and record the confirmed private object key. Before exposing the new processes, run `(cd api && uv run --locked alembic upgrade head)` once using the migration role. Apply additive changes first so both releases can use the database during the handoff.
3. Start replacement web, API and worker processes with `npm --prefix web run start`, `(cd api && uv run --locked uvicorn app.main:app --host 0.0.0.0 --no-access-log)` and `(cd api && uv run --locked python -m app.worker)`. Choose bind addresses and ports in your deployment service. Route internal API traffic to the intended application origin and let the worker write a heartbeat.
4. While old processes are still available, direct `bin/deployed-commit` and `bin/live-check` to the candidate web and API instances. Confirm the reported SHA equals the candidate `BUILD_SHA` and both health routes pass. API readiness requires a recent worker heartbeat that matches both the candidate SHA and deployment ID. Keep both generations schema-compatible. Shift requests to healthy new instances, allow clients to catch up and drain old connections before stopping those instances.
5. Record the backup key, migrated revision, common SHA, smoke-check results and Sentry delivery times. Use the [operations runbook](operations.md) for restore or rollback. The configured release launcher does not operate the host.

## Error alert delivery

Configure Sentry issue alerts for the web, API and worker tags. Route each alert to `SENTRY_ALERT_EMAIL` and confirm the monitored mailbox’s notification preferences. Use staging before launch and repeat after routing changes. Run each command with the configuration, dependencies and built SHA for the current release.

```sh
node --experimental-strip-types web/lib/alert-probe.ts
(cd api && uv run --locked python -m app.monitoring api)
(cd api && uv run --locked python -m app.monitoring worker)
```

Confirm one tagged synthetic error from each service arrives at that address within five minutes. Record trigger time, arrival time, service and release. Hold rollout if delivery fails. Re-enable Sentry’s rule for the synthetic issue or resolve that issue before a repeat that depends on a new-issue trigger.

## Launch evidence

Follow the [proof matrix](../proofs/README.md) and [founder checklist](../proofs/founder.md). Keep staging and production databases, keys, buckets, mail routes and payment endpoints separate. Before starting the production web process, run `node --experimental-strip-types load/preflight.mjs` with its environment. Stop on any error, including an invalid R2 upload origin. Verify the configured synthetic alert address is absent from rendered HTML, scripts and response bodies. Keep all operational destinations out of public records.

Record an outcome for each proof and retain each failure. A 503 on a bid submission requires an immediate founder decision. Record session setup failures separately. Require a green candidate CI run, zero high scan findings, no failed or outstanding proofs, all closed logs verified, and a completed invited live event. Only the founder can authorize release.
