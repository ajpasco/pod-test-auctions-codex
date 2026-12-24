# Lotline operations

## Health and release identity

Monitor `/healthz` on both app origins. API readiness requires PostgreSQL and a worker heartbeat for the same build SHA and deployment ID at most 30 seconds old, with a new heartbeat expected every 10 seconds. Inspect health and JSON error metadata for the failing service and request ID. Target 99.5% monthly availability.

`bin/deployed-commit` compares the built Git SHA reported by both `/version` routes. `bin/live-check` requires HTTP 200 from each health URL. Once closed logs ship, set `CLOSED_LOG_URL` to the public endpoint for the newest closed log, which returns 404 only when there are no closed logs. If that endpoint returns a log, the check runs the standalone verifier. `CLOSED_LOG_VERIFIER` can override the default `tools/verifier/verify.mjs` with a path to the verifier. During the baseline there are no closed logs. A release that adds them must configure the endpoint for the live check.

## Private backup and restore

Schedule `bin/backup` each night and run it again before each release. Use a separate private `R2_BUCKET` with the managed public URL and every custom domain disabled. Supply an object read/write key scoped to that bucket and a Cloudflare `R2_BUCKET_READ_TOKEN` that can inspect bucket public-access settings. The command checks the public-access configuration, creates a custom PostgreSQL dump with `pg_dump`, uploads it and checks object size and digest metadata before returning the key. Stop the release if any step fails. Protect matching seal keys separately and retain referenced photos and objects.

Before launch and monthly, use the backup object key to retrieve the most recent dump with the bucket’s private credentials and validate its digest against the object metadata. Create an isolated PostgreSQL database for the restore. Set `RESTORE_PG_SERVICE_FILE` to the absolute path of an owner-only libpq service file (mode `0600`). Configure `[lotline-restore]` in that file with the isolated database’s `host`, `port`, `dbname`, `user` and TLS settings. Use a `passfile` entry pointing to an owner-only password file supplied by the secret store.

```sh
PGSERVICEFILE="$RESTORE_PG_SERVICE_FILE" pg_restore --no-password --exit-on-error \
  --no-owner --no-privileges --dbname=service=lotline-restore database.dump
```

Keep outbound mail, publication and payments disabled in that environment. Start the matching release, check health and verify every closed log once auctions are available. Record the backup key, elapsed recovery time and proof results. Reconcile completed account deletions before returning restored data to service.

## Rollback

Keep the last healthy web, API and worker builds available. Swap traffic and worker execution back to those compatible builds against the current database. For rollback with newly started processes, follow the [release handoff](launch.md#release-handoff) to assign the replacement API and worker a fresh deployment ID and confirm their readiness. Do not run a destructive downgrade on the live database or restore over accepted bids during a code rollback. If a migration cannot coexist with the previous build, stop the rollout during preflight. Within ten minutes confirm readiness, matching SHAs, accepted bids and closed results. Record the incident and rerun the [alert delivery check](launch.md#error-alert-delivery) after monitoring changes.
