# Mockup check

Use in `prd-stop` after each `prd` run that leaves a full mockup, before `prd-check`. If `prd` printed `render check: FAIL`, rerun it once first; it gets the failures. Name any left at the stop.

1. Use headless Chromium through Playwright, or the project's shared engines if widened by the founder. Install them temporarily if needed. If it will not start, say so at the stop; never try another engine or a visible browser window.
2. Open the absolute file URL of `docs/mockup.html` in separate pages 1280 and 390 pixels wide, with JavaScript disabled; for a phone-only product, 390 only. If the browser lays out wider than 390 pixels, load the page in a 390-pixel iframe. Verify opening links reach every visible screen, state and email section. Log any request to another site as a finding, on this load and on one with JavaScript enabled.
3. Empty `.pod/screenshots/prd/`, then capture each `section[id]` at each width in it. Name each PNG by ID and width.
4. Inspect screenshots of new or changed screens with your image tool; contact sheets count. At the stop, say if you have none. Check `guides/prd.md` rules on the render. Then, under `## Design checks` in `docs/mockup-findings.md`, write one line for each, found or not, naming any sections: cards or tiles with no job, oversized headings, decorative gradients, one layout on every screen, and at 390 a main action beyond thumb reach or squeezed desktop navigation. With script enabled, try any role switch.
5. Log failures in `docs/mockup-findings.md` by section ID, width, rule and `Severity:` from `guides/defects.md`, and remove resolved entries. Their reruns count with `prd-check`'s.
6. After `prd-check`, run `design-check` likewise until it opened all screenshots or the kit stops for the founder (three runs at most). On design problems in `--findings`, rerun `prd` once, then `design-check`. Put open sure medium findings, with screenshots, in "Which should I fix now?"; file others as bugs.

Next: run `prd-check` and step 6, then return to `prd-stop`.
