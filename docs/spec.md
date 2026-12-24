Chosen tier: Medium
Chosen stack: Next.js with TypeScript, FastAPI with Python, one PostgreSQL database
Chosen host: none yet
Full tests on: GitHub

# Lotline architecture options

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

**Checkout (REQ-8).** Fix the order deadline at 48 hours from order availability. [Stripe Checkout sessions](#provider-sources) last 30 minutes to 24 hours. When the winner opens an order that is still due, reuse its open session. After confirmed expiry, issue a replacement on request for the same order, amount and deadline. Serialize creation per order and reuse a Stripe idempotency key for retries of each creation attempt. Reconcile an uncertain or completed session before offering another payment.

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
- Identify the sender, support contact, initial admin and alert recipients with `MAIL_FROM`, `SUPPORT_EMAIL`, `ADMIN_EMAIL` and the Sentry alert destination.
- Supply `POSTMARK_API_TOKEN`, test-only `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET`.
- Supply `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` and `R2_PUBLIC_BASE_URL`. Keep backups inaccessible through the public photo URL.
- Supply `SENTRY_DSN_API`, `SENTRY_DSN_WEB`, `FINGERPRINT_REPO` and `FINGERPRINT_REPO_TOKEN`.
- The deployment operator provides `DATABASE_URL` and generates persistent `SEAL_KEY` and `CSRF_SECRET` separately for each environment.

## Assumptions

- Capacity and migration hours are planning estimates until the target environment passes the published proofs.
- The pilot has at most 10,000 monthly emails including retries accepted by the provider.
- Combined R2 use stays within 10 GB-month, one million Class A and ten million Class B operations monthly, including backups. Reprice as photos and retained copies grow.
- The 100,000-listing proof uses generated fixtures and does not predict pilot photo volume.
- Monitoring stays within included usage and a single Medium operator can route alerts to the team within five minutes.
- Standard test checkout, public repository use and the selected open-source stack add no subscription beyond the listed services. CI overages and paid add-ons are excluded.
- The approved $1,000,000 ceiling assumes hosted USD test cards can settle 100,000,000 cents. Stripe’s [card limits and general API example](#price-sources) differ at nine digits in cents. Include this edge in the payment proof without reducing the approved ceiling.
- Keep this checkout’s worktrees, Docker project and database isolated. Reserve port 54329 and ports 25000–26999 for the other build.

## Sources

### Stack sources

- Founder, [Tech spec for verifiable live auctions](../idea/tech-spec.md), 2026-12-17. Stack versions, supporting libraries, worker, migration estimates and service choices. [Lotline requirements](prd.md), approved 2026-12-23, supersede its deployment and auction assumptions.
- Next.js, [Next.js 16.5](https://nextjs.org/blog/next-16-5), 2026-12-02, [Upcoming Next.js December Security Release](https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026), updated 2026-12-15, and [Project structure and organization](https://nextjs.org/docs/app/getting-started/project-structure), updated 2026-07-21.
- FastAPI, [Release Notes](https://fastapi.tiangolo.com/release-notes/) for 0.168.4, 2026-12-21, [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/) and [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/), both accessed 2026-12-23.
- [Procrastinate documentation](https://procrastinate.readthedocs.io/en/stable/), accessed 2026-12-23. PostgreSQL task storage, retries, locks and periodic work.
- PostgreSQL, [Explicit Locking](https://www.postgresql.org/docs/current/explicit-locking.html), [Date/Time Functions and Operators](https://www.postgresql.org/docs/current/functions-datetime.html), [NOTIFY](https://www.postgresql.org/docs/current/sql-notify.html) and [Preferred Index Types for Text Search](https://www.postgresql.org/docs/current/textsearch-indexes.html), accessed 2026-12-23.

### Provider sources

- Stripe, [Create a Checkout Session](https://docs.stripe.com/api/checkout/sessions/create), [Expire a Checkout Session](https://docs.stripe.com/api/checkout/sessions/expire) and [Idempotent requests](https://docs.stripe.com/api/idempotent_requests), accessed 2026-12-23.
- Postmark, [What is an Idempotency Key?](https://postmarkapp.com/support/article/what-is-an-idempotency-key), updated 2025-09-30, and [Messages API](https://postmarkapp.com/developer/api/messages-api), accessed 2026-12-23. The claim and ten-minute alert follow the [founder’s email safeguard](../idea/tech-spec.md#how-the-hard-parts-work).

### Price sources

- [Postmark Pricing and Free Trial](https://postmarkapp.com/pricing), accessed 2026-12-23.
- Cloudflare, [R2 Pricing](https://developers.cloudflare.com/r2/pricing/), updated 2026-12-15.
- Stripe, [Pricing & Fees](https://stripe.com/pricing), [Testing](https://docs.stripe.com/testing), [Build a payments page](https://docs.stripe.com/payments/checkout) and [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks), accessed 2026-12-23. Test transactions simulate payments.
- Stripe, [Supported currencies](https://docs.stripe.com/currencies#maximum-charge-amounts) and [Create a PaymentIntent](https://docs.stripe.com/api/payment_intents/create), accessed 2026-12-23.
- [GitHub plans and pricing](https://github.com/pricing) and [Sentry Pricing](https://sentry.io/pricing/), accessed 2026-12-23.
