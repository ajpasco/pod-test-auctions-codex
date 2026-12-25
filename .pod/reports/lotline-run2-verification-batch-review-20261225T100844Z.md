role: batch-review
story: lotline-run2-verification
provider: codex
model: gpt-6.3-astra
effort: xhigh
sandbox: read
started: 2026-12-25T10:08:44Z
finished: 2026-12-25T10:13:39Z
exit: 0
tokens: input=6514854 cached=6285452 cache_write=0 output=9948
turns: 1
cost_usd: 4.75
verdict: pass
commits:
tests:
screenshots:
---
Static review only. All five stories committed tests first. No blockers, underrated bugs or protected changes.

test-change: d9cfb5d valid Exact error checks exclude navigation announcements.
test-change: f3255ae valid Activated DELETE preserves authenticated forwarding comparisons.
test-change: ab501d9 valid Scoped cleanup follows all assertions.
test-change: a68c5b0 valid Adds coverage for missing cancellation.
test-change: d2b1f5a valid Isolated database pin follows new migration.
test-change: 4725c84 valid Fresh setup still requires exact head.

fix — STR-16 web/app/(account)/receipts/page.tsx:10,26. Signing out elsewhere leaves previously authorized receipt collections visible. Clear on session change.
Severity: medium
Category: prd

fix — STR-16/19/20/21 api/app/fixtures/receipts.py:33–45, web/lib/verify/closed.ts:195,202. Removing seeded Leica 1268 leaves version-zero bids without opening terms. Both verifiers reject the cancellation and publication displays “undefined”.
Severity: medium
Category: prd

fix — STR-16/19 api/app/fixtures/catalog.py:228, api/app/fixtures/bidding.py:27–33. Reseeding reopens cancelled Leica before duplicate Bidder 2 aborts setup. Skip terminal lots.
Severity: medium
Category: prd

fix — STR-9/19 api/app/auctions/lifecycle.py:284. If the seller cancels first, Admin receives 204 without a removal audit. Distinguish retries.
Severity: medium
Category: prd

fix — STR-16/17 web/e2e/receipts.spec.ts:85–96, api/app/fixtures/closing.py:86–89. Porsche tests bid 2, missing extended receipt 49.
Severity: medium
Category: test

fix — STR-16/17/21 api/app/routers/receipts.py:34, api/app/routers/verification.py:21,27,37. Extend BUG-79. Invalid UUIDs return string 422 details where OpenAPI promises arrays.
Severity: medium
Category: prd
