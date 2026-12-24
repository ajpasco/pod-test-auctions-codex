# Lotline live auctions — Mockup spec

**A bidder should always know the current price, their private limit, and how to check the result.** On the featured Porsche, a $131,000 maximum takes the lead at $129,500. The receipt lets the bidder find that entry immediately and check the winner after the auction closes.

[Open the interactive mockup](https://lotline-live-auctions-jp.afootladle1.chatgpt.site) · Bidder experience · December 19, 2026

The demo starts with 12 live lots and one closed auction. It runs in one browser with simulated bids and no payments. To repeat the examples, select **Restart demo** from the profile menu. This clears local bids, receipts and saved lots.

## Browse and watch auctions

![The desktop catalog with a featured Porsche and four lots per row](preview/desktop.png)

**Featured auction.** Open on the 1989 Porsche 911 Turbo. Place the title, current bid, countdown, **View auction** and heart over the dark left side of the photo. Keep the subject clear on the right. The carousel controls cycle through the Porsche, Rolex and Eames chair.

**Live auctions.** Sort by **Ending soon** initially. Each card shows a photo, a heart at the upper right and a countdown at the lower left. Put the title, public price and bid count below the image. Update the clock every second and turn the timer red below 15 minutes.

**Search and refine.** Search the current view by title, category, lot number or location. Hide the featured banner while searching or browsing closed lots. Combine one category with price bounds and an optional next-hour filter. Offer **Most bids**, **Lowest price** and **Highest price** as alternate sorts. If nothing matches, offer **Clear filters**.

**Watchlist and My bids.** Selecting a heart toggles the saved state without opening the lot. Keep the heart in sync across cards, the banner and lot details. My bids includes every lot the bidder entered. Label each position **Leading**, **Outbid**, **Won** or **Lost**. A notification opens the affected lot.

## Place a maximum bid

Open the lot in a dialog over the catalog. On desktop, put the photo, zoom control, description and location on the left. On the right, show status, lot number, category, title, price, countdown, bid history, increment and bid form. On a phone, stack the photo, bidding controls and description in that order.

![Lot 1308 with a $131,000 maximum entered against a current price of $128,500](preview/lot.png)

1. **Enter a maximum.** Prefill one increment above the higher of the current price and the bidder’s last maximum. The plus and minus controls move by one increment. Accept whole USD amounts at or above the minimum. Keep invalid input visible and explain the permitted range beside the field.
2. **Review bid.** Show the lot, current bid, private maximum, time left and demo notice. **Edit bid** restores the entered amount. Only **Confirm bid** submits it. Disable confirmation while it is pending.
3. **Show the outcome.** An accepted bid gets a receipt even when another bidder remains ahead. Show the bidder’s maximum and public price separately. Offer **View lot** when leading or **Raise bid** when outbid, alongside **Check receipt**.

![Mobile catalog, bid review and confirmation with the bidder’s receipt](preview/mobile-bid.png)

**Why the Porsche shows $129,500.** Lot 1308 starts this example at $128,500 with a $500 increment. The previous leader’s hidden limit is $129,000. A $131,000 maximum takes the lead for one increment above that limit. A tie at $129,000 favors the earlier bidder. Count only the highest maximum per bidder when calculating the price.

**Final two minutes.** A bid accepted with less than two minutes remaining resets the clock to two minutes from acceptance. Show the extension on the receipt. At close, replace bid entry with the winning price, winner and **Verify result**. Reject a late confirmation without issuing a receipt.

## Verify a bid or a result

Open **Verify a bid** from navigation, or **Check receipt** from a confirmation. Accept a pasted code or a saved receipt. Display the bid sequence, a hyphen and the first 12 characters of that entry’s fingerprint in a copyable, monospaced field. Each demo generates its own codes.

![Live receipt verification, a verified closed result and the revealed bid log](preview/mobile-verify.png)

| State | What the bidder sees |
| --- | --- |
| Live receipt | Bid number, recorded time, fingerprint check and time to close. Other bidders’ maximums appear as **Sealed**. |
| Closed result | Revealed maximums, whether they match the sealed entries, the winner and final price. **View bid log** lists the newest bid first. |
| Unknown code | Keep the code in the field. Explain that there is no matching receipt and let the bidder retry. |
| Mismatch | Show **Check failed** and explain that the log and recorded result disagree. Keep the log available for inspection. |

**Save log** downloads JSON. The live export omits maximums and salts. The closed export includes both. The demo checks records held on the same device. It cannot establish that an independent copy agrees.

## Layout and visual system

| Viewport width | Catalog | Navigation and featured lot |
| --- | --- | --- |
| 961 px and up | 4 columns | Full navigation and inline search. Place the copy over the photo. |
| 741–960 px | 3 columns | Use a menu for navigation. Keep search visible. |
| 671–740 px | 2 columns | Collapse search to an icon. Stack lot details and scroll categories horizontally. |
| 670 px and below | 2 columns | Place the photo above the title and controls on a dark background. Keep both carousel buttons. |

**Spacing.** Center the page within 1,440 px. At a 1,440 px viewport, use roughly 78 px side margins, an 80 px header, a 26 px gap before the featured lot and 22 px between cards. At 390 px, use 16 px margins, a 67 px header and a 14 px column gap.

**Type and color.** Use Geist with tabular digits for countdowns and prices. At 1,440 px, set the featured title near 58 px, section titles at 32 px and card titles at 17 px. Use white surfaces, `#171719` text, `#69696E` secondary text and `#F44223` for primary actions. Pair green success and orange outbid states with words or icons.

**Components.** Use 22 px desktop banner corners, 16 px card corners and pill-shaped actions. Cap the lot dialog at 970 px and smaller dialogs at 472 px. Limit height to 90% of the visible viewport and scroll inside. Label icon buttons, preserve visible keyboard focus, support Escape to close and respect reduced motion.

## Handoff checks

- **Catalog.** In a fresh demo, select Cameras and set a $2,600 maximum price. Only the Hasselblad 500C/M remains. Save it, reload and confirm it appears in Watchlist.
- **Bid.** Submit the Porsche example once. Expect the count to rise from 47 to 48, one copyable receipt and a leading position at $129,500. Check that the live log hides competing maximums.
- **Closed sale.** Under **Verify a bid**, select the Technics SL-1200 MK2. All nine entries should match. The winning maximum is $790, the runner-up offered $770 and the $10 increment produces a $780 sale.
- **Responsive behavior.** Compare the catalog at 1,440, 768 and 390 px. Expect four, three and two columns respectively. Check that the price, time and primary action remain readable without horizontal page scrolling.

### Production boundary

The *Verifiable live auctions* technical spec assigns bid acceptance, increments, price, time and closing to the server. The production UI should show **Reconnecting** during interruptions, refresh on recovery and issue a receipt only after acceptance. The closed log and final fingerprint require an independent published copy.

The mockup covers the bidder journey. Account onboarding, seller tools, admin screens, multi-user updates, email delivery and checkout are outside this handoff.

