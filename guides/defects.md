# Guide to defects

Record both lines for every defect and in every `stories/BUG-<n>.md`:

```
Severity: critical|high|medium|low
Category: data|security|core-flow|deploy|prd|visual|test
```

Pick one category and one severity. Use the category that describes the harm. A bug filed from a finding also copies its `Flow:` and `Chance:` lines. When a rating goes up to critical or high, delete the bug's `Founder's words:` line.

- Data and security defects are critical: someone can read or change data they are not entitled to, a secret or credential leaks, saved data is lost or corrupted beyond a simple redo, or the app wrongly does, or fails to do, something that causes significant harm and cannot reasonably be reversed, such as an unauthorized charge, a binding commitment, a wrong winner or a confirmed order that never goes through. Use those two categories only for these four, however they happen. Rate anything else by harm under the category that fits, such as a screen still showing after sign-out on the same device, a timing weakness, a rollback edge case, or a wrong value on screen.
- Broken deploy or CI is at least high: the release, the host or a CI check fails, including a test that will fail on a fixed date or has failed CI by chance more than once. Local tools, docs and housekeeping are prd.
- A broken flow (question 4 in `guides/findings.md`) is critical, or high with a simple way around: add `Workaround: <the step>. <tried | read>` to the report and bug story. Use `core-flow` for the product's core flow, otherwise the category of the harm, never `visual` or `test`. Data and security stay critical.
- Test-only defects are at most medium; one that breaks CI is deploy. Visual defects are at most high. In the built app a visual defect is at least high, and reported, even when the flow works, when any of these shows at 100% zoom, 1280 or 390 CSS pixels wide or a `guides/mobile.md` device size:
  1. Parts overlap that the mockup draws apart.
  2. Content is cut off, or the page scrolls sideways.
  3. An image is stretched or broken.
  4. Edges the mockup lines up sit 4 pixels or more apart.
  5. A part the mockup draws is missing or in another section.
  6. A hover or focus state the mockup draws never shows.
  7. Any other difference from the approved mockup that a user would notice without seeing the two side by side, such as a different order, weight or colour, or text 2 pixels or more larger or smaller.

  5 and 6 count only with the app's and the mockup's screenshots cited, and 7 with both screenshots or both measured sizes; without them, report the difference for QA to check. Differences due only to sample content do not count. A mockup difference that none of 1 to 7 covers is tiny and low. Other visual defects, and any in a mockup, are at most medium.
- A DECISION in `guides/findings.md`, a broken decision the founder made about the app, is at least high, such as where data is kept, a limit, a price or a tool they picked. It is critical when breaking it also breaks a flow or harms someone, even with a simple way around: this goes before the broken-flow rule. Mockup differences follow the list above.
- Rate other broken PRD criteria by impact.
- Last, the chance (question 2 in `guides/findings.md`): a defect the lines above rate critical or high is medium when its chance is occasional, rare or unknown. Data and security stay critical, and broken deploy or CI at least high.

For open bugs, `severity.<category>=<lowest>-<highest>` lines in `pod.config` replace a category's limits, and `## Bug severity` in `rules/project.md` adds plain rules. Data and security stay critical. To change them, commit `pod.config` alone as a kit change and sync it; then edit `rules/project.md`. Show the open bugs `./ci/severity-check.sh` rejects, then offer to re-rate the open bugs, even when it rejects none, and rerun it.

At the batch stop, also fix any bugs the founder chooses. Tiny mockup differences (`guides/findings.md`) are `release` bugs, fixed before the release in one STR story that lists them, built with `build`, `review` and `qa`, as `fix` takes one bug; each listed bug gets `Status: fixed` when that story merges. The founder may keep the app's version of one instead, and then the mockup is updated. The orchestrator files each `release` and `later` finding as a bug, with its `When:`, `Flow:`, `Chance:` and proof. When a bug's fix merges, or a PRD or mockup change fixes it, add `Status: fixed` to its file. Keep the approved story order. Ask the founder about each `ask` finding before its story merges.

In the final check, once every run is in, the other provider's too, run `final-pm-audit` for `product` the way the check runs its roles. Show the founder its list; they confirm it, adding, removing, moving or reordering, before any fix, and only what they confirm is fixed: the Must fix items not marked let through, and any other item they say to fix. The confirm lets no bug go live. After the confirm, not at each verdict, file each finding not fixed as a bug with its `When:`, `Flow:`, `Chance:` and proof, those not on the list too. File a critical or high one marked `later` as `When: release`. Letting a critical or high one go live takes the founder's yes by name; for the others, follow `guides/flows/complete.md`.

An invalid locked-test change always blocks review. Put it back through the process in AGENTS.md.
