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
- Mockup screens include [delete account](../docs/mockup.html#delete-account), [delete account clear](../docs/mockup.html#delete-account-clear), [deletion pending](../docs/mockup.html#deletion-pending), [deletion listings](../docs/mockup.html#deletion-listings), [deletion leica](../docs/mockup.html#deletion-leica), [deletion seller order](../docs/mockup.html#deletion-seller-order), [seller cancelled](../docs/mockup.html#seller-cancelled), [deletion complete](../docs/mockup.html#deletion-complete).

## Out of scope

Withdrawing accepted bids, cancelling sales and any new account recovery behavior.

## Test matrix

| Case | Kind (works / fails properly / edge) | Expected |
| --- | --- | --- |
| REQ-14 AC3: Request with no blockers and request with several obligations | works | Clear accounts complete immediately. Pending Settings lists each blocker and the authorized payment/cancellation/tracking links work. |
| Try new listing, bid or raise through Settings links or direct API | fails properly | Refuse all new obligations, with no accepted bid, increase or publication. |
| Public identity disclosure across surfaces | edge | Remove private data and links at completion. Restricted moderation reasons, ratings, public history, downloadable or published logs and email do not link the remaining lot pseudonym to the former account. |
| Close creates a buyer order while deletion is pending | edge | One snapshot keeps the order visible as a blocker. Paid and 48-hour Unpaid both clear it. Cancellation and the last clear trigger durable automatic deletion. |
| REQ-14 AC7: Completion, outstanding rating and repeated delayed event | edge | Revoke sessions and erase personal links once with an unchanged public log. Ratings are optional. Reconcile late timely events with buyer deleted and seller deleted while preserving anonymity and no deleted-recipient mail. |
| Scheduled chair cancellation during pending deletion | works | Start with the seller’s Scheduled chair with no accepted bid and other outstanding obligations. From pending deletion, follow View listings and cancel the chair. Settings clears only the chair blocker. As a visitor and a member visit the original public chair URL and see Cancelled with bidding unavailable. Pending status and remaining orders or auctions stay accessible to their authorized parties. |
| REQ-14 AC5: Track Leica and both orders while deletion is pending | works | From Settings, follow View listings and the accepted-bids link. Leica Lot 1268 shows $2,875, 19 sealed bids, current public activity and no usable bid/raise control. New listing, bid and increase attempts fail on the server as well. Existing buyer and seller orders remain available, including authorized test payment while Due. Accepted bids and sales persist. |
| REQ-14 AC6: Last blocker and one-time cleanup | edge | Clear scheduled and live seller obligations and auctions entered through cancellation and recorded close, including an award at close which immediately creates an order blocker. Use Paid and 48-hour Unpaid for both order roles. When the last blocker clears, deletion completes even with an optional rating outstanding. The signed-out confirmation ends access, stale sessions fail, personal data and identity mappings are removed, and the immutable public log and necessary nonpersonal payment reference remain. |

## Notes

Needs STR-1, STR-5, STR-9, STR-10, STR-12, STR-14, STR-19, STR-22 and STR-23.

**Founder instruction for builders.** Put each change to a locked test in its own commit. Include no application code in that commit.

**Founder instruction for the builder.** Before you hand back `done`, read your whole diff once, as the reviewer will. In your report, name the code and test that meet each acceptance criterion, and list every existing test you changed and what it no longer checks. Compare your screenshots with the mockup for anything missing that a person needs. Fix only what would be critical or high, and list the rest.

**Founder instruction for review and QA.** A visual difference from the mockup, including a missing hover state, is medium or low unless it stops someone finishing a task, hides information they need, or puts a control out of reach. This replaces the 'at least high' list for visual defects in guides/defects.md. Rate missing keyboard focus by its effect.

**Founder instruction for review and QA.** For every critical or high, answer two questions in plain words. What is the chance of this happening, the way this app will really be used and run? If it happens, can we live with it? Keep it critical or high only if it could really happen and we can't live with it. If you don't know the chance, don't assume the worst: rate it medium or low. One exception keeps its rating, and the founder decides: a bid, payment or auction result that is lost or wrong, or private data shown to the wrong person.

Use shared account locking and durable rechecks after cancellation, close, Paid and Unpaid. An authorized retry of a prior accepted bid is a read of its stored outcome, subject to current privacy, with no new obligation. Use lot-scoped detached aliases, and remove identity-bearing audit detail without altering immutable action rows.

**Proposed deletion audit correction.** Resolve critical [BUG-254](BUG-254.md) before QA. Scope erasure of identity-bearing moderation details to the departing account's authoritative links to the underlying moderation records. A matching display-name string alone cannot establish that relationship. Use fictional local accounts with coinciding names and verify unrelated reasons remain byte-for-byte the same, linked private identity detail is erased, and immutable action rows and public evidence remain intact. Verify repeat cleanup remains idempotent. Preserve all existing disclosure and deletion assertions, the PRD and the approved matrix. Keep unrelated medium and low findings in the backlog.

**Delegated founder disposition after the second review.** Run QA on the application and tests at `6eca025`. Close BUG-254 when QA confirms that deletion no longer wipes reasons on unrelated moderation records. The same-lot name collision is medium core-flow under BUG-263. BUG-261 is medium core-flow, and BUG-262 remains medium. The remaining text cases concern related records with coinciding ordinary words. Audit actions, ratings and stars remain saved. Keep these cases in the backlog and carry out the normal story merge if QA and the required hosted checks pass. Then run independent payments batch review and full QA. Decision `msg_8daef796df1b`, from Opus 5.6 under the founder's delegation.
