# Tech spec: Verifiable live auctions

Dec 17, 2026 · @Allan Pasco

Chosen tier: Medium

Chosen stack: Next.js front end, FastAPI (Python) API, PostgreSQL

Chosen host: Render

Full tests on: GitHub

This is the tech spec for the PRD *Verifiable live auctions*, written in pod-works’s `docs/spec.md` format so a founder can bring it in as an existing spec. The four lines above are the picks pod-works reads. The founder can change any of them, and the spec role then rewrites what that change affects. Saved as `docs/spec.md`, this document drops its title and keeps everything from the four lines down. The rules files and release keys near the end go in their own files.

## Tiers

Simple is recommended: one Rails app and one PostgreSQL database meet every requirement in the PRD, including its load targets.

| Tier | Architecture | Stack | Capacity | Build time | Monthly cost |
| --- | --- | --- | --- | --- | --- |
| Simple | monolith, layered (one app, folders by job) | Rails 8.1, Hotwire, PostgreSQL | About 1,000 concurrent users, incl. 1,000 watching one auction at 50 bids a second | 17–68 AI hours (34 stories) | About $109 |
| Medium | front end + back-end API, layered or feature folders | Next.js front end, FastAPI (Python) API, PostgreSQL | As Simple, with the front end deployed on its own | 23–92 AI hours (46 stories) | About $134 |
| Complex | services split by product area, domain-driven (each service owns its data, a bounded context) | Rails 8.1 services, Next.js front end, PostgreSQL per service, message broker | 10,000+ concurrent users, with each service scaled on its own | 35–140 AI hours (70 stories) | About $458 plus broker (estimate, no source) |

Rails 8.1 fits this product because background jobs, live updates and caching all run on the one PostgreSQL database (Solid Queue, Solid Cable and Solid Cache), so the auction’s hardest parts need no extra service.

### Simple: one app

1. **Stack, parts, hosting.** One Rails 8.1 codebase on Render, run as a web service (pages, forms, live updates over WebSocket) and a background worker (closes, email, publishing, backups). Both use one PostgreSQL database, which also holds the job queue, live-update messages and cache. Photos go to Cloudflare R2.
2. **Handles.** About 1,000 concurrent users on one 2 GB web instance, including the PRD’s 1,000 watchers and 50 bids a second at one auction’s close. Data runs into millions of bids, and storage grows at $0.30 per GB. It suits a team of one to three. It is outgrown when three web instances can no longer answer 95% of bids within 500 ms, or when a second team needs its own deploys.
3. **Build and cost.** 34 stories at 30 minutes to 2 hours each: 17–68 AI hours. Monthly: Render Pro workspace $25, web $25, worker $25, database $19, Postmark $15, and R2, Sentry and Stripe test mode at $0. About $109, plus preview environments while pull requests are open.
4. **Moving up.** Medium’s back end is FastAPI, so moving up rewrites it in Python. The database schema, the bid log format, the verifier and its test vectors carry over; the Ruby code does not. About 40–80 AI hours (estimate).

### Medium: front end and back end

1. **Stack, parts, hosting.** A Next.js front end and a FastAPI (Python) API using SQLAlchemy and Alembic, deployed as separate Render web services. A Procrastinate worker runs closes, email, fingerprint publishing and backups, and keeps its queue in the same PostgreSQL database as the app. The API pushes live updates over WebSocket. FastAPI’s own example holds connections in one process, so updates are fanned out across instances with PostgreSQL LISTEN/NOTIFY.
2. **Handles.** The same load as Simple. It suits a front-end team and a Python back-end team shipping on their own schedules. Python has no equivalent of Rails’ built-in sign-in, uploads, mail and rate limits, so the team writes and owns more of that code. Procrastinate is asking for more maintainers, which is a risk to watch. It is outgrown when one area, such as bidding, needs to scale or deploy apart from the rest.
3. **Build and cost.** 46 stories: 23–92 AI hours. Monthly: Render Pro workspace $25, front end $25, API $25, worker $25, database $19 and Postmark $15. About $134, with R2, Sentry and Stripe test mode at $0.
4. **Moving up.** Split the FastAPI back end into services by product area, give each its own database and add a message broker: about 50–100 AI hours (estimate).

### Complex: services by product area

1. **Stack, parts, hosting.** Six Rails 8.1 services on Render, each owning its data in its own PostgreSQL database. Accounts owns users, sessions and invites. Catalog owns listings, photos and search. Auctions owns bids, timing, closes and the bid log. Payments owns orders and payment events. Notifications owns email. Verification owns publishing fingerprints. A message broker carries events between them, a gateway routes requests, a Next.js front end serves pages, and Sentry Team monitors all of them.
2. **Handles.** 10,000+ concurrent users, with Auctions scaled apart from the rest. It suits several teams. It is outgrown only by multi-region needs.
3. **Build and cost.** 70 stories: 35–140 AI hours. Monthly: 6 services $150, 3 workers $75, 6 databases $114, front end $25, gateway $25, Pro workspace $25, Postmark $15 and Sentry Team $29. About $458, plus the message broker (estimate, no source).
4. **Moving up.** This is the top tier.

### Recommendation

Simple. Nothing in the PRD needs parts that deploy separately, and one web instance with one worker meets its load targets. Move up when a measurable trigger fires: with three web instances, 95% of bids no longer answer within 500 ms at an auction’s close, or a second team needs to ship the front end on its own.

**Chosen: Medium.** Compared with Simple, it adds 6–24 AI hours of build time and $25 a month. In return, a front-end team and a Python back-end team can ship on their own schedules.

## Picks for Medium

The founder may replace any pick. Prices are monthly, from the dated pages in Sources.

| Pick | Choice | Why | Monthly | Alternatives |
| --- | --- | --- | --- | --- |
| Front end | Next.js 16.5 (App Router) in TypeScript, on Node.js LTS | Pages render on the server for fast first loads (Must-haves: speed). Client components handle bidding and live updates. | $0 | Remix; SvelteKit |
| API | FastAPI 0.168 on Python 3.14, with SQLAlchemy 2, Alembic and Pydantic | The founder’s choice. Typed request and response models, async WebSockets for REQ-5, and Alembic for reversible migrations | $0 | Django with Channels; a Rails 8.1 API |
| Jobs | Procrastinate, with its queue in PostgreSQL | Email, payment events, photo variants, fingerprint publishing and nightly backups, with periodic tasks and locks and no extra service. Closes run in the worker’s own loop. | $0 | Celery or arq, each of which needs Redis |
| Host | Render: Pro workspace, front end 1c-2g, API 1c-2g, worker 1c-2g, Postgres 0.5c-1g | Preview environment per pull request, zero-downtime deploys gated on a health check, a pre-deploy command for migrations, one-click rollback, 7 days of point-in-time recovery | $119 | Fly.io; a VPS with Docker Compose (cheaper, more upkeep) |
| Payments | Stripe, test mode only | PRD REQ-8: no real money in the first version | $0 (estimate, no source) | Paddle; Adyen test accounts |
| Email | Postmark Basic, 10,000 emails | PRD REQ-7 | $15 | Resend; Amazon SES |
| Photo storage | Cloudflare R2, through presigned uploads to its S3-compatible API | PRD REQ-2. 10 GB free, then $0.015 per GB, no egress fees. A Render disk would turn off zero-downtime deploys. | $0 at pilot size | Amazon S3 |
| Error tracking | Sentry Developer, with its Python and Next.js SDKs | Must-have: error alerts within 5 minutes | $0 (Team plan $29) | Honeybadger |
| Fingerprint copy | A public GitHub repository, one commit per closed auction | PRD REQ-10 AC7: a copy outside the app | $0 (estimate, no source) | A public feed on another domain |

Total for the pilot: about $134 a month.

Python 3.14 rather than 3.15: 3.15 came out on October 9, 2026, and some libraries this app uses may not ship wheels for it yet. Move to 3.15 once they do. Take the Next.js security release of December 15, 2026, on the 16.5 line. Procrastinate is asking for more maintainers. If it stalls, Celery with a Redis instance is the fallback.

### Founder-only settings

Production refuses to start until each is set.

- `APP_HOST`: the front end’s domain.
- `API_HOST`: the API’s public domain, used for live updates and Stripe webhooks.
- `MAIL_FROM` and `SUPPORT_EMAIL`: the sender and support addresses.
- `ADMIN_EMAIL`: the first admin’s email.
- `POSTMARK_API_TOKEN`.
- `STRIPE_SECRET_KEY` and `STRIPE_WEBHOOK_SECRET` (test mode keys).
- `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET` and `R2_PUBLIC_BASE_URL`.
- `SENTRY_DSN_API` and `SENTRY_DSN_WEB`.
- `FINGERPRINT_REPO` (owner/name) and `FINGERPRINT_REPO_TOKEN`.

Render generates `SEAL_KEY`, which encrypts bid seals until the close, and `CSRF_SECRET`, and supplies `DATABASE_URL`. The founder never types them.

## Engineering: Medium

A Next.js front end and a FastAPI API run as separate Render web services, and a Python worker runs closes and background jobs. All three share one PostgreSQL database. The browser talks to the front end only, except for the public live-update stream, which it reads straight from the API.

### Architecture diagram

```mermaid
flowchart LR
  browser["Browser"]
  subgraph hosted["Render"]
    web["Front end: Next.js 16.5, server and client components"]
    api["API: FastAPI on Python 3.14, REST and WebSocket"]
    worker["Worker: closer loop and Procrastinate tasks"]
    db[("PostgreSQL: app data, bid log, sessions, job queue")]
  end
  r2[("Cloudflare R2: photos, nightly backups")]
  stripe["Stripe, test mode"]
  postmark["Postmark"]
  github["GitHub: public fingerprint repository"]
  sentry["Sentry"]
  browser -- "pages and /api calls (HTTPS, session cookie)" --> web
  web -- "/api rewrites and server-side fetches (private network)" --> api
  api -- "public live updates (WebSocket)" --> browser
  browser -- "photo upload to a presigned URL (HTTPS)" --> r2
  api -- "SQL: bids under a row lock, NOTIFY on commit" --> db
  db -- "LISTEN: auction events to every API instance" --> api
  worker -- "SQL: closes, reveals, job queue" --> db
  worker -- "photo variants, nightly backup" --> r2
  api -- "Checkout session" --> stripe
  stripe -- "payment events (webhook)" --> api
  worker -- "email" --> postmark
  worker -- "final fingerprint (commit)" --> github
  web -- "errors" --> sentry
  api -- "errors" --> sentry
  worker -- "errors" --> sentry
```

### Code structure

One repository holds both apps. The API follows FastAPI’s Bigger Applications layout (`main.py`, `dependencies.py`, `routers/`), with domain packages added for the rules so routers stay thin. The front end keeps `app/` for routes only, grouped by area, and its shared code in `components/` and `lib/`. That is one of the layouts the Next.js project structure guide describes.

```
web/                       Next.js front end (TypeScript)
  app/                     Routes only: page, layout, loading, error and route files
    (public)/              Browse, search, auction and verify pages
    (account)/             Sign-in, invite sign-up, settings, watchlist
    (sell)/                Listing forms
    admin/                 Admin pages
  components/              Shared UI
  lib/api.ts               The one typed API client, generated from the API's OpenAPI schema
  lib/live.ts              The WebSocket connection, reconnect and catch-up
  lib/format.ts            Prices and times as the PRD's REQ-13 shows them
  lib/env.ts               Settings, checked at start
  lib/verify/              The verifier, shared with tools/verifier
  e2e/                     Playwright tests in Chromium
  next.config.ts           Rewrites /api to the API over Render's private network
api/                       FastAPI back end (Python)
  app/
    main.py                Creates the app and includes the routers, nothing else
    dependencies.py        Current user, admin check, CSRF check, rate limits, database session
    settings.py            Settings from the environment; refuses to start if one is missing
    routers/               HTTP and WebSocket endpoints, one module per resource; thin
    auctions/              The auction rules as plain Python: bidding, price, extension, closing
    log/                   The chained bid log: entries, fingerprints, seals, reveals
    accounts/              Invites, passwords, sessions, email confirmation
    payments/              Stripe Checkout and webhook handling
    notify/                Notification rows and email through Postmark
    db/                    SQLAlchemy models and the engine; no business rules
    worker.py              Worker entry point: the closer loop plus Procrastinate tasks
  alembic/versions/        Every schema change, with an upgrade and a downgrade
  tests/                   pytest: rules, endpoints, permissions, jobs, concurrency
tests/vectors/             Shared price and verifier test vectors for Python and JavaScript
tools/verifier/            Standalone verifier: node verify.mjs auction-log.json
load/                      k6 scripts for the published load tests
render.yaml                Render Blueprint: front end, API, worker, database, previews
```

The path of one bid through the code:

1. The bid form, a client component, posts to `/api/auctions/{id}/bids` on the front end’s own host, with the session cookie and a CSRF header.
2. Next.js rewrites the call to the API over Render’s private network.
3. `routers/bids.py` resolves the current user through `dependencies.py` (signed in, email confirmed), checks the CSRF token and the bid rate limit, and calls `auctions.bidding.place`.
4. Inside one transaction, `place` locks the auction row, reads the database clock and checks the rules. It saves the bid and its sealed log entry, recomputes the leader and price with `auctions.price`, extends the end if the bid fell in the last two minutes, inserts the outbid notification row and issues `NOTIFY auction_events`.
5. PostgreSQL delivers the notification only when the transaction commits. Every API instance’s LISTEN connection receives it and sends it to that instance’s viewers of the auction.
6. A Procrastinate task, deferred after the commit, sends the outbid email.
7. The API returns the receipt, and the bid form shows it.

### Data model

All tables live in one PostgreSQL database, alongside Procrastinate’s job tables. SQLAlchemy models in `api/app/db/` define them, and Alembic migrations create them. Money is stored as whole cents in `bigint` columns ending in `_cents`. Times are stored as `timestamptz` in UTC.

| Table | Holds | Key rules |
| --- | --- | --- |
| users | Email, display name, password hash, email confirmed at, admin flag, suspended at | Unique email and display name. Deleting an account clears personal fields and unlinks its bidder numbers. |
| sessions | Token hash, user, device, expires at | Expires after 30 days. Deleted at sign-out. Only the hash of the token is stored. |
| invites | Email, token hash, used at, expires at | Single use, valid 7 days |
| listings | Seller, title, description, category, starting price, photo keys, search vector | Editable only until the first bid. A GIN index on the search vector serves REQ-6. |
| auctions | Listing, status, starts at, ends at, current price, leading bid, bid count, closed at | Its row is locked for every bid and for the close |
| auction\_bidders | Auction, user, bidder number | Unique per auction. The user link is cleared when an account is deleted. |
| bids | Auction, bidder number, maximum, sequence, client token, receipt code | Unique sequence per auction. A unique client token per user and auction stops double submits. |
| bid\_seals | Bid, salt (encrypted with `SEAL_KEY`), revealed at | The salt is revealed only at the close |
| log\_entries | Auction, sequence, kind, payload, previous fingerprint, fingerprint | Append-only: a database trigger refuses UPDATE and DELETE. Unique sequence per auction. |
| watches | User, auction | One per pair |
| notifications | User, kind, subject, claimed at, sent at | One per user, kind and subject, so each email goes out once |
| orders | Auction, buyer, seller, final price, fee, seller amount, status, Stripe session, paid at | One per sold auction |
| payment\_events | Stripe event ID, type, processed at | Unique event ID, so a repeated event is processed once |
| ratings | Order, rater, rated user, stars, comment, removed by | One per order and rater |
| admin\_actions | Admin, action, target, reason | Append-only, enforced by the same trigger as log\_entries |
| published\_fingerprints | Auction, final fingerprint, commit SHA, published at | One per closed auction |
| rate\_limits | Key, minute, count | One row per key and minute, counted with an upsert, so limits hold across instances without Redis |
| worker\_heartbeats | Worker, last seen | Updated every 10 seconds; the API reports a stale worker to Sentry |

### How the hard parts work

Each part below names the PRD requirement it serves. Business rules live in `api/app/auctions/` and `api/app/log/`.

- **Simultaneous bids (REQ-3, REQ-4).** Every bid locks the auction’s row (`with_for_update()` in SQLAlchemy) inside one transaction, so bids on one auction run one at a time while other auctions are unaffected. Time checks use the database clock (`clock_timestamp()`), never a server’s, so every instance agrees on the end. A form’s client token makes a double-click count once.
- **Price (REQ-3).** `auctions/price.py` is a pure function from the list of maximums to the leader and price, applying the increment table, the earlier-bid tie rule and the leader’s cap. The browser verifier runs the same rules in JavaScript. pytest and Node’s test runner both run the shared vectors in `tests/vectors/`, so the two cannot drift apart.
- **Extensions (REQ-4).** A bid accepted when the database clock is within 2 minutes of the end sets the end to 2 minutes after that bid and adds an extended entry to the log, in the same transaction.
- **Closing on time (REQ-4).** The worker runs a closer loop every 250 ms. It selects live auctions whose end has passed by the database clock with `FOR UPDATE SKIP LOCKED` and closes each in its own transaction, only if it is still live. Closing records the winner, reveals the seals, creates the order, inserts the notification rows, defers the fingerprint task and issues `NOTIFY`. The loop reads the database, not a schedule, so a restart loses nothing: its first pass closes anything overdue. Two workers are safe too, because `SKIP LOCKED` gives each auction to one of them.
- **Live updates (REQ-5).** `/ws/auctions/{id}` on the API is public and read-only, and it accepts only connections whose Origin is `APP_HOST`. FastAPI’s own WebSocket example keeps connections in one process, so each API instance holds its own sockets plus one LISTEN connection that relays `auction_events` to them. Messages carry only the price, end time and bid count. `lib/live.ts` reconnects with backoff, shows “Reconnecting” and fetches the current state on reconnect. The viewer’s own status comes from their own bids, fetched through `/api`.
- **Payments (REQ-8).** The winner pays through a Stripe Checkout session in test mode. The webhook on `API_HOST` reads the raw body, verifies Stripe’s signature, stores the event ID under a unique index and defers a Procrastinate task. Stripe can deliver an event more than once and in any order, so a repeated ID is skipped, and state changes depend on what the order currently records. Fees are worked out in whole cents, rounding half up.
- **Verification (REQ-10).** Each log entry’s fingerprint is SHA-256 of the previous fingerprint plus the entry’s canonical JSON (sorted keys, no spaces). A seal is SHA-256 of the maximum in cents and a 32-byte random salt. At the close, a reveal entry publishes each maximum with its salt. The receipt is the bid’s sequence number plus the first 12 characters of its entry’s fingerprint. Python computes fingerprints with `hashlib`. The verifier in `web/lib/verify/` runs in the browser with Web Crypto and, unchanged, under Node in `tools/verifier/`. A Procrastinate task commits each closed auction’s final fingerprint and log to the public repository and does nothing if the file already exists.
- **Email once (REQ-7).** The event that causes an email inserts its `notifications` row in the same transaction. The send task claims the row by setting `claimed_at` only where it is empty, sends, then records `sent_at`. If Postmark refuses the send, the task clears the claim so a retry can send. A claim older than 10 minutes with no `sent_at` raises an alert and is never resent automatically, so no one gets an email twice.
- **Sign-in (REQ-1).** Sessions live on the server: a random 32-byte token in an HttpOnly, Secure, SameSite=Lax cookie on `APP_HOST`, with only its hash stored. Every call reaches the API through the front end’s `/api` rewrites, so the cookie stays first-party and no cross-origin requests are needed. Passwords are hashed with Argon2 through pwdlib, which FastAPI’s security tutorial recommends. Every state-changing call carries a CSRF token header that the API checks against `CSRF_SECRET`.
- **Photos (REQ-2).** The API checks type and size, then issues a presigned upload URL for a private R2 path. A Procrastinate task makes WebP variants with Pillow (HEIC through pillow-heif) and writes them to the public path that `R2_PUBLIC_BASE_URL` serves.

### Production practices

What is done before real users arrive, and with which tool.

- **Configuration and secrets.** `api/app/settings.py` loads settings from the environment and stops the API and worker from starting when any founder-only setting is missing or empty, with no placeholder values. `web/lib/env.ts` does the same for the front end. Secrets are marked `sync: false` in `render.yaml`, so no value is in the repository. Preview environments get test values from the Blueprint.
- **Errors, logging and monitoring.** Sentry’s Python SDK reports errors from the API and worker, `@sentry/nextjs` reports them from the front end, and an alert rule emails the team within 5 minutes. Logs go to standard output as structured JSON, with request IDs and user IDs but no emails or names, and show in Render’s log view. Render polls `/healthz` on the front end and the API, and the API’s check includes the database. Render has no health checks for workers, so the API reports a worker heartbeat older than 30 seconds to Sentry.
- **Data.** Every Alembic revision has a working downgrade. CI runs upgrade, downgrade and upgrade again on a fresh database. Render’s pre-deploy command on the API runs `alembic upgrade head`. Every change adds before it removes (expand, then contract), so the previous release runs on the new schema. Render keeps 7 days of point-in-time recovery, and a nightly Procrastinate task writes a `pg_dump` to R2. A monthly task restores the latest dump into a scratch database and runs the verifier on every closed auction. `./release` also takes a backup before each release.
- **Security.** Server-side sessions, Argon2 password hashes and CSRF tokens, as under Sign-in. Every endpoint on user data depends on `current_user` and filters by it, and the admin router depends on `require_admin` for all its routes. Pydantic models check input with the PRD’s length limits. Uploads are checked for type and size before the upload URL is issued, and again when Pillow opens them. The front end sets security headers and a Content Security Policy. Dependabot opens weekly updates, and pip-audit, npm audit and Ruff’s security rules run in CI.
- **Tests.** pytest with an async HTTP client covers the rules, endpoints, every permission and cross-account probe, and each task run twice. Concurrency tests fire parallel bids at a real PostgreSQL database. The shared vectors run in pytest and in Node’s test runner. Playwright runs the browser tests in Chromium. The k6 load tests run for the published proof tests, not on every pull request.
- **Deploy and rollback.** Render deploys `main` once CI passes. The API runs migrations in its pre-deploy step, and the front end and API take traffic only after their health checks pass. The worker restarts on deploy, and its closer loop catches anything that came due meanwhile. Each pull request gets a preview environment with its own database. The front end, API and worker ship from the same commit. Rolling back is one click per service on its Events page and does not revert the database, so the API keeps each endpoint backward-compatible for one release.

## Baseline for Story 0

The stories role copies this section into `stories/STR-0.md`. This is a full-stack app, so it covers both the web and the back-end baselines.

- **App.** One repository with `web/`, a Next.js 16.5 app in TypeScript, and `api/`, a FastAPI app on Python 3.14 managed with uv, which FastAPI’s docs use for installs. `bin/setup` installs both and creates the development database.
- **`checks/test`.** Runs the full suite: `uv run pytest` in `api/`, `npm --prefix web run test:e2e` (Playwright) and `node --test tools/verifier tests/vectors`. It reads the `Full tests on:` line in `docs/spec.md` every time it runs. When that line says `Full tests on: this computer` and `GITHUB_ACTIONS` is `true`, it skips the Playwright tests and prints “Slow tests skipped on GitHub; they run on this computer before each merge.” Only the founder changes that line.
- **Full regression for batch QA.** `checks/test`.
- **`checks/lint`.** `uv run ruff check` and `uv run ruff format --check` in `api/`, `npm --prefix web run lint` (ESLint), `uv run pip-audit`, `npm --prefix web audit --audit-level=high` and `bin/rules`, which runs the rules files’ checks.
- **`checks/types`.** `uv run mypy --strict app` in `api/`, `npm --prefix web run typecheck` (`tsc --noEmit`), and a check that `web/lib/api.ts` matches the API’s current OpenAPI schema.
- **Browser engine.** Chromium only, headless. It is set once in `web/playwright.config.ts` from `PLAYWRIGHT_BROWSER` (default `chromium`), and local QA and CI both use it. The PRD asks for automated tests in no other engine. The project README documents the setting.
- **Back end.** The OpenAPI check above is the API contract test, and integration tests pin the JSON shape of the public bid log, which the verifier depends on. CI runs Alembic upgrade, downgrade and upgrade on a fresh PostgreSQL service, and Render runs `alembic upgrade head` at deploy in the API’s pre-deploy step. `/healthz` is the health check on both web services.
- **Deploy settings.** `render.yaml` defines the front end (`npm run start`), the API (`fastapi run`) with `alembic upgrade head` as its pre-deploy command, the worker (`python -m app.worker`) and the database, with `/healthz` health checks, the front end’s private-network link to the API, deploys only after CI checks pass, and an automatic preview environment for every pull request. `api/app/settings.py` and `web/lib/env.ts` come in this story too.
- **Seeds.** `uv run python -m app.seed` creates the first admin from `ADMIN_EMAIL` and sample auctions for development. `uv run python -m app.seed --load-test` creates 100,000 listings for the search and load tests.

## Rules files and release keys

These three files sit outside `docs/spec.md`. Save each exactly as shown.

### rules/fastapi.md

```markdown
# Rules: FastAPI

Based on FastAPI's Bigger Applications layout and this project's PRD. A reviewer checks each rule against the diff.

## Layers
1. Routers parse input with Pydantic models, call one function in a domain package, and return a response model. They hold no SQL with business conditions beyond filtering by the current user.
2. Auction rules live only in `app/auctions/`. Log building, sealing and revealing live only in `app/log/`.
3. Every write to `bids`, `auctions` or `log_entries` happens in `auctions.bidding.place` or `auctions.closing.close`, in one transaction that holds the auction's row lock.
4. `app/db/` holds models and the engine only, with no business rules.
5. Every Procrastinate task gives the same result when run twice.

## Data
6. Money is whole cents in `BigInteger` columns ending `_cents`. No `Float` or `Numeric` money columns.
7. Auction time checks use the database clock (`auctions.clock.db_now`), never `datetime.now()`.
8. Schema changes only through new Alembic revisions with a working downgrade. Never edit a revision already merged to `main`. Drop a column only in a release after the code stops using it.
9. No code updates or deletes rows in `log_entries` or `admin_actions`.

## Access and settings
10. Every endpoint that reads or changes a user's data depends on `current_user` and filters by it, or sits on the admin router, which depends on `require_admin`.
11. Read environment variables only in `app/settings.py`.
12. Send email only by inserting a notification row. Never call Postmark from a router.

## Async
13. No blocking calls in async endpoints. Database access uses the async session, and image work runs in Procrastinate tasks.

## Errors
14. Catch named exceptions only. Each handler re-raises, returns a defined error response, or reports to Sentry.

## Enforced by CI
- Ruff, `uv run ruff check` with the `S` (security), `B` (bugbear), `ASYNC` and `DTZ` rule sets, and `uv run ruff format --check`.
- mypy in strict mode, `uv run mypy --strict app`.
- pip-audit, `uv run pip-audit`, failing on any package with a known vulnerability.
- An Alembic round trip in CI: upgrade, downgrade and upgrade on a fresh database (rule 8).
- `bin/rules`, which lists files with `git ls-files --cached --others --exclude-standard` and fails when:
  - a model or migration declares a `Float` or `Numeric` column ending `_cents` (rule 6);
  - `datetime.now(` or `datetime.utcnow(` appears in `app/auctions/` (rule 7);
  - `os.environ` or `os.getenv` appears outside `app/settings.py` (rule 11);
  - `postmark` is imported in `app/routers/` (rule 12);
  - `UPDATE log_entries`, `DELETE FROM log_entries`, `UPDATE admin_actions` or `DELETE FROM admin_actions` appears, or `.delete(` is called on `LogEntry` or `AdminAction` (rule 9);
  - a bare `except:` or `except Exception:` appears in `app/` (rule 14).
- A database trigger refuses UPDATE and DELETE on `log_entries` and `admin_actions` (rule 9), and a test checks it.

Reviewers check rules 1 to 5, 10 and 13.
```

### rules/nextjs.md

```markdown
# Rules: Next.js

Based on the Next.js project structure guide and this project's PRD. A reviewer checks each rule against the diff.

## Layers
1. `app/` holds routes only: page, layout, loading, error and route files. Shared code lives in `components/` and `lib/`.
2. Every call to the API goes through `lib/api.ts`, the client generated from the API's OpenAPI schema.
3. Pages are server components by default. Use `'use client'` only where a component needs state, events or the live connection.
4. The live connection lives only in `lib/live.ts`, and verification only in `lib/verify/`.
5. No business rules in the front end. Prices, increments, end times and permissions come from the API. The verifier recomputes them only to check a closed auction's log.

## Data and display
6. Money arrives in cents. Format money and times only in `lib/format.ts`.
7. Read environment variables only in `lib/env.ts`.

## Errors
8. Failed actions show the shared "That didn't go through. Try again." message and keep the form's input. A bid shows a receipt only after the API accepts it.

## Enforced by CI
- ESLint with the Next.js config, `npm run lint`.
- TypeScript in strict mode, `tsc --noEmit`.
- npm audit at high severity, `npm audit --audit-level=high`.
- The generated-client check: `lib/api.ts` must match the API's OpenAPI schema (rule 2).
- `bin/rules` fails when:
  - `fetch(` appears with an `/api/` path outside `lib/api.ts` (rule 2);
  - `new WebSocket(` appears outside `lib/live.ts` (rule 4);
  - `Intl.NumberFormat`, `Intl.DateTimeFormat` or `toFixed(` appears outside `lib/format.ts` (rule 6);
  - `process.env` appears outside `lib/env.ts` and `next.config.ts` (rule 7).

Reviewers check rules 1, 3, 5 and 8.
```

### release.config

```
release.deploy=no
release.migrations=api/alembic/versions/*.py
release.backup=bin/backup
release.deployed_commit=bin/deployed-commit
release.live_check=bin/live-check
release.wait_minutes=20
```

- `bin/backup` runs the backup task as a Render one-off job on the worker and waits until the dump is in R2.
- `bin/deployed-commit` prints the commit from `https://$API_HOST/version`, which returns Render’s `RENDER_GIT_COMMIT`, and fails if the front end reports a different one.
- `bin/live-check` fails unless both `/healthz` checks answer 200 and the newest closed auction passes verification.
- `release.deploy` stays `no`, because the founder has not asked `./release merge` to wait for the deploy. Render deploys are set up either way.

## Assumptions

- The founder chose Medium with a FastAPI back end over the recommended Simple tier with Rails.
- The founder named no host, so Render is a recommendation.
- The founder gave no budget. The pilot costs about $134 a month.
- Founder-only settings stay pending until the founder supplies them.
- Stripe is the payment provider, in test mode only. The PRD left the provider to the spec.
- Final fingerprints go to a public GitHub repository, answering the PRD’s open question 2.
- `Full tests on: GitHub` stands until the founder changes it.
- Python stays on 3.14 until this app’s libraries ship wheels for 3.15.
- Capacity figures are estimates until the published load test runs.
- Story counts of 34, 46 and 70 are estimates from the PRD’s 13 requirements and 7 journeys.

## Sources

1. Render, [Pricing](https://render.com/pricing). No date shown; accessed 2026-12-17.
2. Render, [How Render handles zero-downtime deploys](https://render.com/articles/how-render-handles-zero-downtime-deploys). 2026-04-01.
3. Render Docs, [Deploying on Render](https://render.com/docs/deploys) (pre-deploy command, health checks for web services). Accessed 2026-12-17.
4. Render Docs, [Preview Environments](https://render.com/docs/preview-environments). Accessed 2026-12-17.
5. Render, [Git to Production on a Managed Platform](https://render.com/articles/git-to-production-managed-platform) (rollbacks). Accessed 2026-12-17.
6. FastAPI, [Release Notes](https://fastapi.tiangolo.com/release-notes/) (0.168.3). 2026-12-17.
7. FastAPI, [Bigger Applications - Multiple Files](https://fastapi.tiangolo.com/tutorial/bigger-applications/). Accessed 2026-12-18.
8. FastAPI, [OAuth2 with Password (and hashing), Bearer with JWT tokens](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) (pwdlib with Argon2). Accessed 2026-12-18.
9. FastAPI, [WebSockets](https://fastapi.tiangolo.com/advanced/websockets/). Accessed 2026-12-18.
10. Next.js, [Next.js 16.5](https://nextjs.org/blog/next-16-5). 2026-12-02.
11. Next.js, [Upcoming Next.js December Security Release](https://nextjs.org/blog/upcoming-nextjs-security-release-december-2026). 2026-12-01.
12. Next.js Docs, [Project structure and organization](https://nextjs.org/docs/app/getting-started/project-structure). Updated 2026-07-21.
13. Python, [Python 3.15.0](https://www.python.org/downloads/release/python-3150/). 2026-10-09.
14. PyPI, [procrastinate](https://pypi.org/project/procrastinate/) (3.5.3). Accessed 2026-12-18.
15. Procrastinate, [Documentation](https://procrastinate.readthedocs.io/). Accessed 2026-12-18.
16. Procrastinate, [Launch a task periodically](https://procrastinate.readthedocs.io/en/stable/howto/advanced/cron.html). Accessed 2026-12-18.
17. Stripe Docs, [Receive Stripe events in your webhook endpoint](https://docs.stripe.com/webhooks). Accessed 2026-12-17.
18. Cloudflare, [R2](https://www.cloudflare.com/developer-platform/products/r2/) pricing. Accessed 2026-12-17.
19. Postmark, [Pricing](https://postmarkapp.com/pricing). No date shown; accessed 2026-12-17.
20. Sentry, [Pricing](https://sentry.io/pricing/). No date shown; accessed 2026-12-17.
21. Ruby on Rails blog, [Rails Versions 8.0.5.2 and 8.1.4.1 have been released](https://rubyonrails.org/blog). 2026-11-04.
22. Ruby on Rails blog, [New Rails releases and end of support announcement](https://rubyonrails.org/2025/10/29/new-rails-releases-and-end-of-support-announcement). 2025-10-29.
23. Rails Guides, [Getting Started with Rails](https://guides.rubyonrails.org/getting_started.html) (v8.1.4.1). Accessed 2026-12-17.
24. Rails Guides, [Ruby on Rails 8.1 Release Notes](https://guides.rubyonrails.org/8_1_release_notes.html). Accessed 2026-12-17.
25. GitHub, [rails/solid\_queue README](https://github.com/rails/solid_queue). Accessed 2026-12-17.
26. GitHub, [rails/solid\_cable README](https://github.com/rails/solid_cable). Accessed 2026-12-17.
27. Saeloun, [Rails 8 SolidCable: Database-Backed WebSockets Guide](https://blog.saeloun.com/2026/05/26/rails-8-solid-cable-database-backed-websockets/). 2026-05-26.
28. Ruby, [Ruby 4.0.6 Released](https://www.ruby-lang.org/en/news/2026/07/14/ruby-4-0-6-released/). 2026-07-14.
