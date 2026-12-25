role: qa
story: lotline-run2-marketplace
provider: codex
model: gpt-6.2-sol
effort: high
sandbox: full
started: 2026-12-25T01:18:22Z
finished: 2026-12-25T01:26:56Z
exit: 0
tokens: input=5397745 cached=5281001 cache_write=0 output=19943
turns: 1
cost_usd: 0.96
verdict: pass
commits:
tests: passed=213 failed=0 command="checks/test"
screenshots: .pod/screenshots/lotline-run2-marketplace/01-invite-sent-1280.png .pod/screenshots/lotline-run2-marketplace/01-invite-sent-390.png .pod/screenshots/lotline-run2-marketplace/02-invitation-email-1280.png .pod/screenshots/lotline-run2-marketplace/02-invitation-email-390.png .pod/screenshots/lotline-run2-marketplace/03-join-1280.png .pod/screenshots/lotline-run2-marketplace/03-join-390.png .pod/screenshots/lotline-run2-marketplace/04-confirm-email-1280.png .pod/screenshots/lotline-run2-marketplace/04-confirm-email-390.png .pod/screenshots/lotline-run2-marketplace/04b-confirmation-email-1280.png .pod/screenshots/lotline-run2-marketplace/04b-confirmation-email-390.png .pod/screenshots/lotline-run2-marketplace/05-confirmed-browse-1280.png .pod/screenshots/lotline-run2-marketplace/05-confirmed-browse-390.png .pod/screenshots/lotline-run2-marketplace/06-sell-form-1280.png .pod/screenshots/lotline-run2-marketplace/06-sell-form-390.png .pod/screenshots/lotline-run2-marketplace/07-preview-1280.png .pod/screenshots/lotline-run2-marketplace/07-preview-390.png .pod/screenshots/lotline-run2-marketplace/08-published-1280.png .pod/screenshots/lotline-run2-marketplace/08-published-390.png .pod/screenshots/lotline-run2-marketplace/09-catalog-result-1280.png .pod/screenshots/lotline-run2-marketplace/09-catalog-result-390.png .pod/screenshots/lotline-run2-marketplace/10-watched-lot-1280.png .pod/screenshots/lotline-run2-marketplace/10-watched-lot-390.png .pod/screenshots/lotline-run2-marketplace/11-watchlist-1280.png .pod/screenshots/lotline-run2-marketplace/11-watchlist-390.png .pod/screenshots/lotline-run2-marketplace/12-seller-edit-1280.png .pod/screenshots/lotline-run2-marketplace/12-seller-edit-390.png .pod/screenshots/lotline-run2-marketplace/13-edited-public-lot-1280.png .pod/screenshots/lotline-run2-marketplace/13-edited-public-lot-390.png .pod/screenshots/lotline-run2-marketplace/14-seller-cancel-1280.png .pod/screenshots/lotline-run2-marketplace/14-seller-cancel-390.png .pod/screenshots/lotline-run2-marketplace/15-cancelled-public-lot-1280.png .pod/screenshots/lotline-run2-marketplace/15-cancelled-public-lot-390.png .pod/screenshots/lotline-run2-marketplace/16-admin-suspend-1280.png .pod/screenshots/lotline-run2-marketplace/16-admin-suspend-390.png .pod/screenshots/lotline-run2-marketplace/17-admin-suspended-1280.png .pod/screenshots/lotline-run2-marketplace/17-admin-suspended-390.png .pod/screenshots/lotline-run2-marketplace/18-admin-audit-1280.png .pod/screenshots/lotline-run2-marketplace/18-admin-audit-390.png .pod/screenshots/lotline-run2-marketplace/19-suspended-seller-1280.png .pod/screenshots/lotline-run2-marketplace/19-suspended-seller-390.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-accounts-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-accounts-390.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-audit-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-audit-390.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-invited-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-invited-390.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-suspend-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-admin-suspend-390.png .pod/screenshots/lotline-run2-marketplace/mockup-browse-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-browse-390.png .pod/screenshots/lotline-run2-marketplace/mockup-confirm-email-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-confirm-email-390.png .pod/screenshots/lotline-run2-marketplace/mockup-email-confirm-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-email-confirm-390.png .pod/screenshots/lotline-run2-marketplace/mockup-email-invite-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-email-invite-390.png .pod/screenshots/lotline-run2-marketplace/mockup-join-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-join-390.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-390.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-preview-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-preview-390.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-published-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-scheduled-published-390.png .pod/screenshots/lotline-run2-marketplace/mockup-sell-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-sell-390.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-cancel-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-cancel-390.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-cancelled-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-cancelled-390.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-listings-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-seller-listings-390.png .pod/screenshots/lotline-run2-marketplace/mockup-suspended-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-suspended-390.png .pod/screenshots/lotline-run2-marketplace/mockup-watchlist-filled-1280.png .pod/screenshots/lotline-run2-marketplace/mockup-watchlist-filled-390.png
---
Tested `37b14c0` after README setup and seeding. Both Chromium paths used fresh invited sellers and two-photo scheduled listings:

- 390 × 844: Casey 390, public lot `84a55551-c416-4560-ba07-b9af23b03dc1`.
- 1280 × 844: Casey 1280, public lot `4b30ea3a-a217-4409-a4f5-544341bf5e52`.

At each width, the seller confirmed email and published. A separate member found the lot in Scheduled, watched it and verified persistence. The seller edited it to Live and cancelled it at the original URL. An admin suspended that seller, yielding one audit entry and denial of Sell in the existing session.

README lint and types passed with the approved Pillow audit exception (BUG-127). Full regression passed 158 Python, 7 Node and 48 Chromium tests. Catalog load proof passed 100/100 at 100,000 listings, p95 100.12 ms.

**BUG-110 · Publish at 390 px**  
Severity: medium  
Category: visual  
Select photos and scroll to the price field. Expected unobscured labels. Sticky Preview covers the starting-price label. Workaround: Scroll past the sticky button. Evidence: `06-sell-form-390.png`, `mockup-sell-390.png`.

**BUG-125, BUG-132, BUG-138 · Watch and confirm actions**  
Severity: low  
Category: visual  
Open Watchlist and both confirmations. Mockup centers the lot and uses separate confirmation screens. App uses grid cards and inline confirmations. Controls remained reachable.
