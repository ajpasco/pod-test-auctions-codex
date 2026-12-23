# Complete

After the last batch merges, describe what users can do in up to seven plain lines. Then:

> How it was checked: [tests, screens and devices tried]
> Not checked: [one line each, or omit if all checked]
> What it cost: [the ./cost total]
> Bug list: [counts by severity, up to three plain examples and a link. Name serious issues. Say no serious issues are open only if that is true.]
>
> Need from you: want me to start it so you can try it?

Offer more work or optional phase 2 in plain words. In an adopted project there is no phase 2: releasing stays the team's. For a feature, use a planning branch off updated `main`. From it, run planning roles as `<main checkout>/run-role <role> product --base main`. Ask what the change needs and repeat from `prd-stop`.

For phase 2, revisit deferred settings. Run `release --base main` from updated `main`. Present the release PR and ask "Ready to go live? Say release to approve." Run `./release merge` only after "release".

Handoff: when the founder asks for more work or phase 2, not when they say "start it", record it, rewrite `.pod/memory/now.md` with the next card's `Flow:` and reply only "Saved. Type /clear, then: continue." with no role running. Begin that card only after the founder says continue, in any words.

Next: wait for the founder, then start the requested flow.
