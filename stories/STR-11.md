# STR-11: Keep open lot views current
Requirements: REQ-4, REQ-5, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/live.py api/app/routers/position.py api/app/auctions/live.py api/app/fixtures/live.py api/tests/test_live.py web/lib/live.ts web/lib/api.ts web/app/(public)/lots/** web/components/auction/live-status.tsx web/e2e/live.spec.ts load/close-live.js

## What

- Observers see the same exact price, bid count and deadline within one second of a committed change. A signed-in bidder also sees only their own position and gets Won or Lost when close records.
- An interrupted connection says Reconnecting and identifies the displayed price as last known. Catch up to the current status, deadline and private position without a page reload.
- At the displayed deadline show result pending when appropriate, then the public outcome. Use the same privacy contract on a reconnect or unchanged public snapshot.
- Mockup screens include [observer extended](../docs/mockup.html#observer-extended), [reconnecting](../docs/mockup.html#reconnecting), [pending close](../docs/mockup.html#pending-close), [extended](../docs/mockup.html#extended), [sold](../docs/mockup.html#sold), [unsold](../docs/mockup.html#unsold).

## Out of scope

Computing price, recording close and sending email.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-5 AC1: Multi-instance subscription and authenticated position | works | Public payload has only price, count and deadline. Public and private views catch up within one second without maximums or salts. |
| Other origin, private endpoint without authority or dropped PostgreSQL listener | fails properly | Reject the invalid request, disconnect affected sockets and show last-known state until recovery. |
| Missed extension or close, unchanged snapshot and burst load | edge | Recover status and the user’s position, discard old callbacks and sustain 1,000 viewers and 50 bids/s with one-second updates and bid p95 ≤ 500 ms. |
| REQ-5 AC2: Reconnect and catch up on the same lot | edge | Interrupt the Porsche subscription through an extension. Reconnecting keeps the Porsche identity and labels price as last known. Catch up without reload or stale callbacks. On extension and close, open public views get exact count, price and deadline and each bidder gets their own position or Won/Lost within one second of the respective commit. |

## Notes

Needs STR-1, STR-7 and STR-10.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use per-instance LISTEN/snapshots and the [approved live flow](../docs/spec.md#one-bid-from-review-to-receipt), including allowlisted HTTPS origin, authenticated HTTP position, 200 ms coalescing, randomized reconnect beginning up to 250 ms and capped at 5 s. Seed recorded results until STR-12 lands.

- [BUG-39](BUG-39.md). Verify the real live WebSocket route is registered in the assembled API and accepts a valid upgrade.
- [BUG-64](BUG-64.md). Verify a real browser connection with the configured API WebSocket origin and confirm the browser policy and live server reject unrelated origins.
- [BUG-161](BUG-161.md). Leave a live lot open through cutoff. Replace bid controls with the ended state and expose the public result path without a reload or bid attempt.

### First independent review follow-up

- Keep the restored STR-8 Sell upload allowlist assertion intact. Independently verify that a browser navigating from Sell to a live lot can connect to the configured socket origin under the correct document policy.
- Apply recorded results from refreshed props even if the open socket has yet to catch up or is recovering. Exercise an ordinary Watch or Unwatch refresh around cutoff and verify that the public result or the authorized private outcome appears without a manual reload.
- Keep the database clock authoritative when the open lot stops accepting bids. Exercise a client clock ahead of the server and verify that the bidder can still act before the real cutoff. Preserve timely ended-state feedback and database cutoff validation.
