# Mockup findings

After PRD round 8, headless Chromium captured all 209 sections at 1280 and 390 CSS pixels with JavaScript disabled. Each visible section had an opening link, all opening targets existed, and there were no duplicate IDs or horizontal page overflow. The page made no external requests with JavaScript enabled or disabled. Runtime spot checks confirmed the phone Menu and device themes. No role-switch control was present. Contact sheets were used to inspect 360 new or changed renders at both widths.

## Design checks

- Cards or tiles with no job: none found on the sampled renders. Catalog, confirmation, form, profile and email cards group related content.
- Oversized headings: none found on the sampled renders. The large featured heading is part of the founder’s mockup.
- Decorative gradients: none detected in the rendered sections.
- One layout on every screen: the catalog, lot, listing form and logs use distinct layouts. The status and email previews consistently use short single-column layouts.
- Main action beyond thumb reach or squeezed desktop navigation at 390: `live-lot` shows Review bid inside the phone dialog at 844 pixels. `browse` shows a fully visible Rolex catalog link before the 844-pixel viewport ends and places expanded filters after the catalog on phone. `sell` places Preview listing after the inputs in the long form.

## Browser follow-up

- The catalog renders three columns at 768 and four at 1440. Captures: `.pod/screenshots/prd-contact/browse-768.png` and `.pod/screenshots/prd-contact/browse-1440.png`.
- At 390 × 844, keyboard activation opened the lot dialog with focus on Close auction. Keyboard activation opened image zoom with focus on Close image. Escape dismissed the dialogs and returned focus to View auction. The 44-pixel Review bid control was fully within the visible lot dialog. The featured action displayed a 3-pixel focus outline and zero transition duration in the dark, reduced-motion sample. This spot check did not cover all dark-mode contrast or all hover and focus states.
- The open phone Menu renders every link at a measured 44 pixels tall. The continuation action in `extended` is also 44 pixels tall.

## PRD revision

- `other-featured` now links to a Rolex-only review, acceptance and receipt. The original wrong-lot finding remains in the committed design-check report.
- The current CSS gives mobile menu links a 44-pixel minimum height with 8-pixel gaps. The revised catalog includes desktop search, a phone search shortcut, 16-pixel phone gutters and a visible warning label. The featured illustration has its own width and focus rules.
- Chromium captured the revised sections and checked the named runtime controls. The independent design check remains paused. Round 8 changed captures are grouped in `changed-round8-<width>-<sheet>.png` under `.pod/screenshots/prd-contact/`. The earlier draft and captures used for the incomplete design recheck are preserved under `.pod/screenshots/archives/prd-round5-20261223T235217Z/`.
- At both widths, the new cancellation examples show sealed maximums and salts, inapplicable settlement and an illustrative independent copy. The late-payment examples preserve the original Unpaid email and show the corrected seller order separately. Changed captures are grouped in `.pod/screenshots/prd-contact/round4-1280.png` and `.pod/screenshots/prd-contact/round4-390.png`.

## Targeted transition checks

- Porsche: a $129,000.01 maximum was accepted at a $129,000.01 public price. Raising to $131,025 and then to $131,050 from the live extended screen preserved that public price and the leading position. The second raise returned receipt 50.
- Filters: typing Leica returned Leica M6 Classic in member, unconfirmed and signed-out catalogs. The member Cameras search with a $2,600 maximum showed only Hasselblad 500C/M.
- Orders: the winner’s `sold` view still reaches `order-due` and illustrative test checkout.
- Pending deletion: View listings opened `deletion-listings`, Create listing was disabled, and its With accepted bids action opened `deletion-leica` with Place bid and Raise maximum disabled. Both Keep listing and confirming the eligible Nikon cancellation returned to the restricted listing view. The existing order link remained available.
- Receipts: checking the same live Porsche receipt again returned to the live receipt. The saved closed receipt reached the closed result. Both failure previews emitted a Chromium download and saved JSON that matched `docs/leica-cancellation-failed-sample.json` byte-for-byte. The saved JSON contained no maximum or salt fields. The previous file-URL navigation finding was resolved in these checks.
- Listing: edited and published an offline scheduled draft. View public listing showed the same title and edited description. The seller list showed the lot with Edit and Cancel actions. The Edit form and Cancel confirmation identified the same title.
- Raw transitions: `.pod/memory/prd-round8-transitions.ndjson`. Saved files: `.pod/memory/round8-cancelled-check-failed-download.json` and `.pod/memory/round8-standalone-cancellation-failed-download.json`.
