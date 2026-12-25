Chosen tier: Medium
Chosen stack: Next.js with TypeScript, FastAPI with Python, one PostgreSQL database
Chosen host: none yet
Full tests on: GitHub

# Lotline architecture

## Founder’s chosen-tier decisions

The delegated founder selected Medium on December 23, 2026 in Orca `msg_0b05ae158bfa`. The founder handles deployment. The approved PRD and supplied technical constraints stand, and the published capacity and cost figures are planning estimates.

All founder-only settings and secrets listed below are pending until before release. No provisioning or spend is approved.

Keep the approved $1,000,000 bid ceiling. Name a proof of a winning price at exactly $1,000,000.00 through hosted USD test-card Checkout, alongside a $999,999.99 comparison. Stripe’s card limits and PaymentIntent reference differ. Mark the boundary unproven until observed and bring any incompatibility to the founder before relying on it. No cap change, split charge, live transaction or external service call for this proof during planning.

Carry the comparison corrections into engineering, including Checkout renewal without extending the original payment deadline and reconciliation before retrying uncertain email sends.

| Tier | Architecture | Stack | Estimated capacity | Build time in AI hours, A / B | Monthly outside services at pilot use |
| --- | --- | --- | --- | --- | --- |
| Simple | monolith, layered (one app, folders by job) | Incompatible with the required app split | — | — | — |
| Medium | front end + back-end API, layered or feature folders | Next.js / TypeScript, FastAPI / Python, one PostgreSQL database | 2,000 concurrent users, 250,000 listings, 5 million bids, 1–2 teams | 23–92 / 13–92 | [About $15](#service-costs) |
| Complex | services split by product area, domain-driven (each service owns its data, a bounded context) | Next.js / TypeScript, FastAPI / Python services, PostgreSQL per service | 10,000 concurrent users across lots, 1 million listings, 50 million bids, 3–6 teams | 35–140 / 19–140 | [About $44](#service-costs) |

**Recommend Medium.** The [founder’s words](prd.md#founders-words) specify “Medium, Next.js with TypeScript, FastAPI with Python, PostgreSQL and full tests on GitHub.” The [technical brief](../idea/tech-spec.md) calls for separate web services. Medium keeps bids, deadlines, receipts and orders in one database while letting the two apps ship independently. Reconsider Complex when a third team needs to deploy one back-end area independently for two consecutive releases. Splitting services won’t speed up bids that must take turns on the same lot.

### Simple

A single deployable app would drop the separate front end or API specified by the founder, so the first viable tier is Medium.

### Medium

One Next.js app serves the catalog, forms and browser verifier. One FastAPI service owns all permissions and auction decisions. Its Python worker runs the closing loop and uses Procrastinate for mail, photo processing, publication and backups. PostgreSQL holds durable work, sessions, indexed search and the auction record. Its row locks serialize bids, edits, cancellation and closing per lot. Commit notifications wake API instances to update their WebSocket viewers. Reconnecting clients recover from stored state. [Stack sources](#stack-sources)

For the table estimate, assume two web processes, two API processes, a worker and a four-core PostgreSQL server with fast storage in one US region. Budget for 1,000 viewers and 50 bids per second on one lot within the total. Outgrow this arrangement when releases need independent back-end owners or other workloads repeatedly push bid p95 past 500 ms despite separate worker capacity and indexed queries.

Allow 46 stories, **23–92 hours A or 13–92 elapsed hours B**, and [about $15/month](#service-costs). Moving to Complex takes roughly 50–100 additional AI hours. Keep the web app, API contracts, auction logic, log format and verifier. Separate data ownership, move records, replace cross-area transactions with coordinated writes and replayable events, and repeat the concurrency, deletion and recovery proofs.

### Complex

Use Next.js as the web front end and HTTP gateway. Split FastAPI into six services with separate PostgreSQL databases and Python workers where needed. Accounts owns membership, permissions, ratings, moderation history and deletion. Catalog owns listings, photos, watches and search. Auctions owns binding listing terms, edits after publication, bids, deadlines, receipts, live updates and the immutable log. Payments owns orders and provider events. Notifications owns preferences and sends. Verification owns independent publication records.

Services use PostgreSQL event tables and Procrastinate retries. Recipients deduplicate by event ID. Check account restrictions synchronously before new work. [Stack sources](#stack-sources)

Under REQ-14, Auctions records a deletion blocker for both buyer and seller in the transaction that marks the lot Sold. Payments creates one order per sale and starts its clock when available. Auctions clears the blocker only on confirmed Paid or Unpaid. Accounts checks Auctions directly before deletion. A missing order or unavailable check keeps deletion pending. Retry automatically on recovery or settlement.

Assume two instances per web/API service, dedicated workers and separate database capacity for Auctions and Catalog in one US region. The table assumes ten simultaneous pilot-sized audiences on different lots. The same single-lot limits still need proof. Reassess if one database cannot meet bid latency across those lots.

Allow 70 stories, **35–140 hours A or 19–140 elapsed hours B**, and [about $44/month](#service-costs). Beyond this tier, partition Auctions by lot across database instances and retain one writer per lot. Estimate 60–120 more AI hours for routing, data movement and recovery proofs. Keep the other services and verifier.

## What both viable tiers must deliver

The [approved PRD](prd.md) governs all eight journeys, 14 requirements and published proofs, including where the [visual brief](../idea/mockup-spec.md) and [Leica fixture](../idea/lotline-1268.json) illustrate demo behavior.

- Visitors and auditors browse the same public catalog as members and verify results. Invited, confirmed members bid and sell. Admins moderate with an append-only history and cannot edit bids. Protect orders, watches, settings, receipt collections and identities on the server. Enforce revocable 30-day sessions, sign-in limits, 20 bids per minute and 20 invites per day per account.
- Accept only before the locked lot’s deadline on the database clock. A bid with under two minutes left resets the deadline to two minutes after acceptance. Replay ordered bids in cents, favor earlier ties, cap price at the leader’s maximum and leave price unchanged on a leader raise. Return the original receipt on retry.
- Record one result within one second of the final deadline or of closer recovery if unavailable then. Downtime never extends bidding. Preserve accepted bids across restart, deploy and rollback. Send each qualifying email once.
- Keep maxima private to their bidders while live. Reveal pseudonymous maxima and salts only at an ordinary close. Keep cancellations sealed permanently. Browser and standalone verifiers use the same rules and downloadable evidence even when independent publication fails.
- Limit checkout to the winner. Reconcile the 5% fee half-up, deduplicate events and correct Unpaid once for provider confirmation strictly before the 48-hour deadline. Suppress unsent stale notices. Pending deletion blocks new bids, raises and listings until obligations clear. Then erase personal links automatically while retaining anonymous evidence and payment reconciliation.
- Allow one rating per party after payment. Reject comments linking bidder identities to lots. Preserve form values and offer safe retries on failure or a ten-second timeout. Apply the Lotline responsive layout, keyboard controls and local fixtures under REQ-12 and REQ-13.
- Target p95 of two seconds for pages, 500 ms for bids and one second for search over 100,000 listings. Prove one-second public and private updates under the single-lot load and separately exercise 200 submissions from 50 accounts in the last second.
- Target 99.5% monthly uptime, five-minute alerts, daily backups, restore before launch and monthly, uninterrupted deploys and rollback within ten minutes. Run full tests on GitHub and dependency, secret and security checks on every change. Clear high-severity findings before release. Publish the scorecard, costs, pull requests, scripts and results including failures. Require all launch proofs to pass, every closed lot to verify and an invited live event.

### Checkout and email in both tiers

**Checkout (REQ-8).** Use whole UTC seconds for the [48-hour payment window](#durable-data-and-transitions) so the cutoff falls on a boundary Stripe can represent. Fix the deadline once at order availability. [Stripe Checkout sessions](#provider-sources) last 30 minutes to 24 hours. When the winner opens an order that is still due, reuse its open session. After confirmed expiry, issue a replacement on request for the same order, amount and deadline. Serialize creation per order and reuse a Stripe idempotency key for retries of each creation attempt. Reconcile an uncertain or completed session before offering another payment.

Set session expiry to the earlier of the order deadline and 24 hours from creation. If fewer than 30 minutes remain, allow checkout with Stripe’s minimum lifetime. At the order deadline, block access through Lotline and have the worker explicitly expire every remaining open session, retrying after outages. Recheck before returning the link and expire any session created across the cutoff immediately. Even if a hosted page stays open during recovery, only provider confirmation strictly before the original deadline counts. Check renewal after 24 hours, first access in the last minute and delayed confirmation across expiry.

**Email (REQ-7).** Commit the notification with its triggering event. In Complex, commit the event at its source and let Notifications create the row once on receipt. Enforce uniqueness by recipient, notification kind and event. Recheck eligibility, preferences and order state before sending. Atomically set `claimed_at` only on an unclaimed, unsent row. Only that worker may send. Include an opaque notification ID in message metadata and record the returned message ID and `sent_at` on acceptance.

[Postmark lacks idempotency keys](#provider-sources). Clear the claim for retry only on confirmed refusal. After a timeout or crash, retain the claim and never resend automatically. Alert on uncertainty and flag any claim still unresolved after ten minutes. Reconcile by notification ID in Postmark’s outbound history. Record a match as sent. A missing search result alone leaves the claim pending until an operator confirms non-acceptance. Check both a refusal and a lost response after acceptance during the restart proof.

## Build estimates

**Option A, one by one** starts each story after the previous merge. At 0.5–2 AI hours per story, the table uses the [brief’s planning counts](../idea/tech-spec.md) pending story breakdown.

**Option B, graph** runs up to two independent stories together unless the founder selects more. For a given A estimate, allow about 55–100% of that elapsed time, from mostly independent work to a single chain. Total AI hours and spend stay similar. Collisions add repeat checks and parallel work consumes usage faster. The founder chooses after story planning. Dollar cost depends on measured token usage and [project rates](../pod.config).

## Picks for Medium

**Stack.** Use the founder’s Next.js 16.5 App Router with the December security fixes, TypeScript on Node.js LTS and Geist from npm. Server-rendered pages support fast first loads. Client components handle live interaction. Use FastAPI 0.168 on Python 3.14, Pydantic for request validation, SQLAlchemy 2 for transactions, Alembic for migrations and PostgreSQL for storage and indexed search. Use feature folders behind thin API routes. Organizing by layer is the alternative within the same stack. The founder’s Procrastinate worker avoids a separate queue service. Give closing its own 250 ms loop to isolate it from long jobs. Estimate $0/month in software subscriptions for this stack, excluding infrastructure. [Stack sources](#stack-sources)

Both tiers retain the [brief’s supporting tools](../idea/tech-spec.md) for the same work, including pwdlib with Argon2 for passwords, Pillow with pillow-heif for photo variants, and shared verification cases for Python and the browser and Node.js verifiers. Keep pytest, Node’s test runner, Playwright in Chromium and the separate k6 load proofs. The same version and tool choices apply to each relevant Complex service.

**Where it runs.** The founder handles deployment. Supply environment-based settings, standard PostgreSQL setup, reversible migrations, health checks and written startup, deployment and rollback instructions. Isolate staging and production. Keep durable state off application memory and local disk. No provider selection, deployment settings, previews or deployment in this scope.

### Service costs

| Outside service | Purpose | Monthly USD | Alternatives if the founder changes the pick |
| --- | --- | --- | --- |
| Postmark Basic | Account and auction mail under REQ-1 and REQ-7 | [$15 for 10,000 emails](#price-sources) | Resend or Amazon SES |
| Cloudflare R2 Standard | Listing photos and separate private backups under REQ-2 and production readiness | [$0 within allowances](#price-sources) | Amazon S3 |
| Stripe hosted Checkout in test mode only | Keep card entry with the provider under REQ-8 | [$0 estimated for simulated transactions](#price-sources) | Adyen test environment |
| Public GitHub Free repository | One independent log and fingerprint per close or cancellation with bids under REQ-10 | [$0](#price-sources) | A separately operated public feed would require changing REQ-10 |
| Sentry Developer for Medium, Team for Complex | Error alerts for web, API and workers | [$0 for one user or $29 for multiple users](#price-sources) | Honeybadger |

At equal pilot usage, Medium totals $15 and Complex adds $29 for shared monitoring access. These are outside-service subtotals only. Medium with several monitoring users also totals $44. The founder’s deployment costs are excluded.

### Founder-only settings

Supply values later through the appropriate environment. Each production process must refuse startup if a required value for its work is missing. Keep secrets out of source, browser data and logs.

- Supply public domains in `APP_HOST` and `API_HOST`.
- Supply `MAIL_FROM`, `SUPPORT_EMAIL`, `ADMIN_EMAIL` and `SENTRY_ALERT_EMAIL`. The last value identifies the monitored mailbox for web, API and worker alerts.
- Supply `POSTMARK_API_TOKEN`, test-only `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`.
- Supply `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, private `R2_BUCKET`, `R2_PUBLIC_BUCKET` and `R2_PUBLIC_BASE_URL`. Only processed public photos belong in the public bucket. [R2 access model](#engineering-sources)
- Supply `SENTRY_DSN_API`, `SENTRY_DSN_WEB`, `FINGERPRINT_REPO` and `FINGERPRINT_REPO_TOKEN`.
- The deployment operator provides `DATABASE_URL` and generates persistent `SEAL_KEY` and `CSRF_SECRET` separately for each environment.

## Engineering: Medium

### Architecture diagram

The founder operates the two applications and the worker. Repeat this topology with separate data and credentials for staging. The worker shares the API codebase. PostgreSQL and R2 hold durable application state. GitHub holds the independent public evidence.

```mermaid
flowchart LR
  B["Browser · UI and local verifier"]
  V["Auditor's computer · Node verifier"]
  subgraph own["Founder-managed US environment · host undecided"]
    W["Next.js · APP_HOST"]
    A["FastAPI · API_HOST"]
    K["Python worker · closer and Procrastinate"]
    D[("PostgreSQL · records, sessions, jobs")]
  end
  subgraph cf["Cloudflare R2"]
    P[("Private uploads and backups")]
    I[("Public WebP photos")]
  end
  S["Stripe hosted Checkout · test"]
  M["Postmark"]
  G["GitHub · public evidence repository"]
  E["Sentry"]
  B -->|"HTTPS pages, cookie and /api requests"| W
  W -->|"HTTPS rewrites and server reads"| A
  B -->|"WSS subscribe by lot"| A
  A -->|"WSS price, bid count and deadline"| B
  A -->|"SQL transactions and NOTIFY"| D
  D -->|"LISTEN per API instance"| A
  K -->|"SQL jobs, close, NOTIFY, heartbeat and dump"| D
  B -->|"Presigned PUT"| P
  K -->|"Read originals, write and restore dumps"| P
  K -->|"Publish approved variants"| I
  B -->|"GET photos"| I
  B -->|"Hosted test card form"| S
  A -->|"Create or reuse session"| S
  S -->|"Signed events"| A
  K -->|"Reconcile and expire sessions"| S
  K -->|"Send and reconcile by metadata"| M
  M -->|"Account and auction links"| B
  K -->|"Commit public log and fingerprint"| G
  B -->|"Open independent copy"| G
  B -->|"Downloaded JSON file"| V
  W -->|"Filtered errors"| E
  B -->|"Filtered UI errors"| E
  A -->|"Errors and stale worker alerts"| E
  K -->|"Job failures"| E
```

### Code structure

Use the [Next.js routing-only layout and FastAPI router layout](#stack-sources). Keep Python rules in feature packages so the API and worker can run the same transitions under the same locks. The paths below are relative to the repository root. [Next.js rules](../rules/nextjs.md) and [FastAPI rules](../rules/fastapi.md) turn these decisions into review checks.

```text
web/                      Next.js App Router project and next.config.ts for /api rewrites
  app/                    Route files, root layout and error/loading boundaries
    (public)/             Browse, lots, profiles, receipt lookup and verification
    (account)/            Membership, settings, watches, bids, orders and ratings
    (sell)/               Draft, preview, publish and manage seller listings
    admin/                Account and content moderation, invitations and history
  components/             Shared UI, form state and accessible dialogs
  lib/                    api.ts generated client, live.ts, format.ts and env.ts
    verify/               Versioned browser and Node replay code
  e2e/                    Chromium journeys, failure cases and responsive checks
api/                      Python project managed with uv
  app/                    main.py assembly, dependencies.py guards, settings.py, worker.py, seed.py
    routers/              Thin HTTP and WebSocket adapters by resource
    accounts/             Membership, limits, preferences, deletion and sessions
    listings/             Catalog, drafts, watches, search, photo checks and variants
    auctions/             Lifecycle, clock, bidding, price, extensions and closing
    log/                  Seals, entries, receipts, public export and publication
    payments/             Orders, test Checkout, expiry and reconciliation
    ratings/              Paid-party eligibility, comment checks and public aggregates
    admin/                Moderation decisions and restricted audit
    notify/               Durable notification intents, claims and Postmark delivery
    db/                   SQLAlchemy models, engine and sessions
  alembic/                Migration environment using app settings
    versions/             Ordered reversible revisions
  tests/                  pytest domain, contract, access, job and concurrency cases
tests/vectors/            Shared JSON examples and expected results
tools/verifier/           Open-source Node CLI, usage and Node tests
load/                     k6 scripts for published performance proofs
bin/                      Setup, rule checks and operator commands
checks/                   Repository test, lint and type entry points
```

#### Applying the supplied rules

The [founder’s rule files](../idea/tech-spec.md#rules-files-and-release-keys) are reproduced verbatim. The following scope governs where the approved PRD adds behavior. Use paths relative to `api/` for Python and `web/` for TypeScript.

- **FastAPI rule 3, REQ-2, 4, 10 and 11.** Only `auctions.bidding.place` accepts bids and only `auctions.closing.close` settles. The two-function list cannot create the first auction row or cover the other required transitions. The only additional writers are `auctions.lifecycle.publish`, `activate`, `edit` and `cancel`. Publication locks the seller and listing and inserts one auction under a unique listing key. The others lock the existing auction and recheck time, state and permission. They can write only the required lifecycle changes and corresponding append-only events. Admin removal calls `cancel`. None can write bids. Cover each race with the first bid or close.
- **FastAPI rules 1, 7 and 10.** Use `snake_case` modules and functions, `PascalCase` models and `auctions.clock.db_now` for database time. Apply user filtering to private data, including admin access limited to REQ-11. Give public routes explicit allowlisted responses. Verify Stripe’s signature before parsing its raw body. Code checks for forbidden mutations apply to application writes. Trigger definitions and tests proving refusal must remain possible.
- **Next.js rules 1–7.** Use framework filenames, `PascalCase` components and `camelCase` helpers. Generate the HTTP client only from OpenAPI. Keep public WebSockets in `lib/live.ts`. Import settings from `lib/env.ts` even in Next.js config. `bin/rules` exempts `web/next.config.ts` from its `process.env` check. Reviewers must manually inspect that file at setup and on every change to it for rule 7. Reject any direct environment read, including destructuring and computed access. Use the Next.js ESLint Core Web Vitals and TypeScript presets. Both stacks use the same `bin/rules` file enumeration specified in the baseline.
- **Next.js rule 8, REQ-12 and 13.** Use “That didn’t go through. Try again.” on unexpected failure or a ten-second timeout. Show the PRD-specific message for validation or a known refusal. Preserve editable fields, options and available files with a working retry. Use Geist from npm, tabular digits, the supplied palette and breakpoints from the [visual brief](../idea/mockup-spec.md#layout-and-visual-system). Check the [approved mockup handoff](prd.md#published-proof-tests) with offline fixtures, including the production Porsche and Technics prices.

#### One bid from review to receipt

1. The client keeps the reviewed lot, cents and a fresh submission token together. Confirm disables repeat clicks. The generated client posts to `/api/auctions/{id}/bids` with a CSRF header and the host-only session cookie. Next.js rewrites to FastAPI. Server reads use the same contract, forwarding only the relevant request credentials. Keep private responses out of shared caches.
2. `routers/bids.py` uses Pydantic and `dependencies.py` for shape, session and CSRF. `auctions.bidding.place` locks the member then the auction in one SQLAlchemy transaction. Look up the token under that member and lot before counting a new attempt or checking changing conditions. Return the stored original outcome for an identical authorized retry, including after close. Reject a changed payload under the same token. Filter sealed data according to current access.
3. Recheck confirmation, suspension, deletion, admin and seller exclusions, rate and amount. Use one `clock_timestamp()` from PostgreSQL after locking at acceptance. Activate a due scheduled lot under this lock. Require start ≤ acceptance < current end. Refusal writes no bid, receipt or accepted event. Return the specific PRD reason and current minimum where applicable.
4. `auctions.price` folds accepted bids in sequence. Require at least displayed price plus its step, strictly above the bidder’s own prior maximum and at most 100,000,000 cents. Steps are 50, 100, 500 and 2,500 cents at lower bounds 0, 1,000, 10,000 and 100,000 cents. Maintain each bidder’s best maximum with the sequence that attained it. Highest wins, earlier sequence wins ties. The first bid leaves the start price. A leader raise leaves the price unchanged. Otherwise take the lower of the leader’s limit and the runner-up’s maximum plus the runner-up’s step. Maintain indexed standings to avoid scanning all bids on each write.
5. Append the sealed acceptance. If strictly under 120 seconds remain, set the end to acceptance plus 120 seconds and append the extension, including on a leader raise. Store the receipt, private outcome, aggregate, any outbid intent and `NOTIFY auction_events` together. Commit before returning the receipt through the client. No network job runs under the lot lock. On uncertainty retry unchanged with the same token. An edited bid needs fresh review.
6. Each API instance commits `LISTEN` before reading current snapshots. Keep the lot ID and revision internal to PostgreSQL notifications and API ordering. Accept only the exact HTTPS `APP_HOST` origin on read-only `/ws/auctions/{id}`. Send only public price in cents, bid count and deadline. Read once per changed lot per API instance and broadcast to local subscribers. Send a fresh snapshot on subscription and after each committed change, even if all three fields stay the same at close or cancellation. Serialize sends per lot. On a revision gap, resubscribe affected viewers with full state recovery.
7. In `web/lib/live.ts`, fetch current lot status through the generated HTTP client on subscription, at the start and end times and on an unchanged snapshot. This lets signed-out viewers see a pending result, close or cancellation. On each snapshot, signed-in bidder views refresh status and their own Leading, Outbid, Won or Lost position through an authenticated, uncached `/api` read. Coalesce these reads within 200 ms per lot per tab. Preserve a pending refresh while a read is in flight. Require both public and private updates within one second of commit.
8. If an API listener drops, disconnect its affected sockets and restore `LISTEN` before accepting new subscriptions. On interruption show “Reconnecting” and label prices as last known. Retry with [randomized exponential backoff](#engineering-sources), starting with a delay of up to 250 ms and doubling the limit to a maximum of five seconds. Discard old connection callbacks. Reset backoff and clear the warning only after the new snapshot and the matching HTTP refresh succeed. Cover a missed extension and a missed close without a page reload. [Founder’s live update contract](../idea/tech-spec.md#how-the-hard-parts-work)

#### Durable data and transitions

Use one PostgreSQL database with Procrastinate tables and the [founder’s data model](../idea/tech-spec.md#data-model). Use UTC `timestamptz`, integer `bigint` cents, one async session per task and constraints in addition to application checks.

| Area | Stored records and invariants |
| --- | --- |
| Accounts · REQ-1, 11, 14 | Unique normalized email and display name in `users`. Separate hashed, expiring, single-use invite, confirmation and reset tokens. Revocable `sessions`, preferences and shared `rate_limits`. Lock the account for competing access changes and new obligations. |
| Catalog · REQ-2, 6, 7 | `listings` and ordered photo keys, one `auctions` row per published lot, unique `watches` pair. One public search for every role. GIN-index title, description, category and location, index lot number and status/end time. Filter on the current price. Use stable lot-ID tie breaks and 24 rows per page. |
| Auction · REQ-3–5, 10 | Unique per-lot `auction_bidders` numbers with detachable user links. `bids` unique by lot and bid sequence and by lot, bidder and token. `bid_seals` hold encrypted salts. Separate unique per-lot event sequence in `log_entries`. Database triggers reject updates and deletes on this table and `admin_actions`. |
| Orders · REQ-8, 9 | One `orders` row per sale, historical session references per order, unique `payment_events` provider IDs and one settlement per order. Unique `ratings` by order and rater role after payment. |
| Work · REQ-7, 10 and readiness | Unique `notifications` per event, kind and recipient. One `published_fingerprints` row per eligible auction holding the expected digest and resulting commit. Persist job references and `worker_heartbeats`. Queue work transactionally or drain committed pending rows on recovery. |

**Listing lifecycle.** Validate ownership and REQ-2 limits before signing a short-lived PUT for a unique private R2 key. Restrict upload origins to the app. Recheck actual size and decode JPEG, PNG or HEIC with Pillow and pillow-heif in a worker. Keep originals private and publish only metadata-stripped WebP variants for released listings. Retain the full editable draft through validation and preview. Publication creates the auction. Serialize activation, pre-bid edits, seller cancellation, administrative removal, bidding and close on its row. Record the binding opening terms and any permitted pre-bid revisions in order so verification uses the last effective terms. No seller edit or cancellation after the first acceptance.

**Closure.** Scan immediately on startup and every 250 ms in a dedicated loop independent of slow jobs. Claim due rows with `FOR UPDATE SKIP LOCKED`, one transaction per auction. Use the same scan to activate scheduled lots due to start. Recheck state and database time, including overdue scheduled lots. Block further bidding at the deadline and show “Bidding ended. Result pending.” until commit. Replay the ordered bids using the same price function. Append the result and applicable reveals, store Sold and one order with its payment window or Unsold and none, enqueue eligible notices, publication and deletion rechecks, and notify viewers atomically. Batch the reveal writes. Record once within one second of the final deadline or closer recovery. A second worker skips locked or finished lots.

**Cancellation.** Before cutoff only, admin removal locks the lot, appends a restricted audit action with reason and a public cancellation with “Listing removed by an administrator”. Notify each bidder once. For any cancellation, permanently withhold maxima and salts and create no winner, settlement or order. After cutoff even an admin must preserve the pending or finished result. Moderation cannot mutate bids.

**Evidence.** Freeze the JSON format and original rule version in shared vectors. Include auction ID, opening terms, seller’s lot-scoped marker, event sequence, UTC instant and relevant public facts. Reserve a distinct seller marker in the same lot namespace to check for seller bids within the public evidence. Never expose the account mapping. Seal each maximum using SHA-256 over its decimal cents in ASCII followed by 32 fresh random bytes. Encrypt the salt with `SEAL_KEY` until an ordinary close. Chain SHA-256 over the preceding fingerprint (lowercase hex, 64 zeros initially) followed by UTF-8 canonical event JSON excluding its own fingerprint and derived code. Use sorted keys, compact separators, integer amounts, fixed UTC precision and matching escaping in Python `hashlib` and Web Crypto. A receipt uses the **bid** sequence, hyphen and first 12 hex characters of that entry’s digest. Resolve it against current lot status. Public lookup never confers private access.

**Verification and publication.** Browser and `node tools/verifier/verify.mjs auction-log.json` run the same module. Check sequence and integrity, each reveal against its seal, leader and price replay, cutoff including extensions and seller exclusion. For cancellation check cancellation and integrity separately and mark reveal, winner and price inapplicable. Keep the title, recorded fingerprint, checks and downloadable evidence on failure. Use the same public export for local JSON and one GitHub file per close or cancellation with bids. Serialize writes to the repository. On retry read the deterministic path, accept an identical copy and alert on a mismatch without overwriting it. Store the commit link. Pending or unavailable publication leaves local checks usable. [GitHub reference](#engineering-sources)

**Payment window (REQ-8).** Keep full [PostgreSQL precision](#engineering-sources) for bids, auction deadlines and the recorded result. When writing the order, read the database clock once and set `available_at` to the first whole UTC second at or after that reading. Leave an exact second unchanged. Add one second to `date_trunc('second', t)` only if `t` has a fractional part. Store `due_at = available_at + interval '48 hours'` in the same transaction. The order counts for deletion immediately. Never delay recording the result to align the payment clock.

Open checkout only while Due and `available_at <= t AND t < due_at`, with `t` from one fresh `clock_timestamp()` reading. Use that same deadline for display, [session renewal and expiration](#checkout-and-email-in-both-tiers), the Unpaid transition and reconciliation. Compare the signed success event’s integer `created` against the same half-open interval in Unix seconds. No grace period or rounding of the confirmation. Record the event’s arrival separately.

**Cutoff proof.** With order creation at 12:00:00.750 UTC, expect availability at 12:00:01 UTC and expiry exactly 172,800 seconds later. Repeat for 12:00:00.000 UTC with availability at that exact second. Check access immediately before and at each boundary. For separate orders deliver successes stamped one second before, exactly at and one second after expiry, each twice after expiry. Only the first corrects Unpaid to Paid once. Include a confirmation just after expiry represented by the expiry second. It stays Unpaid. Repeat after Checkout renewal and closer recovery.

**Payment reconciliation.** Accept only signed raw-body Stripe test events on `API_HOST`. Validate order, session, payment reference, USD and amount. Persist only necessary event fields and queue processing durably before acknowledging. Reconcile missing session links with Stripe on retry so reordered events remain actionable. A browser return stays pending. Lock the order for expiry and reconciliation. Use `created` from the signed `payment_intent.succeeded` event subject to the [provider timing assumption](#assumptions). Never use session creation, redirect or delivery time as confirmation. A timely success transitions Due or Unpaid to Paid once. Later failures cannot reverse it. Store fee `(price_cents * 5 + 50) // 100` and the remainder. Derive the existing profile’s unpaid count from orders. Cancel unsent Unpaid notices on correction, recheck eligibility at dispatch and send Payment received once to a consenting active seller. Existing links always resolve through current authorization. [Stripe references](#provider-sources)

**Email.** Queue the nine REQ-7 auction notices from committed transitions and a periodic one-hour reminder scan. Use one reminder event per lot across watches and bids, and a separate event for each loss of the lead. Respect individual opt-outs except for Won, Sold and Listing removed. Account mail uses separate events. Links identify the lot or order and recheck authorization when opened. Retain the [send claim and reconciliation process](#checkout-and-email-in-both-tiers) across retries and restarts.

**Checkout ceiling proof · unproven.** In the payment proof compare actual winning prices of $999,999.99 and $1,000,000.00 through hosted USD test-card Checkout. Use two equal valid maxima at each amount on separate lots to reach the exact closing prices. Check creation, submission, signed confirmation and exactly one Paid order per lot. Expect respectively 99,999,999 and 100,000,000 cents charged, 5,000,000 cents fee each and 94,999,999 and 95,000,000 cents for the seller. Record any incompatibility for the founder before relying on this boundary. Keep the approved ceiling and a single test charge per order. No provider call during planning.

**Deletion and disclosure.** Under the account lock accept deletion immediately, including when pending, and list every remaining obligation with its clearing event. Count scheduled, live and pending-result listings and participation plus all buyer and seller orders still due. Read these together in one database snapshot so a sale never disappears between lot and order. Block new bids, raises and publications on every route while preserving tracking, eligible cancellations and payment. Recheck automatically after cancellation, close, Paid and Unpaid, with durable retry. Complete immediately when clear, regardless of ratings. Revoke access, erase personal fields, tokens, private drafts and contact data, cancel pending mail and detach account links from pseudonyms, orders and receipts. Retain anonymous evidence and nonpersonal reconciliation references. A late correction cannot restore accounts or send to deleted users. Keep identity-bearing audit details restricted and separable from immutable action IDs for erasure.

**Ratings and moderation.** Only the two parties can rate each other after payment. Reject identifying bidder and lot associations, alias-to-account links and receipt disclosures before publication, retaining the draft for correction or stars alone. Omit public order and bidder identity links. Exclude admin-removed ratings from the visible average, count and latest 20 comments. Audit every moderation action with opaque actor and target references, time and any required private reason.

### Production practices

- **Configuration.** Pass the real [founder-only settings](#founder-only-settings) through each environment. `web/lib/env.ts` validates `APP_HOST`, `API_HOST`, `SUPPORT_EMAIL`, `R2_PUBLIC_BASE_URL`, `SENTRY_DSN_WEB` and `SENTRY_ALERT_EMAIL` on the server. `api/app/settings.py` validates all the named environment variables except the web DSN for both Python entry points. Reject missing, empty, example or live-payment values before serving. Never commit secrets. Expose only intentionally public settings to client code.
- **Errors and monitoring.** Map named failures to safe typed API responses. Send JSON to stdout with request ID, optional opaque user ID, status and timing. Strip payloads, email, tokens, URLs with query data, maxima and other private fields from logs and Sentry events. Use `@sentry/nextjs` and the Python SDK. Heartbeat every 10 seconds and report age over 30 seconds from the API. Both settings modules must refuse production startup for a missing, blank, placeholder or malformed `SENTRY_ALERT_EMAIL`. Keep the address server-side. Before launch and after routing changes, the operator checks the [Sentry alert rules and email preferences](#engineering-sources) against that mailbox. Trigger a distinct synthetic error from web, API and worker and confirm each arrives there within five minutes. Record delivery times and hold rollout if any check fails. Monitor both `/healthz` endpoints for the 99.5% monthly target.
- **Data.** Use new Alembic upgrades and working downgrades. Expand first and remove obsolete fields only after the rollback window. Take nightly `pg_dump` backups to private R2 and before each release. Retain matching keys separately and preserve referenced photos. Before launch and monthly, restore the latest backup to an isolated database, disable outbound actions, start the product and verify every closed log. Reconcile deletions before returning restored data to service.
- **Security.** Use pwdlib Argon2, random 32-byte session tokens stored only as hashes and a host-only Secure, HttpOnly, SameSite=Lax cookie valid up to 30 days. Revoke at sign-out and check suspension on every protected request. Validate CSRF headers bound to the session with `CSRF_SECRET` for browser writes, including a pre-login context. Apply CSP and security headers. Enforce Pydantic limits and scope queries by user or explicit admin permission. Atomically enforce five failed logins in 15 minutes followed by a 15-minute pause per email, 20 bids per minute and 20 invites per day per account across replicas. Use weekly Dependabot updates and the checks below. [Security references](#engineering-sources)
- **Tests.** Run the [Story 0 checks](#baseline-for-story-0) on each change with real PostgreSQL and local substitutes for outside services. Keep published load, provider, recovery and rollback proofs separate from routine regression. Record failures as well as passes against the [PRD proof matrix](prd.md#published-proof-tests).
- **Deployment and rollback.** The founder handles deployment. Document a rolling handoff of the same release commit across web, API and worker. Back up, run `uv run alembic upgrade head` once from `api/`, then start `uv run fastapi run app/main.py` and `uv run python -m app.worker` there. From the repository root run `npm --prefix web run build` and `npm --prefix web run start`. Keep old processes available until health and heartbeat pass. Drain old traffic and allow socket catch-up. Retain compatible endpoints, job payloads and schema for the previous release. Restore those binaries against the current database within ten minutes and verify accepted bids and results. Never rewind live bids for a code rollback. No host configuration, automatic deploy or preview.

## Baseline for Story 0

This is planning input for `stories/STR-0.md`. Implementation awaits the coordinator’s GitHub refusal proof, founder approval of the story order and the word build. Commit tests first under the repository lock.

1. **Fresh clone.** Supply `README.md` with purpose, audience, prerequisites, environment names only, setup, sample data, starts, checks, backup, founder-managed release, rollback and runbook links. `bin/setup` installs repository hooks and locked dependencies, creates isolated development PostgreSQL and applies Alembic. Use Node.js LTS, npm, patched Next.js 16.5 (December fix in 16.5.2), TypeScript, Python 3.14, uv and FastAPI 0.168 with the [chosen libraries](#picks-for-medium). Give each worktree distinct Docker project, database and ports. Exclude 54329 and 25000–26999.
2. **Worked example.** Provide one small typed, owner-scoped read through both apps and PostgreSQL, with signed-out and two-account denial checks. Set up the web, API, worker, settings validation, safe errors, JSON logs, Sentry, heartbeat and both `/healthz` routes. Include database readiness on the API. Exercise missing values, invalid alert addresses and unhealthy dependencies. Document the production alert delivery check in the runbook. Leave feature tables, registered stubs and sample modules for the next skeleton story.
3. **Fixtures.** In `api/`, `uv run python -m app.seed` creates the development admin from `ADMIN_EMAIL` and sample data. Support `--load-test` for 100,000 listings as catalog data lands. Provide local sent-message inspection. Refuse sample seeding, load fixtures and mail inspection in production. Document separate initial admin setup using `ADMIN_EMAIL`. No production service credentials in CI.
4. **CI.** Require `checks/test`, `checks/lint`, `checks/types` and the [kit secret scan](../.github/workflows/pod.yml) with Gitleaks and `ci/secret-scan.sh` on every change. Each script prepares its own tools and dependencies on a fresh GitHub runner and starts only the isolated resources it needs. Keep the kit workflows unchanged. Make scripts executable. Fail on failed checks. Use the [two stack rules](#code-structure) for exact lint settings. Include automated web security checks of headers, cookie flags, CSRF and authorization. Clear all high-severity findings before release.
5. **Full regression for batch QA.** Run `checks/test` at repository root. It runs the full suite locally and on GitHub. Every invocation reads the `Full tests on:` line of `docs/spec.md`. Only the founder changes that line. Only when it says `Full tests on: this computer` and `GITHUB_ACTIONS` is `true`, skip slow tests (end-to-end, emulator, simulator) and print exactly “Slow tests skipped on GitHub; they run on this computer before each merge.” This web product has only the end-to-end group. Today the choice is GitHub.
6. **Test sequence.** On fresh isolated PostgreSQL run `uv run alembic upgrade head`, `uv run alembic downgrade base`, then `uv run alembic upgrade head` in `api/`. Run `uv run pytest` there with an async HTTP client for permissions, OpenAPI response contracts, lifecycle races, retry safety and repeated jobs as features land. Pin public JSON shape and shared price and verification vectors in pytest and Node. From root use `node --test "tools/verifier/**/*.test.mjs" "tests/vectors/**/*.test.mjs"` with matching files. Build the web app, start both apps and worker, wait for readiness, run `npm --prefix web run test:e2e` and tear down isolated resources even on failure. Use local provider fixtures. Keep k6 and the [Checkout ceiling proof](#durable-data-and-transitions) in the published proof plan.
7. **Browser.** Install, configure and run headless Chromium alone because the founder requested no other automated engine. Define `PLAYWRIGHT_BROWSER` once through `web/lib/env.ts` with default `chromium`, consumed by `web/playwright.config.ts` for both CI and local QA. Document this setting in the README. Widen only at founder direction. Cover keyboard, theme, reduced motion and REQ-13 layouts as screens arrive.
8. **Lint and types.** `checks/lint` runs `uv run ruff check`, `uv run ruff format --check` and `uv run pip-audit` in `api/`, then `npm --prefix web run lint`, `npm --prefix web audit --audit-level=high` and `bin/rules` from root. `checks/types` runs `uv run mypy --strict app` in `api/` and `npm --prefix web run typecheck` (`tsc --noEmit`) from root. Regenerate `web/lib/api.ts` from FastAPI OpenAPI deterministically and fail on drift. File-walking checks enumerate with `git ls-files --cached --others --exclude-standard`.
9. **Release handoff.** Document the [production steps](#production-practices), including migrations at deployment. Supply the portable commands named in [release.config](../release.config). `bin/backup` must finish a production dump to private R2 and confirm storage or fail the migration-bearing merge. Use the same backup before other releases. `bin/deployed-commit` prints the common built SHA from both `/version` endpoints and fails on disagreement. `bin/live-check` requires both health endpoints to return 200 and verifies the newest closed log when present. The latter two commands remain inactive under `release.deploy=no`. The 20-minute wait limit does not enable deployment. Exercise these contracts with fixtures. No host or preview setup.

## Assumptions

- Capacity and migration hours are planning estimates until the target environment passes the published proofs.
- The pilot has at most 10,000 monthly emails including retries accepted by the provider.
- Combined R2 use stays within 10 GB-month, one million Class A and ten million Class B operations monthly, including backups. Reprice as photos and retained copies grow.
- The 100,000-listing proof uses generated fixtures and does not predict pilot photo volume.
- Monitoring stays within included usage and a single Medium operator can route alerts to the team within five minutes.
- Standard test checkout, public repository use and the selected open-source stack add no subscription beyond the listed services. CI overages and paid add-ons are excluded.
- The approved $1,000,000 ceiling assumes hosted USD test cards can settle 100,000,000 cents. Stripe’s [card limits and general API example](#price-sources) differ at nine digits in cents. Include this edge in the payment proof without reducing the approved ceiling.
- Keep this checkout’s worktrees, Docker project and database isolated. Reserve port 54329 and ports 25000–26999 for the other build.
- The payment window opens at the first whole second at or after order creation, adding less than one second of wait while preserving all 48 hours.
- The signed `payment_intent.succeeded` event’s `created` second is a proposed proxy for immediate test-card confirmation. Verify it against provider evidence before relying on it. Escalate any ambiguity to the founder. [Stripe event sources](#provider-sources)
- Use the existing `R2_BUCKET` as private and require `R2_PUBLIC_BUCKET` for public variants so a public bucket cannot expose originals or backups.
- Use one fixed JSON encoding and distinct bid and event counters. The [Leica fixture](../idea/lotline-1268.json) illustrates the sealed view and receipt format. Generate production vectors independently from complete event histories.
- Use a 200 ms coalescing window for live bursts pending the load proof. Measure commit-to-view latency for both public and private updates.
- Start reconnects with a 250 ms random delay limit and cap it at five seconds pending reconnect checks under the planned load.
- Use a common build commit stamped into both artifacts for the operator’s version check. No deployment provider is assumed.

## Sources

### Stack sources

- Founder, [Tech spec for verifiable live auctions](../idea/tech-spec.md), 2026-12-17. Stack versions, supporting libraries, worker, migration estimates and service choices. [Lotline requirements](prd.md), approved 2026-12-23, supersede its deployment and auction assumptions.
- Next.js, [Next.js 16.5](https://nextjs.org/blog/next-16-5), 2026-12-02, [Upcoming Next.js December Security Release](https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026), updated 2026-12-15, and [Project structure and organization](https://nextjs.org/docs/app/getting-started/project-structure), updated 2026-07-21.
- FastAPI, [Release Notes](https://fastapi.tiangolo.com/release-notes/) for 0.168.4, 2026-12-21, [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/) and [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/), both accessed 2026-12-23.
- [Procrastinate documentation](https://procrastinate.readthedocs.io/en/stable/), accessed 2026-12-23. PostgreSQL task storage, retries, locks and periodic work.
- PostgreSQL, [Explicit Locking](https://www.postgresql.org/docs/current/explicit-locking.html), [Date/Time Functions and Operators](https://www.postgresql.org/docs/current/functions-datetime.html), [NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html) and [Preferred Index Types for Text Search](https://www.postgresql.org/docs/current/textsearch-indexes.html), accessed 2026-12-23.

### Engineering sources

- Founder, [Medium engineering, baseline and rules](../idea/tech-spec.md#engineering-medium), 2026-12-17, and [Lotline live auctions — Mockup spec](../idea/mockup-spec.md), 2026-12-19. Use the [approved PRD](prd.md) for the host decision, lifecycle, pricing, privacy and proofs. [Pod checks](../.github/workflows/pod.yml) and [release script](../release) inspected 2026-12-23.
- Next.js, [December 2026 Security Release](https://nextjs.org/blog/december-2026-security-release), 2026-12-15, [rewrites](https://nextjs.org/docs/app/api-reference/config/next-config-js/rewrites), updated 2026-12-04, [ESLint Plugin](https://nextjs.org/docs/app/api-reference/config/eslint), updated 2026-11-06, and [How to set a Content Security Policy (CSP) for your Next.js application](https://nextjs.org/docs/app/guides/content-security-policy), updated 2026-11-16.
- FastAPI, [Generating SDKs](https://fastapi.tiangolo.com/advanced/generate-clients/) and [OAuth2 with Password (and hashing), Bearer with JWT tokens](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) for pwdlib only, accessed 2026-12-23. OWASP, [Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) and [Cross-Site Request Forgery Prevention](https://cheatsheetseries.owasp.org/cheatsheets/Cross-Site_Request_Forgery_Prevention_Cheat_Sheet.html), accessed 2026-12-23.
- SQLAlchemy, [Asynchronous I/O (asyncio)](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html), 2.0.59 released 2026-12-04. Alembic, [Tutorial](https://alembic.sqlalchemy.org/en/latest/tutorial.html), PostgreSQL, [SELECT](https://www.postgresql.org/docs/current/sql-select.html) and [LISTEN](https://www.postgresql.org/docs/current/sql-listen.html), accessed 2026-12-23.
- Cloudflare R2, [Presigned URLs](https://developers.cloudflare.com/r2/api/s3/presigned-urls/), updated 2026-11-12, and [Public buckets](https://developers.cloudflare.com/r2/buckets/public-buckets/), updated 2026-12-19. GitHub, [REST API endpoints for repository contents](https://docs.github.com/en/rest/repos/contents), accessed 2026-12-23.
- PostgreSQL, [Date/Time Types](https://www.postgresql.org/docs/current/datatype-datetime.html) and [Date/Time Functions and Operators](https://www.postgresql.org/docs/current/functions-datetime.html), accessed 2026-12-23. Fractional precision, truncation and elapsed-hour arithmetic.
- IETF, [The WebSocket Protocol, RFC 6455 §7.2.3](https://www.rfc-editor.org/rfc/rfc6455.html#section-7.2.3), December 2011. Randomized reconnect backoff.
- Sentry, [Alerts](https://docs.sentry.io/product/monitors-and-alerts/alerts/), updated 2026-12-04, and [Personal Notification Settings](https://docs.sentry.io/product/notifications/notification-settings/), updated 2026-07-07.
- Ruff, [Rules](https://docs.astral.sh/ruff/rules/), Playwright, [Browsers](https://playwright.dev/docs/browsers), and Node.js, [Test runner](https://nodejs.org/api/test.html), accessed 2026-12-23.

### Provider sources

- Stripe, [The Event object](https://docs.stripe.com/api/events/object), [Types of events](https://docs.stripe.com/api/events/types) and [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks), accessed 2026-12-23. The event creation timestamp records whole seconds. The payment proof must check its suitability as the confirmation time.

- Stripe, [Create a Checkout Session](https://docs.stripe.com/api/checkout/sessions/create), [Expire a Checkout Session](https://docs.stripe.com/api/checkout/sessions/expire) and [Idempotent requests](https://docs.stripe.com/api/idempotent_requests), accessed 2026-12-23.
- Postmark, [What is an Idempotency Key?](https://postmarkapp.com/support/article/what-is-an-idempotency-key), updated 2025-09-30, and [Messages API](https://postmarkapp.com/developer/api/messages-api), accessed 2026-12-23. The claim and ten-minute alert follow the [founder’s email safeguard](../idea/tech-spec.md#how-the-hard-parts-work).

### Price sources

- [Postmark Pricing and Free Trial](https://postmarkapp.com/pricing), accessed 2026-12-23.
- Cloudflare, [R2 Pricing](https://developers.cloudflare.com/r2/pricing/), updated 2026-12-15.
- Stripe, [Pricing & Fees](https://stripe.com/pricing), [Testing](https://docs.stripe.com/testing), [Build a payments page](https://docs.stripe.com/payments/checkout) and [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks), accessed 2026-12-23. Test transactions simulate payments.
- Stripe, [Supported currencies](https://docs.stripe.com/currencies#maximum-charge-amounts) and [Create a PaymentIntent](https://docs.stripe.com/api/payment_intents/create), accessed 2026-12-23.
- [GitHub plans and pricing](https://github.com/pricing) and [Sentry Pricing](https://sentry.io/pricing/), accessed 2026-12-23.

## Founder’s story planning decision

The delegated founder chose sequential delivery, straight through within batches, full tests on GitHub for every pull request, and the default defect severity rules with data and security critical. Keep the launch proofs last. The story order and implementation remain unapproved. Orca decision `msg_8bdb6760ef39`, December 23, 2026.

> Confirm REQ-8 AC1 as follows. The result and deletion obligation are recorded immediately at full auction precision. Checkout availability is the first whole UTC second at or after creation as specified in the accepted engineering plan. The payment window is exactly 172,800 seconds from that availability, excluding the deadline. Preserve the two separate unproven provider proofs. The accepted FastAPI lifecycle scope and manual Next.js config check stand.
>
> Authorize one focused story-plan correction under the normal kit flow, then revalidate --steps and refresh the coverage trace. Keep the existing scope and IDs wherever possible. In the owning stories make every approved product outcome testable with a specific case and expected result. Close the trace gaps for admin bid creation/edit/deletion denial, ten-second failure and retry, pending progress and duplicate prevention, keyboard and accessibility, device theme, responsive layout and formatting. Include explicit acceptance checks covering all seven medium findings, six preferences on retry and all other PRD obligations regardless of severity. Reuse shared checks with a clear owner. Account for each of BUG-1 through BUG-31 by story and row, or identify a purely illustrative difference with its reason. Do not treat a link to a mockup or requirement heading as proof.

The founder reviewed the [initial coverage trace](../.pod/memory/stories-coverage-20261224T024444Z.md). The original requirements, [story plan](../stories/) and open `BUG-1` through `BUG-31` are the source for the correction. Preserve the approved PRD, engineering proposal and prototype. Planning only. No product code or tests, prototype or kit changes, backlog closure, service calls, merges or release.

### Founder’s final story matrix decision

Orca decision `msg_2d61f923572a`, December 23, 2026. Add just these four approved assertions to the existing test matrices, in STR-7, STR-13, STR-23, STR-17 and STR-21. Keep earlier rows, story order, IDs, dependencies, approved scope and open backlog intact. No fresh full-plan rewrite or additional polish.

1. STR-7, REQ-6 AC1. Before submission the adjacent guidance states the 100-character query limit and nonnegative USD bounds, up to two decimals and minimum no greater than maximum.
2. STR-13, REQ-7 AC1. Watch and unwatch from lot detail itself. After each action check the same saved state on the card, Watchlist and detail after reload.
3. STR-23, REQ-7 AC1–4 and REQ-8 AC4. At initial unpaid expiry and on retry, an opted-in active seller receives exactly one Unpaid email linking to that order. Opted-out receives zero. Preserve the existing late-payment cases.
4. STR-17 and STR-21, REQ-10 AC2. Use ordinary closes across two auctions with an overlapping bidder. Confirm consistent per-auction pseudonyms across public results, download and independent copy, with no bidder names, emails, account IDs or persistent cross-auction identifier. Local labels like Bidder 1 may repeat.

Keep both Stripe proofs unproven. The separate CI lock proof succeeded on PR #1, job 159020124297. The [revised coverage trace](../.pod/memory/stories-coverage-20261224T025622Z.md) records the four remaining assertions. Planning only. No product changes, tests, external services, kit changes, merge or release.

### Founder’s review and QA decisions

For batch review and batch QA, describe how likely any critical or high finding is in normal use and operation, and whether the business can live with the consequence. Send both answers and the finding to the founder for the rating decision. If the severity check refuses a lower rating, record a real workaround when available and send the finding to the founder when none exists. Orca decision `msg_a73622a461d6`.

A defect that requires a restart or crash at exactly the wrong moment is medium at most unless it can lose or change a bid, payment or auction result. Orca decision `msg_f2a19444924e`.
