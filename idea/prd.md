# PRD: Verifiable live auctions

Dec 17, 2026 · @Allan Pasco

## Summary

An online auction app where auctions end fairly and anyone can check every result. Sellers list items. Bidders set a maximum and the app bids for them, with the price updating live. A bid in the last two minutes extends the auction, so last-second bids gain nothing. When an auction closes, anyone can confirm from its public bid log that no bid was changed and that the winner and price followed the rules.

The first version is invite-only, prices in US dollars, and payments run only in a payment provider’s test mode, so no real money moves. It is also the public proof build for pod-works. The app was picked because it is hard to build correctly: simultaneous bids, timed closes, money and permissions. Every claim in this PRD has a test that will be published.

**Core flow:** a bidder finds a live auction, sets a maximum bid, watches the price change live, wins when the auction closes, pays, and checks the result on the auction’s verify page.

## Problem

Online auctions with a fixed end time reward the last-second bid, and bidders cannot check what actually happened.

- **Last-second bidding.** With a fixed end, the best tactic is to bid at the final moment, so timing and connection speed decide the winner. [Roth and Ockenfels (2002)](https://stanford.edu/%7Ealroth/papers/eBay.veryshortaer.pdf) compared eBay’s fixed end time with Amazon’s former rule, which extended an auction until ten minutes passed with no bid. In their data, 40% of eBay computer auctions and 59% of eBay antiques auctions got a last bid in the final five minutes; on Amazon, about 3% did.
- **Shill bidding.** A seller, or a friend of the seller, can bid on the seller’s own item to push the price up. Bidders usually cannot tell.
- **No record to check.** Bidders see a price and a winner, but no record they can check themselves. If the site made a mistake or a bid was changed, nobody outside could tell.

This app answers all three: closes that extend after a late bid, no bidding on your own items, and a public bid log that anyone can check.

## Goals and non-goals

The first version succeeds when auctions end fairly, every result checks out, and the app passes its published production tests.

**Goals**

1. **Fair endings.** A late bid extends the close, and the highest maximum bid always wins.
2. **Checkable results.** Anyone can check any closed auction from its public log, on the site or with a separate verifier.
3. **Production quality.** The app stays correct under simultaneous bids, timed closes and restarts, and the tests that show it are public.
4. **Proof for pod-works.** pod-works builds the app, and its scorecard, cost and pull requests are published.

**Measures of success**

- No failed proof tests at launch (see Published proof tests).
- Every closed auction passes verification.
- At least one live auction event runs with invited users.

**Non-goals for the first version**

- Real money, payouts to sellers, shipping and taxes.
- Buy-it-now, reserve prices, sealed bids (planned for version 2) and currencies other than US dollars.
- Messages between users, disputes, returns and recommendations.
- Native mobile apps. The web app works on phones.
- Catching a seller who bids through a second account, beyond what the public log lets others spot.

## Users

There are four kinds of user. One account can both bid and sell.

| User | Wants | Can |
| --- | --- | --- |
| Bidder | To win items at a fair price and always know where they stand | Search, watch, bid, pay, rate the seller, verify auctions |
| Seller | To sell to the highest real bidder, without losing to timing tricks | List items, edit or cancel before the first bid, follow bids, rate the buyer |
| Admin | To keep the marketplace clean and invite-only | Invite users, remove listings, suspend accounts. Cannot change any bid. Every admin action is logged. |
| Visitor or auditor (signed out) | To browse, or to check an auction | Browse, search, read public bid logs, run the verifier. Cannot bid or sell. |

## Journeys

JRN-3 is the core flow. Each journey runs start to finish.

**JRN-1 · Join by invite**

1. Open the invite link from the email.
2. Enter a display name, email and password (typed twice).
3. Confirm the email from the message the app sends.
4. Land on the browse page, signed in.

**JRN-2 · List an item**

1. Choose Sell.
2. Add a title, description, category, one to eight photos, a starting price and a length of 1, 3, 5 or 7 days.
3. Start now or at a set time within the next 7 days.
4. Preview, then publish. The listing shows as Scheduled or Live.

**JRN-3 · Bid (core flow)**

1. Find a live auction by search or browsing.
2. See the current price, time left and number of bids, all updating live.
3. Enter a maximum bid and confirm. The confirmation says the most you could pay.
4. Get a receipt for the accepted bid. The app bids for you up to your maximum.
5. Get an email if someone outbids your maximum.

**JRN-4 · Extended close**

1. A bid arrives in the last two minutes.
2. The end moves to two minutes after that bid. Everyone watching sees the new end within a second.
3. This repeats until two minutes pass with no bid, and then the auction closes.

**JRN-5 · Win and pay**

1. The auction closes. The winner and the seller get an email.
2. The winner pays within 48 hours, in test mode.
3. The order shows as paid, and buyer and seller rate each other.

**JRN-6 · Verify an auction**

1. Open any closed auction and choose Verify.
2. The checks run in the browser, and each shows pass or fail.
3. Download the log and run the separate verifier, if wanted.
4. A bidder can confirm their receipt appears in the log.

**JRN-7 · Remove a listing (admin)**

1. Find the listing and remove it, giving a reason.
2. If it had bids, the auction is cancelled and its bidders get an email.
3. The removal appears in the auction’s public log and in the admin log.

**Auction lifecycle**

*Diagram: A late bid keeps an auction live; it closes only after two quiet minutes (auction lifecycle · 8 states)*

Listings show Scheduled, Live, Sold, Unsold or Cancelled (REQ-2). Paid and Unpaid are order statuses (REQ-8).

## Requirements

Each requirement has numbered acceptance criteria that a test can check.

**REQ-1 · Invite-only accounts**

- AC1: Only someone with an unused invite link can sign up. A link works once and expires after 7 days.
- AC2: Display name is required, 2 to 30 letters, numbers or spaces, and unique. Email is required, valid and unique. Password is required, at least 12 characters, and typed twice. Each field shows what to fix when it is empty or wrong.
- AC3: An account cannot bid or sell until its email is confirmed.
- AC4: A forgotten password can be reset with an emailed link that works for 1 hour.
- AC5: After 5 wrong passwords in 15 minutes, sign-in for that email pauses for 15 minutes.

**REQ-2 · Listings**

- AC1: Title (required, up to 80 characters), description (required, up to 2,000), category (required, from a fixed list), photos (1 to 8, JPEG, PNG or HEIC, up to 10 MB each), starting price ($1.00 to $10,000.00), length (1, 3, 5 or 7 days), start (now, or a set time within 7 days). Each field shows what to fix when it is empty or wrong.
- AC2: A seller can edit or cancel a listing until its first bid. After that, only an admin can cancel it.
- AC3: A listing shows one status: Scheduled, Live, Sold, Unsold or Cancelled.

**REQ-3 · Automatic bidding**

- AC1: A bidder enters a maximum, and the app bids for them, one increment at a time, only as far as needed to lead.
- AC2: Increments are $0.50 below $10, $1 from $10, $5 from $100, and $25 from $1,000.
- AC3: The current price is the second-highest maximum plus one increment, never above the leader’s maximum. With a single bidder, it is the starting price.
- AC4: When two maximums are equal, the earlier bid leads.
- AC5: A new maximum must be at least the current price plus one increment. The leader can raise their own maximum without raising the price.
- AC6: A seller cannot bid on their own listing, whether through the page or by calling the server directly.
- AC7: Bids cannot be withdrawn.
- AC8: Before confirming, the bidder sees the most they could pay. An accepted bid returns a receipt with its sequence number and a code.

**REQ-4 · Extended close**

- AC1: A bid accepted in the last 2 minutes moves the end to 2 minutes after that bid. There is no limit on extensions.
- AC2: The server’s clock decides. A bid counts only if the server accepts it before the end.
- AC3: A bid that arrives after the end is refused with “This auction has ended.”
- AC4: An auction closes exactly once, within 1 second of its end time, even if the app restarts around that moment.
- AC5: At the close, the highest maximum wins (the earlier one on a tie), and the price follows REQ-3.

**REQ-5 · Live updates**

- AC1: Price, bid count, end time and the viewer’s own status (“You’re winning” or “You’ve been outbid”) update on every open page within 1 second, without reloading.
- AC2: If the connection drops, the page says “Reconnecting” and catches up when it returns. It never shows a stale price as current.
- AC3: Every viewer sees the same price and end time once updates arrive.

**REQ-6 · Search and browse**

- AC1: Search words in titles and descriptions. Filter by category, price range and status (Live, Ending soon, Scheduled). Sort by ending soonest, newest or price.
- AC2: Results show 24 to a page, with next and previous pages.
- AC3: With no results: “No auctions match. Try fewer words or another category.”

**REQ-7 · Watchlist and email**

- AC1: A signed-in user can watch or unwatch any auction and see their watchlist.
- AC2: Emails go out for: outbid, ending within 1 hour (watched or bid on), won, lost, sold, unsold, payment received and listing removed.
- AC3: Each email is sent once, even when sending is retried.
- AC4: Users can turn off each email except won, sold and listing removed.

**REQ-8 · Payment (test mode)**

- AC1: The winner pays the final price within 48 hours, in the payment provider’s test mode.
- AC2: A payment is recorded once, even if the provider reports it more than once.
- AC3: The seller fee is 5% of the final price, rounded to the nearest cent, and is recorded with the amount owed to the seller. No money is paid out.
- AC4: Unpaid after 48 hours, the order becomes Unpaid and the seller gets an email. The buyer’s profile shows how many orders they left unpaid.
- AC5: Card details never reach the app. Only the provider’s reference is stored.

**REQ-9 · Ratings**

- AC1: After payment, buyer and seller each rate the other once: 1 to 5 stars and an optional comment of up to 500 characters.
- AC2: A profile shows the average rating, the number of ratings and the latest 20 comments.
- AC3: Users cannot edit or delete ratings. An admin can remove an abusive one, and the removal is logged.

**REQ-10 · Public bid log and verify page**

- AC1: Every auction event (opened, bid accepted, extended, closed, cancelled) is added to the auction’s public log, in order. No entry is ever changed or deleted.
- AC2: Bidders appear as Bidder 1, Bidder 2 and so on, per auction. Display names and emails never appear in the log.
- AC3: While the auction is live, each bid entry holds a sealed fingerprint of the maximum. After the close, the maximums are revealed so anyone can recompute the result.
- AC4: The verify page runs every check in the browser and shows pass or fail for each: entries unbroken and in order, revealed maximums match their fingerprints, the rules give the same winner and price, no bids after the end, and no bids from the seller.
- AC5: The log downloads as a file, and a separate open-source verifier gives the same results as the page.
- AC6: A bidder can enter their receipt code and see their bid in the log.
- AC7: The final fingerprint of each closed auction is also published somewhere outside the app, so the app cannot quietly rewrite a log later.

**REQ-11 · Admin**

- AC1: An admin can invite users by email, remove a listing with a reason, and suspend or restore an account.
- AC2: No admin can create, change or delete a bid.
- AC3: Every admin action goes into an admin log that cannot be edited.
- AC4: Removing a listing that has bids cancels the auction and records it in the auction’s public log.

**REQ-12 · Failures**

- AC1: When an action fails, or the server does not answer within 10 seconds, the user sees “That didn’t go through. Try again.” What they typed is kept.
- AC2: A failed bid is never shown as accepted. A receipt appears only for an accepted bid.

**REQ-13 · How things read**

- AC1: Prices read like $1,234.50. Times use the viewer’s time zone and a 12-hour clock, such as Dec 20, 7:05 PM EST. Time left reads like 2d 4h, or 12m 30s under an hour.

## How verification works

Bidders do not have to trust the app. Three mechanisms make any later change to an auction’s record detectable.

1. **A chained log.** Each entry carries a fingerprint of the entry before it. Changing, removing or reordering any entry breaks every fingerprint after it, and the check fails.
2. **Maximums sealed until the close.** While the auction is live, a bid entry shows only a sealed fingerprint of the maximum, so other bidders and the seller never see anyone’s limit. At the close, each maximum is revealed. Anyone can confirm it matches its seal and recompute the winner and price from the rules.
3. **Receipts and an outside copy.** Every accepted bid gets a receipt. After the close, the log’s final fingerprint is published outside the app. A missing receipt, or an outside copy that does not match, shows the log was changed.

**What verification cannot show**

- That two accounts are not the same person. The public log still lets anyone look for suspicious patterns.
- That the app accepted every bid it was sent. A refused bid leaves no entry, but the bidder sees the refusal and can report it.
- That the people running the app never looked at a maximum. The app needs the maximums to bid for people. Verification shows the results followed the rules, not who saw what.

## Must-haves

These hold for every release. The numbers are first-version targets.

**Accounts:** invite-only, with email and password (REQ-1). A session ends after 30 days or at sign-out, and sign-out ends it on the server too.

**Data privacy**

| Data | Who can see it |
| --- | --- |
| Email | The user and admins |
| Display name, listings and ratings | Everyone |
| Bids | Everyone, but only as Bidder 1, Bidder 2 and so on in each auction’s log |
| Maximum bids | No one until the close, then everyone under the bidder’s pseudonym |
| Card details | Never stored. The payment provider holds them. |
| Passwords | Never stored in readable form |

A user can delete their account. Their log entries stay, because logs never change, but nothing links the pseudonym to them any more.

**Where it runs:** one hosted web app for users in the United States, on the host the tech spec chooses, with staging and production kept apart.

**What production-ready means here**

- **Permissions:** the server checks the signed-in user’s rights on every action, not just the page.
- **Abuse limits:** besides the sign-in pause (REQ-1 AC5), each account can place at most 20 bids a minute and send at most 20 invites a day.
- **Secrets:** none in code, logs or the browser. Dependency and security scans run on every change, with no high-severity findings at release.
- **Speed:** pages load within 2 seconds and a bid is accepted or refused within 500 ms, both for 95% of requests. Search answers within 1 second with 100,000 listings.
- **Load:** with 1,000 people watching one auction and 50 bids a second at its close, no bid is lost and updates still arrive within 1 second.
- **No lost bids:** an accepted bid survives restarts and deploys.
- **Backups:** at least daily, with a restore tested before launch and then monthly. Database changes can be reversed.
- **Releases:** deploys cause no downtime, and a bad release can be rolled back within 10 minutes.
- **Monitoring:** a health check, error alerts that reach the team within 5 minutes, and logs that hold user IDs but no other personal data.
- **Uptime:** 99.5% a month during the pilot.

## Published proof tests

Each test’s script and results are published with the pod-works scorecard, failures included.

| Test | What it does | Passes when | Covers |
| --- | --- | --- | --- |
| Last-second rush | 200 bids from 50 accounts in an auction’s final second | Exactly one winner with the highest valid maximum, correct extensions, nothing accepted after the final end | REQ-3, REQ-4 |
| Restart at the close | Stop the app at an auction’s end time, then start it again | The auction closes once, and the winner and seller each get one email | REQ-4, REQ-7 |
| Seller bids on own item | Call the server directly as the seller | Refused, with nothing added to the log | REQ-3 |
| Repeated payment event | Test mode sends the same payment event three times | Recorded once, and fee and seller amount reconcile to the cent | REQ-8 |
| Tampered log | Change one bid directly in the database | The verify page and the separate verifier both fail on that entry | REQ-10 |
| Cross-account probes | Try to read or change another user’s listings, orders, email and settings | Every attempt refused | Permissions |
| Load at the close | 1,000 watchers and 50 bids a second in an auction’s last minute | No lost bids, updates within 1 second, 95% of bids answered within 500 ms | Load, speed |
| Search at scale | Search across 100,000 seeded listings | 95% of searches answer within 1 second | REQ-6, speed |
| Backup restore | Restore last night’s backup into a fresh environment | The app starts and every auction log verifies | Backups |
| Rollback | Deploy a deliberately broken release, then roll it back | Working again within 10 minutes, with no accepted bid lost | Releases |
| Security scans | A standard web security scan, a secrets scan and a dependency audit | No high-severity findings | Secrets |

## Out of scope, assumptions and open questions

**Out of scope:** everything under Non-goals, plus bulk listing, seller storefronts and ads.

**Assumptions**

- The bidding rules (increments, the two-minute extension, the earlier bid winning a tie) are this PRD’s choices.
- Winners pay within 48 hours, and the seller fee is 5%.
- Maximums become public after the close, under pseudonyms.
- The tech spec chooses the payment provider. Only its test mode is used.
- The numbers under Must-haves are first-version targets.

**Risks**

- **Size:** this is the largest pod-works build so far, and its cost and time will be public.
- **Kit gaps:** pod-works’s guides do not yet name background jobs, scheduled tasks, repeated payment events, database transactions or race conditions, and this app depends on all five. Run a private dry run before the public build.
- **Marketplace duties:** going beyond invite-only test mode would bring fraud, prohibited items, disputes and taxes.
- **Brand:** the name and design must be original, with nothing taken from an existing auction site.

**Open questions**

1. What is the product called?
2. Where is each closed auction’s final fingerprint published, such as a public repository or a feed?
3. Should maximums be revealed to everyone after the close, or only to that auction’s bidders?
4. Can a leading bidder lower their maximum? This PRD says no.
5. Does the extension stay at 2 minutes, or get tuned after the pilot?

**Using this with pod-works:** for a fair proof run, give pod-works the Summary as your opening message and answer its questions from this document. Let its PRD role write its own PRD, then compare the two.
