# Lotline

Lotline is an invite-only US auction site for collectors and independent sellers. Visitors can browse public listings and audit closed auctions. Invited members can bid and sell. This foundation includes a private sample record that exercises the same web, API and PostgreSQL path.

## Local setup

Install Git, Docker with Compose v2.1.1 or later (the first release with `up --wait`, verified locally on v5.8.1), a current Node.js LTS release with npm, and uv with Python 3.14. GitHub runners can bootstrap Node and uv through `bin/setup`. Playwright uses headless Chromium and installs its browser and Linux system dependencies during the full suite.

Run setup and seed from the repository root.

```sh
bin/setup
eval "$(bin/setup env)"
(cd api && uv run python -m app.seed)
(cd api && uv run python -m app.seed --mail)
```

Setup configures the repository hooks, installs from both lockfiles, starts this worktree’s PostgreSQL and migrates it. The seed uses `ADMIN_EMAIL` for the development admin, adds a separate sample reader and creates one sample sent message in the local inbox. Override `ADMIN_EMAIL` in your shell before loading the environment.

Open `$APP_HOST/` after seeding. It redirects to the live catalog at `/browse`. Search for Leica, or select Cameras and enter 2600 as the maximum to find the Hasselblad. Switch to Scheduled for the teak chair or Closed for the Technics. Compare the visitor view with `catalog-unconfirmed@lotline.test` and `catalog-confirmed@lotline.test` using the local passphrase `local-lotline-passphrase`. Visit `$APP_HOST/` again after signing in. Both sample members see the same public lots. Only the unconfirmed member sees the reminder to confirm their email before bidding or selling. Rerun the seed to refresh the example deadlines. Sign in as `watcher@lotline.test` with the same passphrase to open Watchlist with the Hasselblad already saved. Use the heart to remove it or save another lot from Browse or its detail page. Reseeding preserves your changes.

### Delete a sample account

After seeding, run `(cd api && uv run python -m app.fixtures.deletion)` and start the worker with the apps. Use the local passphrase above and open **Account → Delete account**. Try `delete-clear@lotline.test` for immediate sign-out or `delete-last@lotline.test` to cancel a single scheduled listing and see automatic sign-out.

Use `delete-pending@lotline.test` to review five obligations. Follow **View listings**, cancel the scheduled chair, track the sealed Leica snapshot, then return to Settings to open both orders and try buyer checkout. The imported Leica history is for tracking only. It has no private maxima for settlement.

### Choose auction emails

On a fresh local seed, open **Account** as `watcher@lotline.test`. **Ending in one hour** starts off for this sample member. Turn it on, save, then watch another live lot with under an hour left. With the worker running, check the local inbox using `(cd api && uv run python -m app.seed --mail)`. Follow the reminder link to the lot. Bidding on the same lot won’t send a second reminder. Reseeding keeps saved preferences.

### Try a proxy bid

For the complete sale, use [the settlement walkthrough](#launch-proofs-and-complete-sample-histories). For live bidding only, on a fresh local seed, sign in as `catalog-confirmed@lotline.test`. Open Porsche lot 1308, enter 131000 and review the bid. Confirm, save receipt 48 and choose **View updated lot**. The next review starts at 131025. Confirm with less than two minutes remaining to see the deadline extend. In a separate browser sign in as `watcher@lotline.test` and offer 129050 to see Outbid at 129075. Search for Vintage Studio Desk Lamp with the first account to raise its existing maximum to 115.

**Alternate bid 48** starts from a fresh Porsche snapshot. Enter 128975 to see Outbid at 129000, or 129000.01 to lead at that exact price. Each path uses the database clock. The catalog includes historical counts and starting standings. New bids generate receipts. The Leica also includes the original public bid snapshot. Reseeding retains accepted bids. Production requires the persistent 64-hex-digit `SEAL_KEY` to recover sealed salts at close. Local examples use a development-only key by default.

### Check a receipt

For a separate live Porsche, run `lot=$(cd api && uv run python -m app.fixtures.live receipt) && echo "$lot"` after seeding. Sign in as `receipt-member@lotline.test` with the sample passphrase and open `/lots/<printed ID>`. Bid 131000 and then raise to 131025. Under **Receipts**, select bid 49 marked **Maximum increase** to see the extended deadline and countdown. Choose **Check another receipt** to recheck the selected code, or press Escape to return to the live receipt. Wait for the worker to close the lot, or run `(cd api && uv run python -m app.fixtures.live sold "$lot")` to advance the local closer to the extended deadline. Recheck the same code and open **Verify closed result** for Bidder 16’s $129,025.00 sale and all 49 accepted bids.

Choose **Check a receipt** and enter `19-539e8ce3500c` for Leica lot 1268. **Save live log** downloads the sealed record. The local Leica snapshot keeps the supplied demo fingerprints (rule version 0). New bids use rule version 1.

As `catalog-confirmed@lotline.test`, open **Receipts** to select an accepted lamp bid or follow **Check receipt** after raising your maximum. In the Porsche sale walkthrough below, check the same code before and after cutoff. For a separate cancelled example, run `(cd api && uv run python -m app.fixtures.receipts)` after seeding. It prints the lot ID and receipt code. Enter the code to open the cancellation record.

### Verify a closed result

In **Closed**, open the Technics (lot 1200), lamp (1198), Porsche (1197) or unsold chair (1196). For sold lots, choose **Verify result**, then **Inspect bid log**. For the unsold chair, choose **Check log**, then **Inspect local event history**. The lamp closes at $105.00 after the earlier bidder raises a tied maximum. Independent publication can remain pending while the local checks run.

Choose **Download JSON** and run `node tools/verifier/verify.mjs path/to/download.json` from the repository root. See the [offline verifier guide](tools/verifier/README.md) for check results and exit codes. The separate accelerated cutoff walkthrough below deliberately shortens the original deadline, so its cutoff check fails.

### Compare the independent record

Development and test use a local repository fixture under `.pod/baseline/publication/`. No GitHub account or token is needed. After the local seed, run `(cd api && uv run python -m app.fixtures.publication)` to queue the historical Technics sale and unsold chair. Open either printed URL. With the worker running, **View published copy** opens the offline record. Compare its fingerprint and **Download JSON** with the on-site log. The remaining historical examples stay pending. New closes and cancellations with bids queue automatically, including the cancellation walkthrough below.

Stop the worker before creating the cancellation to see pending publication. Restart it to see the link appear. The [operations runbook](docs/runbooks/operations.md#independent-publication) covers unavailable records, retries and the separate release authorization.

### Verify a cancellation

After seeding, run `(cd api && uv run python -m app.fixtures.cancellation_verification)`. Enter the printed receipt code in **Check a receipt** and choose **View cancellation checks**. Inspect **Public event history**, download the sealed JSON and run the same Node command as above. Only cancellation and log integrity apply.

Open **Failed check example** for the offline Leica record. **Save failed sealed sample** and **See standalone result** use the same file. Its recorded fingerprint differs from the last event, so the verifier exits with code 1. **Passing example** keeps the same events and uses the matching fingerprint. The illustrative format predates version 1, so the verifier compares its ordered events against the supplied snapshot.

### Follow your bids

Run `(cd api && uv run python -m app.fixtures.my_bids)` after seeding. Sign in as `positions@lotline.test` with the local passphrase and open **My bids** to see two live and two finished auctions. From a second browser, bid $200 on the Walnut Writing Desk as `rival@lotline.test` and watch the first browser update. Use `no-bids@lotline.test` for the empty view and `tracking@lotline.test` to follow the camera while deletion is pending. Rerunning the fixture keeps accepted bids and outcomes.

### Follow an open lot

Run `lot=$(cd api && uv run python -m app.fixtures.live porsche)` after the local seed. Open `$APP_HOST/lots/$lot` in separate browsers as the watcher, the confirmed member and a visitor. Have the confirmed member bid 131000. Both bidders see $129,025 and 48 bids, with Outbid for the watcher and Leading for the member. Take one browser offline and reconnect to see it catch up.

Run `(cd api && uv run python -m app.fixtures.live cutoff "$lot")`. After two seconds the lot shows the pending result. Run `(cd api && uv run python -m app.fixtures.live sold "$lot")` to show the recorded outcome. Use `empty` and `unsold` for the no-bid example. These local commands simulate stored results without settlement or mail.

Allow WebSocket upgrades on the API host at `/ws/auctions/{id}`. Production uses WSS with the exact HTTPS `APP_HOST` origin. Each API process needs one persistent PostgreSQL connection for LISTEN in addition to its query pool.

For the one-minute k6 proof, use a fresh isolated local database and two API processes sharing it. Start one on `$API_PORT` and the other one port higher, using `uv run uvicorn app.main:app --port "$API_PORT" --ws-per-message-deflate false --no-access-log` from `api/` with the respective port. Run the following from the root with k6 installed. The temporary file contains local sessions for 200 accounts. The default load is 1,000 viewers and 50 bids per second. The checks include public updates, sampled private positions and the final stored count.

```sh
(
  set -e
  export LIVE_FIXTURE="$(mktemp)"
  trap 'unlink "$LIVE_FIXTURE"' EXIT
  (cd api && uv run python -m app.fixtures.live load) > "$LIVE_FIXTURE"
  API_HOST="$API_HOST,http://127.0.0.1:$((API_PORT + 1))" k6 run load/close-live.js
)
```

### Record a sale or an unsold result

After the local seed, run the API, web app and worker. Use the following commands in the same shell with the development environment loaded. Open the printed lot before running the last command.

```sh
lot=$(cd api && uv run python -m app.fixtures.closing porsche)
echo "$APP_HOST/lots/$lot"
(cd api && uv run python -m app.fixtures.closing cutoff "$lot")
```

The local cutoff command moves only this example’s deadline forward for a quick walkthrough. The worker settles it using the two accepted bids. Sign in as `catalog-confirmed@lotline.test` to see Won at $129,025 and open the winning order. Use `close-runner@lotline.test` for Lost and `close-seller@lotline.test` for the seller’s emailed order link. All three use the local passphrase above. Inspect the local inbox with `(cd api && uv run python -m app.seed --mail)` after the mail sweep. Replace `porsche` with `empty` to close a chair without bids. Stop the worker before cutoff to see the pending result, then restart it to record the outcome.

### Try hosted checkout

From the Porsche sale above, choose **View winning order** and **Continue to test checkout**. Development and tests use a separate page on the local API origin. Use only the sample details. Choose **Cancel and return**, reopen the same order, try an expired date such as `01 / 20`, then correct the month and year and retry. The order stays pending until provider confirmation or expiry. The fixture submits no card values and moves no money. Sign in as the seller in another browser and choose **View seller order** on the sold lot to check the closing price and deadline.

After submitting, run `(cd api && uv run python -m app.fixtures.payment_outcomes expire "$lot")` to simulate the deadline. Open the printed buyer profile and check the unpaid total. Follow the seller’s Unpaid link from the local inbox. Run `(cd api && uv run python -m app.fixtures.payment_outcomes confirm "$lot")` to deliver a signed local success dated two minutes before the deadline. Reopen the same link to see Paid, the confirmation and arrival times, fee and seller amount. Reload the profile to see the corrected total. For an ordinary on-time example, run only the confirmation command after submitting a fresh order.

Configure the Stripe test webhook on `API_HOST` at `/api/stripe/events` for `payment_intent.succeeded`, using the endpoint’s `STRIPE_WEBHOOK_SECRET`. Production uses Stripe hosted Checkout with the configured test key. The $1,000,000 ceiling and confirmation timing still need the separate Stripe test-mode proofs before launch.

### Rate both parties

After the Porsche payment is confirmed, run `(cd api && uv run python -m app.fixtures.ratings)` to give the sample buyer and seller display names. Reopen the paid order as `catalog-confirmed@lotline.test` and choose **Rate seller**. Select stars and try “Bidder 16 is Dylan Santos”. Correct the private draft to “Condition matched the photos.” and submit. Open **View public profile** to see the new rating. As `close-seller@lotline.test`, choose **Rate buyer** on the same order. Try the identifying comment again and choose **Submit stars only**. Each rating is permanent. Use a fresh sale to repeat the walkthrough.

### Remove an abusive rating

After seeding, run `(cd api && uv run python -m app.fixtures.admin_ratings)` to create a local paid sale with a one-star comment. Open `/profiles/<profile>` using the printed profile ID. Sign in as `ADMIN_EMAIL` with the local passphrase and open **Admin → Ratings**. Search for the printed rating ID and choose **Review rating**. Check the exact comment and both accounts, then choose **Remove rating**. Find the same ID in the audit log and reload the public profile to check the new totals and comments.

### Remove a listing as an admin

After seeding, run `(cd api && uv run python -m app.fixtures.admin_cancellation)`. Open the printed lot in a signed-out window. In another browser, sign in with `ADMIN_EMAIL` and the local passphrase. Go to **Admin → Listings**, search for the printed lot number and choose **Remove listing**. Enter a private reason and confirm. Compare **Admin → Audit log** with the signed-out cancellation record and check the printed receipt code. With the worker running, use `(cd api && uv run python -m app.seed --mail)` to find both bidders’ **Listing removed** messages.

### More local examples

To manage sample listings, run `(cd api && uv run python -m app.fixtures.seller_management)` after seeding. Sign in as `catalog-confirmed@lotline.test` and open **Seller listings** for the Leica with accepted bids. Publish two scheduled lots through **Sell**, edit one to **Start now**, then cancel it and open the same public link.

For the search proof use an isolated fresh local database with the API running. Run `(cd api && uv run python -m app.seed --load-test)` to bring the total to 100,000 listings, then `k6 run -e API_HOST="$API_HOST" load/search.js` with k6 installed. The script checks 100 responses and a one-second p95. Production refuses both seed modes.

With the worker running, queue a sample invitation with `(cd api && uv run python -m app.fixtures.mail)`. Run the `app.seed --mail` command above again after the worker’s next poll and look for `lotline-mail-fixture@lotline.test`. Newly delivered invitations include an **Accept invite** link in `html_body` and the same join URL in the plain-text `body`. Rerun the fixture to refresh the sample after the link expires or the local inbox is cleared.

Run each command in a separate terminal after loading `eval "$(bin/setup env)"` in that terminal.

```sh
(cd api && uv run uvicorn app.main:app --host 127.0.0.1 --port "$API_PORT" --no-access-log)
(cd api && uv run python -m app.worker)
npm --prefix web run dev -- --hostname 127.0.0.1 --port "$WEB_PORT"
```

Load sign-in accounts with `(cd api && uv run python -m app.fixtures.login)`. At `$APP_HOST/sign-in`, use `ADMIN_EMAIL` or `login-reader@lotline.test` with the local fixture passphrase `local-lotline-passphrase`. Both open Browse and can sign out there. Under **Admin**, choose **Invite member**, enter a local address such as `newmember@lotline.test` and send the invite. With the worker running, inspect the join link for that address using `app.seed --mail`. Use `login-suspended@lotline.test` with the same fixture passphrase to see the suspended account screen. Open `/orders` after signing out to see the sign-in prompt.

For password recovery, run `(cd api && uv run python -m app.fixtures.password_reset)`. From **Sign in**, choose **Forgot password?** and enter the printed local address. With the worker running, find **Reset your Lotline password** for that address in `app.seed --mail`. Open the single-use link within one hour, save a matching password twice and sign in with it.

With the local seed loaded, open **Admin** and search for Dylan Santos or Avery Brooks. Dylan starts active and Avery starts suspended. Confirm **Suspend access** or **Restore access**, then open **Audit log** to see the change. In a separate browser, use `dylan@lotline.test` and the same local fixture passphrase to check access before and after suspension. Reseeding preserves your moderation decisions.

Open the invitation in a signed-out window. Enter a unique display name and the invited address, then enter a password of 12–128 characters twice. Create the account and open **Browse auctions** or check the local inbox for **Confirm your Lotline email**. The confirmation link leads to Browse with the member signed in. The sample lot and **Sell** both lead an unconfirmed member to the resend screen. To queue an invitation for a fresh local address, run `(cd api && uv run python -m app.fixtures.join)` and find the printed address in the local inbox.

Setup also applies the feature and queue schema. Feature fixtures are staged with their owning stories.

To view the private worked example, issue a development session with `(cd api && uv run python -m app.seed --session)` and set the returned value as the `lotline_session` cookie for the local web origin in browser devtools. Keep that value local. Open `$APP_HOST/api/example` to see the current owner’s record. Without a session this request returns 401. To read the other sample account, pass `reader@lotline.test` to `--session`. Use `docker compose down` from a shell with the environment loaded to stop the local database. Add `--volumes` only to discard its sample data.

`bin/setup env` derives a port block, project name and database from the absolute worktree path. An orchestrator can reserve a block with `POD_PORT` and a test database with `POD_DATABASE`. Development uses the second half of the block and a separate database and volume. Ports 54329 and 25000–26999 are reserved. If the default block is already in use, supply a free block for this worktree. Both apps and the worker require an explicit `APP_ENV`. Local setup exports it along with `APP_HOST`, `API_HOST`, `DATABASE_URL`, `BUILD_SHA`, `WEB_PORT` and `API_PORT`. `PLAYWRIGHT_BROWSER` defaults to `chromium`. The full suite creates its own `BASELINE_SESSION`.

## Checks

```sh
checks/test
checks/lint
checks/types
```

Run from the root. The regression resets the isolated test database, exercises the migration round trip, runs Python and Node contracts, builds the web app and runs Chromium against the API, worker and built web app. The current `Full tests on:` choice in `docs/spec.md` runs the full suite on GitHub. The kit also checks secrets and locks earlier tests in pull requests.

After API changes, regenerate the typed web client with `(cd api && uv run python -m app.generate_client ../web/lib/api.ts)`.

## Founder-managed release

The founder operates staging and production. Stamp the candidate Python artifact and build the web app from the same approved commit. Set a fresh `WORKER_DEPLOYMENT_ID` on the candidate API and worker for each production rollout so readiness confirms the replacement worker, including when the commit SHA matches a previous deployment. See the [launch runbook](docs/runbooks/launch.md) for production settings, initial admin, release preparation and five-minute alert verification. The [operations runbook](docs/runbooks/operations.md) covers health, private R2 backup, restore and rollback. The release launcher’s deployment checks are disabled by the current release configuration.

### Enroll the first administrator

On a migrated, unseeded installation, start the API, worker and web app. Set `ADMIN_EMAIL` to the approved mailbox in the operator environment. Run this command from the repository root with the same settings as the API.

```sh
(cd api && uv run --locked --no-dev python -m app.admin.enroll)
```

The worker sends a single-use invitation valid for seven days. The recipient joins and follows the confirmation email as an ordinary member. After confirmation, run the same command again with the same mailbox to grant administrator access. Verify the invitation and promotion in **Admin → Audit log**.

An early rerun refuses while the invitation or confirmation is pending. Rerun after an unused invitation expires to send a replacement. The command refuses if any administrator exists or if the account joined outside this process.

### Preview and publish a listing

Run the API, worker and web app with the same local environment and sample seed. Sign in as `catalog-confirmed@lotline.test` with `local-lotline-passphrase`. Choose Sell, enter a title, description, category and price, and select one or more JPEG, PNG or HEIC photos. Try Schedule for tomorrow, Preview listing, Edit listing and change the time. Publish and follow View public listing. Choose Start now on a new draft for a live example. Local uploads use the API origin and a database-specific folder under the system temporary directory. Use sample photos only.

For production set `R2_ACCOUNT_ID` on the web server as well as the API and worker. Use the same private and public R2 bucket settings on both Python services. Configure private bucket CORS to allow only the exact `APP_HOST` origin for PUT and GET with Content-Type, and allow GET from that origin on `R2_PUBLIC_BASE_URL`. Keep public access disabled on the private bucket. Original upload URLs expire in five minutes. The worker stages cleaned previews privately and releases only WebP variants after publication.

For a pair of offline sample images, run `uv run python -m app.fixtures.sell` in `api` with the local environment. Select sunrise.png followed by sunset.png from the printed folder and list them as “Coastal print pair” under Art.

## Launch proofs and complete sample histories

See the [STR-27 scorecard](docs/proofs/README.md) for commands, measurements, failed attempts and the founder checklist. Run each proof separately, with the other local services stopped. After setup and `checks/test`, run `load/run samples` to place Porsche bids 48 and 49, wait for settlement, cancel Leica through the admin API, compare both published copies and rehearse restoration. Allow about three minutes. The live and scale runs use k6 v1.5.0. For the recorded two-replica proof use `load/run live` on a quiet machine. It defaults k6’s `GOMAXPROCS` to 4 and reconciles every bid response against storage. Allow the full two-minute extension for `load/run rush`. Use `load/run payload` for a separate production web build with synthetic local settings. The [rollback instructions](docs/proofs/README.md#how-to-reproduce) install each artifact’s dependencies in place.

For a manual walkthrough run `bin/setup` in a fresh worktree with an **empty development volume** and a free port block. Keep the same settings in all terminals. Use the following in place of the ordinary seed. Changing only the database name on an existing Compose volume will not create another database. Have the service terminals ready to start immediately after seeding.

```sh
eval "$(bin/setup env)"
PYTHONPATH="$PWD/api" api/.venv/bin/python load/walkthrough.py
```

Keep the apps ready in separate terminals. The fixture prints both lot URLs and initial receipt codes. Open 1308 as `catalog-confirmed@lotline.test` with the local passphrase, enter 131000, then 131025. Check receipt 49 now and after the final two minutes. Bidder 16 wins at $129,025. In another window use the configured local admin to remove 1268 with a private reason before it ends. Verify its sealed cancellation and the published copy. Both lots start within two minutes of close, so prepare both windows or repeat on another fresh database. This fixture uses real acceptances and fresh fingerprints. The earlier anonymous catalog snapshots, including the supplied Leica code, remain available for the original browse and live-lookup examples. Do not mix the two seeds.

For focused pytest with custom settings, **export** both `POD_PORT` and `POD_DATABASE` before `eval "$(bin/setup env test)"` and keep them exported through migration and pytest. A one-command prefix is insufficient. Reserve a free ten-port block. The regression's fresh-clone test uses base + 5, also the default development database port. If keeping development running, use a separate block for tests or shift the test base by one within an allocated block when the required ports are free.

If Docker reports no available non-overlapping IPv4 address pool, use a temporary override for this local project only. Set `COMPOSE_FILE` to the absolute paths of `compose.yaml` and the override joined with a colon. Put `services: {postgres: {network_mode: bridge}}` in the override. Run setup or checks in that shell, keep the loopback port binding, then use the same configuration for teardown and unset `COMPOSE_FILE`. Leave other projects and networks intact.
