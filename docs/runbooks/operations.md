# Lotline operations

## Health and release identity

Monitor `/healthz` on both app origins. API readiness requires PostgreSQL and a worker heartbeat for the same build SHA and deployment ID at most 30 seconds old, with a new heartbeat expected every 10 seconds. Inspect health and JSON error metadata for the failing service and request ID. Target 99.5% monthly availability.

`bin/deployed-commit` compares the built Git SHA reported by both `/version` routes. `bin/live-check` requires HTTP 200 from each health URL. Set `CLOSED_LOG_URL` to the public endpoint for the newest closed log, which returns 404 only when there are no closed logs. If that endpoint returns a log, the check runs the standalone verifier. `CLOSED_LOG_VERIFIER` can override the default `tools/verifier/verify.mjs` with a path to the verifier. Use a monitored feed or an operator-selected closed auction URL. Confirm the selected lot exists before treating a response as evidence. The newest-log smoke check cannot certify the complete inventory.

## Private backup and restore

Schedule `bin/backup` each night and run it again before each release. Use a separate private `R2_BUCKET` with the managed public URL and every custom domain disabled. Supply an object read/write key scoped to that bucket and a Cloudflare `R2_BUCKET_READ_TOKEN` that can inspect bucket public-access settings. The command checks the public-access configuration, creates a custom PostgreSQL dump with `pg_dump`, uploads it and checks object size and digest metadata before returning the key. Stop the release if any step fails. Protect matching seal keys separately and retain referenced photos and objects.

Before launch and monthly, use the backup object key to retrieve the most recent dump with the bucket’s private credentials and validate its digest against the object metadata. Create an isolated PostgreSQL database for the restore. Set `RESTORE_PG_SERVICE_FILE` to the absolute path of an owner-only libpq service file (mode `0600`). Configure `[lotline-restore]` in that file with the isolated database’s `host`, `port`, `dbname`, `user` and TLS settings. Use a `passfile` entry pointing to an owner-only password file supplied by the secret store.

```sh
PGSERVICEFILE="$RESTORE_PG_SERVICE_FILE" pg_restore --no-password --exit-on-error \
  --no-owner --no-privileges --dbname=service=lotline-restore database.dump
```

Keep outbound mail, publication and payments disabled in that environment. Start the matching release, check health and verify every closed log. Record the backup key, elapsed recovery time and proof results. Reconcile completed account deletions before returning restored data to service.

## Rollback

Keep the last healthy web, API and worker builds available. Swap traffic and worker execution back to those compatible builds against the current database. For rollback with newly started processes, follow the [release handoff](launch.md#release-handoff) to assign the replacement API and worker a fresh deployment ID and confirm their readiness. Do not run a destructive downgrade on the live database or restore over accepted bids during a code rollback. If a migration cannot coexist with the previous build, stop the rollout during preflight. Within ten minutes confirm readiness, matching SHAs, accepted bids and closed results. Record the incident and rerun the [alert delivery check](launch.md#error-alert-delivery) after monitoring changes.

## Notification delivery and recovery

If worker startup reports an invalid `connect_timeout` in `DATABASE_URL`, correct the connection option in the deployment configuration and restart the worker. The worker stops before publishing a heartbeat and names the option without printing its value.

The worker checks the committed notification queue through Procrastinate every ten seconds. If the initial PostgreSQL pool wait times out, the worker records `mail_worker_failed` and opens a fresh pool after ten seconds. If a PostgreSQL error interrupts sweep scheduling, the worker records the same operation and tries again at the next interval. If a PostgreSQL connection failure interrupts queue polling, the worker records the same operation and retries polling after ten seconds. Delivery resumes in the same process when PostgreSQL is available again. Development and test write accepted messages to the local inbox. Run `uv run python -m app.fixtures.mail` from `api/` to queue a sample, then `uv run python -m app.seed --mail` after the worker processes it. Look for the “Lotline mail fixture” label. The inbox prints private links and belongs in the isolated local environment.

Production sends through Postmark’s transactional `outbound` stream using `MAIL_FROM` and `POSTMARK_API_TOKEN`. Keep the server and stream searchable throughout the recovery window. The worker logs a notification UUID in the `request_id` field of `mail_send_refused`, `mail_send_uncertain`, `mail_reconciliation_failed` and `mail_claim_overdue` events. Configure Sentry to route these worker errors to the monitored alert mailbox. A refused submission is eligible for retry after a delay. A timeout, ambiguous response or interrupted send leaves its claim in place. The worker searches Postmark’s outbound activity by `notification_id` metadata and records a matching acceptance. It flags a claim that remains unresolved at ten minutes.

On an alert, use the UUID from the worker log to inspect the state. This query gives the claim age and delivery state without pulling message or account data.

```sql
SELECT id, kind, created_at, claimed_at, sent_at, cancelled_at,
       next_attempt_at, alerted_at, provider_message_id
FROM notifications
WHERE id = '<notification UUID>';
```

If the claim remains pending, check the configured Postmark server and stream. Use the notification UUID when contacting Postmark support. An empty search leaves the claim pending. After independent confirmation that Postmark did not accept the submission, run the following from `api/` with the worker’s release configuration.

```sh
uv run python -m app.worker --confirm-mail-not-accepted '<notification UUID>'
```

The command rechecks provider history and applies only to unresolved claims at least ten minutes old. `sent` records a matching acceptance. `released` returns the row to the worker, which checks eligibility again. `pending` means provider history could not be verified. `ineligible` means the row is too recent, already resolved, missing or currently locked. Record the provider’s confirmation alongside the notification UUID in the incident record.

## Independent publication

Keep development, QA, tests and demos on the local adapter. Live GitHub publication requires separate founder authorization at release. Apply migration `0004_publication_retry` before deploying the API and worker. For the authorized production release, set the same `FINGERPRINT_REPO` (owner/repository) on both services. Use a dedicated public repository with a writable default branch and a repository-scoped `FINGERPRINT_REPO_TOKEN` with Contents read/write access. Keep the token in server settings. Keep staging separate and keep the repository name stable so historical links remain valid.

Each close or cancellation with bids queues one public export. The worker serializes writes to `auctions/<auction UUID>.json` and records the commit SHA. A retry accepts the same bytes at that path, including after a lost response. The verification link pins the file to that commit. Local checks and downloads remain available during provider failures.

Route worker alerts to the monitored mailbox. Use the auction UUID from the worker log’s `request_id` to inspect the publication.

```sql
SELECT fingerprint, commit_sha, published_at, retry_at
FROM published_fingerprints WHERE auction_id = '<auction UUID>';
```

On `publication_failed`, check repository visibility, access, rate limits and service availability. Pending failures retry after one minute. A scheduler or database failure can also produce this alert with a request ID that has no matching row. Check worker health and queue connectivity. On `publication_conflict`, preserve both records and alert the founder. Compare the on-site JSON and recorded fingerprint with the repository file and its history. Never overwrite the file or edit the log. The worker rechecks conflicts hourly. After recovery, reload verification and compare the linked record with the download.

## Evidence retained for recovery

Take at least one private backup daily. Before launch and every month thereafter, retrieve the previous night's object and matching release, keys and media inventory. Record time, revision, size and digest. Block outbound network access to payment, publication and mail providers before starting restored processes. Reconcile erasures completed after the dump against the authoritative deletion record before anyone can access the restored data. Restore and compare private originals, staged images and public variants by digest. Check startup, health and seal access. Keep the restored environment isolated. The [local rehearsal](../../bin/restore) accepts only `--rehearse` with disposable test data.

Use an authorized read-only snapshot to enumerate every terminal auction, including cancellations. Compare the IDs against the complete verifier output, without pagination limits. For each ID download `/api/auctions/<id>/log`, run `node tools/verifier/verify.mjs file.json`, compare status, winner and price to storage, and compare the fingerprint to the independent copy where required. A missing, unreadable or failing log holds release. Preserve the IDs, verification results and exceptions with the recovery duration. Keep raw data private.

During a rolling change poll both health routes and a representative page, retain the old worker and measure consecutive heartbeats. Check a bid on both a connected and a reconnected client before draining. During rollback compare durable bid IDs, amounts, receipts, final results and orders before and after. Reconcile concurrent accepts separately. Never rewind the database. Record continuous availability and recovery duration. Calculate monthly uptime as healthy monitored time divided by total monitored time, target at least 99.5%. Investigate monitoring gaps. Repeat the [five-minute delivery check](launch.md#error-alert-delivery) after routing changes.
