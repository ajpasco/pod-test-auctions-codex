# Guide: writing the tech spec

For spec and spec-check.

## Start from the PRD

List the users, data, must-haves and any targets for user count, data size or speed. Design to those requirements.

## Check current practice and prices

Do a short web search before pricing tiers or writing stack rules. Prefer official docs for conventions and official pricing pages for costs and quotas. Cross-check layout and patterns with common practice. Follow stack or method choices under `## Founder's words`.

Link each price and sourced stack decision to `## Sources` in `docs/spec.md`. Give each page's title, URL and published or updated date. Use the access date if no date is given. Keep the tier sources still cited when adding stack sources. If search is unavailable, say so in the report and label unverified prices as estimates with assumptions.

## Hosting

Follow the founder's hosting answer. Their own host: design for it; show no hosting price. A budget: recommend a host within it, with the monthly cost. Build only: ready to deploy on a standard host (settings from the environment, standard database setup, a health check, written deploy steps); no deploy, deploy settings or deploy preview. That answer stands: offer no host to choose until the founder names one. Design around a named host's limits. If a choice is unusually expensive on that host, say so in one sentence.

## Design rules

- Start with the fewest parts that meet every requirement. Add a queue, cache, service, database, plugin system or setting only for a named requirement, a must-have or the tier's shape below.
- Make growth possible without a rewrite. Follow the framework's data access conventions. Add a separate layer only if the PRD or a cited source calls for it.
- Keep a server's state off app memory and local disk so a second copy can run beside the first. Change the database schema only through migrations. Read settings and secrets from the environment.
- Tie every layer, pattern or service to the PRD or a cited source. Say what breaks without it.

## The three tiers

Write Simple, Medium and Complex for the whole product, each in its fixed shape:

- **Simple: one app.** A single deployable application (a monolith) and one database. Pages, API and background work live in one codebase.
- **Medium: front end and back end.** A front-end app and a separate back-end API service, deployed separately, sharing one database. The two replace Simple's one app.
- **Complex: built for scale and several teams.** Back-end services split by area of the product, each owning its data, with the parts that needs: queue or events, cache, gateway and monitoring. Name each service, what it owns and why, as concretely as the other tiers.

Start with a table of the tiers. Its required **Architecture** column reads, word for word: Simple "monolith, layered (one app, folders by job)"; Medium "front end + back-end API, layered or feature folders"; Complex "services split by product area, domain-driven (each service owns its data, a bounded context)". The table also shows each tier's stack, capacity, build time and monthly cost.

Then give each tier at most half a page, about 250 words, covering:

1. Stack, parts and hosting.
2. What it handles and when it is outgrown. Give realistic concurrent users, data size and team size for its hosting, not cautious test targets.
3. Build time in AI hours at 30 minutes to 2 AI hours per expected story, for two options. **Option A, one by one:** each story builds after the last merges. **Option B, graph:** stories that need nothing from each other build at the same time, two at once unless the founder picks more. Give Option B as a range: from a little over half of Option A's time when features stand apart, to the same when they form one chain. Total AI hours and cost stay about the same, plus the checks repeated when stories clash, and more at once spends usage faster. The founder chooses after the stories are planned. Then monthly costs at expected use. Cite dated host pricing in `## Sources` or label the cost `estimate, no source`.
4. What changes or stays when moving up, and how many AI hours that takes.

Every tier meets every requirement. With the founder's stack, use all of it in every tier, fitted to each shape; never drop or swap part of it to offer a tier. If it cannot be a single app (for example, a separate front end and API), say so in one sentence in place of Simple and start at Medium. Without one, recommend a stack and say in one sentence why it fits this product. If the founder then picks a different stack, the second run rewrites the tiers, options and sources for it, so nothing in `docs/spec.md` still describes a stack they did not choose.

Recommend Simple unless the PRD or the founder's words call for more. Quote the requirement or the founder's words Simple cannot meet if recommending Medium or Complex. Give a measurable trigger for moving up, such as a second team needing to deploy on its own.

## Stack rules

If the founder supplies a rules file, save it word for word and never change it without their yes to the exact line. Where the app needs something a rule doesn't allow, leave the file alone and list it in `docs/spec.md` under `## Exceptions to the founder's rules`: quote the rule, then say what the app does instead and why. For any other stack, write about a page in `rules/<stack>.md`. Cover layers, folders, naming, errors and CI lint checks. A check that walks files lists them with `git ls-files --cached --others --exclude-standard`, so a file `.gitignore` ignores, such as `.DS_Store`, never fails it. Base each rule on the PRD or a cited source for the stack. Write rules that can be checked against a diff, such as "Read `<variable>` in `<settings file>` only." With `docs/design/`, rule that screens take every colour, font, type size, radius and shadow from it: a web app links its stylesheets, and a native or mobile app defines those values once in its theme, from `tokens.json` or the stylesheets. End with `## Enforced by CI`. Name each lint rule, its tool and its setting.

## Founder-only settings

Before the tier choice, list values only the founder knows, such as the sender address, domain or support email. The orchestrator asks when the founder picks and follows up before release if they say "later". Make them required in production as the architecture guide describes.

## Baseline for Story 0

Add `## Baseline for Story 0` after the tiers in `docs/spec.md`. The stories role copies it into `stories/STR-0.md`. Document the full regression command for batch QA. Say in the baseline that `checks/test` runs the full suite, except that when `docs/spec.md` says `Full tests on: this computer` and `GITHUB_ACTIONS` is `true`, it skips the slow tests (end-to-end, emulator, simulator) and prints "Slow tests skipped on GitHub; they run on this computer before each merge." It reads that line each time it runs, so the founder can change it later. Only the founder changes that line. Add these to the common baseline, naming the tools for the chosen stack:

- **Web**: run end-to-end tests in `checks/test`. Share one engine setting across local QA and CI. Default to Chromium only and widen at the founder's direction: install, configure and test no other engine unless the founder's words ask for automated tests in it. A browser the PRD must support is not that ask. A widened engine joins the shared setting and runs in CI like Chromium. Name the engines in the baseline and say why. Document the setting in the project README. With a host, set up a deploy preview per pull request, using the host's built-in previews. If the preview needs a workflow, add it in the deploy workflow PR after the batch.
- **Mobile**: build each platform the PRD names in CI, set up its signing and run its emulator or simulator tests in `checks/test`, as `guides/mobile.md` says.
- **Back end**: test API contracts, run migrations in CI and at deploy, and add a health check.
- **Full stack**: use both web and back end lists.

## Release settings

Write one `release.*=value` per line in the root `release.config`. Set `release.deploy=no` unless the founder wants `./release merge` to wait for the deploy and run the live check. Set up deploys for the chosen host either way; with no host yet, set up none.

- `release.migrations` matches migration files by glob.
- `release.backup` backs up production data.
- `release.deployed_commit` prints the deployed commit SHA.
- `release.live_check` fails when production is unhealthy.
- `release.wait_minutes` limits the deploy wait. Default 20.
