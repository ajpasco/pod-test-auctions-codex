role: batch-review
story: lotline-run2-payments
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-25T15:03:25Z
finished: 2026-12-25T15:11:18Z
exit: 0
tokens: input=5818012 cached=5516705 cache_write=0 output=12035
turns: 1
cost_usd: 5.10
verdict: changes
commits:
tests:
screenshots:
---
Reviewed STR-22 through STR-26 against the supplied diff, trusted requirements, architecture, mockup, stack rules, backlog and independent review and QA reports. Static review only. No tests or services were started.

Two findings require changes and the founder’s rating decision. Reconciliation can permanently reject a timely payment during the autumn clock change. Feedback across two paid orders can publicly identify another auction’s winning bidder.

All five stories committed tests before implementation. All ten locked-test changes are valid. No protected configuration or listed check script changed. No existing batch bug requires a higher rating under the recorded founder decisions.

## Blocking findings

fix — STR-22, STR-23 — api/app/payments/reconciliation.py:185–186,203–206,252,298–308 and api/app/db/engine.py:11–17.

Receipt checks the confirmation in UTC. Reconciliation reloads both timestamps in the database session’s time zone. Python compares datetimes sharing that zone by wall time, ignoring the repeated hour.

In America/New_York on November 7, 2027, confirmation at 01:55 EDT precedes a deadline of 01:05 EST by ten minutes. Receipt accepts it, but reconciliation rejects it and marks both the event and handoff processed. Duplicate delivery cannot recover the settlement. The order becomes Unpaid.

Chance in normal use is rare. Standard UTC sessions avoid it. An affected deployment encounters it deterministically for qualifying confirmations during the repeated hour.

The business cannot reasonably accept a confirmed payment permanently recorded as Unpaid. Normalize settlement comparisons to UTC and cover the repeated hour through receipt, reconciliation, expiry and duplicate delivery.

Severity: critical
Category: data

fix — STR-23, STR-24, STR-25 — api/app/ratings/submit.py:30–32, api/app/ratings/privacy.py:39–51, api/app/ratings/public_profile.py:34–53 and web/components/auction/result.tsx:18.

Rating validation checks only the current order’s title and number. Suppose Casey Rivera buys Oak Stool and Leica M6 Classic, lot 1428, from the same seller. On the stool order, “Casey Rivera also bought Leica M6 Classic (1428).” passes validation and appears on Casey’s public profile. The public Leica result supplies the winning pseudonym.

The identical comment would be rejected on the Leica order. This is a cross-order omission distinct from BUG-250’s ambiguous wording variant.

Chance in normal use is plausible when repeat buyers collect several purchases together. The business cannot reasonably accept publication of an exact bidder-to-lot association. Subsequent moderation cannot undo disclosure.

Cover two paid orders between the same parties and reject the association before publication while preserving private correction and stars-only submission.

Severity: critical
Category: security

## Backlog findings

fix — STR-23 — api/alembic/versions/0005_payment_event_order.py:21–22 and api/app/payments/reconciliation.py:187–206,229–236.

Downgrading drops the sole order reference for a verified receipt awaiting provider lookup. After re-upgrade, its missing session reference prevents the fallback lookup, and duplicate delivery cannot restore the association. The documented binary rollback retains the schema, limiting exposure. Guard the downgrade against unresolved receipts or preserve their mapping. Cover a populated migration round trip.

Severity: medium
Category: prd

fix — STR-4, STR-5, STR-26 — api/app/accounts/deletion.py:180 and api/alembic/versions/0001_features.py:192.

Deleting an administrator cascades through every invitation they issued. Other recipients lose unused invitations before their seven-day expiry. Preserve outstanding invitations independently of the departing issuer.

Severity: medium
Category: core-flow
Workaround: Ask another administrator to issue a replacement invitation.

fix — STR-22, STR-23 — web/components/auction/result.tsx:26–33.

Extend BUG-155. A failed private terms request silently removes the seller’s order link. Provide the required error and retry action.

Severity: medium
Category: core-flow
Workaround: Reload the sold lot or follow the Sold email.

fix — STR-26 — web/components/account/delete-account.tsx:25–35,83–95 and api/app/accounts/deletion.py:202–205.

A lost response after immediate deletion leaves the confirmation page offering another request against a revoked session. Retry cannot recover the signed-out completion message. Reuse the pending-deletion completion check and cover response loss after commit.

Severity: medium
Category: prd

fix — STR-22, STR-23, STR-24 — api/app/routers/checkout.py:17, api/app/routers/stripe_events.py:17 and api/app/routers/profiles.py:18.

Extend BUG-79. Generated responses omit checkout’s 404, 409 and 410 outcomes, webhook rejection responses and the unavailable-profile 404. Verify generated contracts against actual error responses.

Severity: medium
Category: prd

fix — STR-22, STR-26 — api/app/payments/order_creation.py:49–64 and api/app/routers/contracts.py:152–154.

Extend BUG-81. The unused order reader duplicates party authorization. The obsolete DeletionStatus declares string obligations while the active route returns structured obligations. Remove both unused definitions.

Severity: low
Category: prd

## Locked-test rulings

test-change: 61b5b40 valid Order-specific references preserve exact retrieval and URL assertions.
test-change: 826efe2 valid Adds cached creation failure and recovery coverage.
test-change: 11cc3da valid Founder-approved immediate retry supersedes the operator hold after successful empty lookup.
test-change: b8f51a8 valid Isolates pre-existing orders while preserving expiry assertions.
test-change: 967d796 valid Shares isolation without skipping reconciliation cases.
test-change: 280cba3 valid Adds restart recovery without requiring another delivery.
test-change: c6739a7 valid Isolated database still requires the exact migration head.
test-change: f37cdea valid Fresh setup still requires the exact migration head.
test-change: 5487bec valid Adds shortened-title disclosure checks without weakening existing assertions.
test-change: 92beae9 valid Adds unrelated moderation record preservation checks without weakening existing assertions.
