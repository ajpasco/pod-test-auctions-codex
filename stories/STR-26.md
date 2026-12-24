# STR-26: Delete an account when obligations clear
Requirements: REQ-1, REQ-2, REQ-3, REQ-4, REQ-7, REQ-8, REQ-9, REQ-10, REQ-12, REQ-13, REQ-14
Visible: yes
Product: yes
Files: api/app/routers/deletion.py api/app/dependencies.py api/app/accounts/deletion.py api/app/accounts/jobs.py api/app/accounts/sessions.py api/app/listings/drafts.py api/app/auctions/bidding.py api/app/auctions/lifecycle.py api/app/auctions/closing.py api/app/payments/reconciliation.py api/app/payments/expiry.py api/app/notify/eligibility.py api/app/worker.py api/app/fixtures/deletion.py api/tests/test_deletion.py web/app/(account)/settings/** web/app/(account)/my-bids/** web/app/(account)/orders/** web/app/(sell)/seller-listings/** web/app/(sell)/sell/** web/app/(public)/lots/** web/components/account/delete-account.tsx web/components/auction/bid-form.tsx web/components/sell/manage-listing.tsx web/lib/api.ts web/e2e/deletion.spec.ts

## What

- Settings accepts deletion immediately. If obligations remain, list each scheduled, live or pending-result auction and each due buyer or seller order, with what will clear it. With none, revoke access and show signed-out completion immediately.
- While pending, keep existing auctions and orders trackable through Settings, View listings and accepted-bid links. Refuse new listings, bids and increases on every server route as well as in the UI. Keep allowed pre-bid cancellation and existing payment available.
- Complete automatically after the last eligible lot or order clears, regardless of ratings. Remove personal data and revoke sessions, detach identity links and preserve the immutable public evidence and nonpersonal payment references.
- A delayed timely payment can still reconcile, including after either party disappears, without sending mail to or restoring the deleted account.
- Mockup screens include [delete account](../docs/mockup.html#delete-account), [delete account clear](../docs/mockup.html#delete-account-clear), [deletion pending](../docs/mockup.html#deletion-pending), [deletion listings](../docs/mockup.html#deletion-listings), [deletion leica](../docs/mockup.html#deletion-leica), [deletion seller order](../docs/mockup.html#deletion-seller-order), [deletion complete](../docs/mockup.html#deletion-complete).

## Out of scope

Withdrawing accepted bids, cancelling sales and any new account recovery behavior.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| Request with no blockers and request with several obligations | works | Clear accounts complete immediately. Pending Settings lists each blocker and the authorized payment/cancellation/tracking links work. |
| Try new listing, bid or raise through Settings links or direct API | fails properly | Refuse all new obligations, with no accepted bid, increase or publication. |
| Public identity disclosure across surfaces | edge | Remove private data and links at completion. Restricted moderation reasons, ratings, public history, downloadable or published logs and email do not link the remaining lot pseudonym to the former account. |
| Close creates a buyer order while deletion is pending | edge | One snapshot keeps the order visible as a blocker. Paid and 48-hour Unpaid both clear it. Cancellation and the last clear trigger durable automatic deletion. |
| Completion, outstanding rating and repeated delayed event | edge | Revoke sessions and erase personal links once with an unchanged public log. Ratings are optional. Reconcile late timely events with buyer deleted and seller deleted while preserving anonymity and no deleted-recipient mail. |

## Notes

Needs STR-1, STR-5, STR-9, STR-10, STR-12, STR-14, STR-19, STR-22 and STR-23.

Use shared account locking and durable rechecks after cancellation, close, Paid and Unpaid. An authorized retry of a prior accepted bid is a read of its stored outcome, subject to current privacy, with no new obligation. Use lot-scoped detached aliases, and remove identity-bearing audit detail without altering immutable action rows.
