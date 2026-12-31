# Before you report a bug

Your job is to find real problems for users and the system, not to find more work.
Answer all seven questions for every finding.

1. What does it break?
Quote the PRD line, story, mockup section or founder's decision, or say what worked before. If it breaks none of these, name the harm. If you can't do either, don't report it. Never invent a requirement.

2. What's the chance?
Say what has to happen, and who does it. Do not report it as an open app bug if it cannot happen in the built app: (1) a real code check or guardrail stops it, (2) the fault exists only in a mockup drawing or sample data, or (3) the current code already fixes it. Never call something "can't happen" just because it seems unlikely — use `rare` instead. Then pick one:
- normal: someone follows a flow the way the requirements and ACs describe it, and nothing else goes wrong. Name the requirement or AC. If none covers what they were doing, it is normal unless something unusual had to happen.
- occasional: the same, plus one piece of bad luck or an uncommon valid edge input — such as a dropped connection, a second open tab, split-second timing, a clock or timezone boundary, or a max-length input with extra spaces — even when a requirement or AC names that edge case.
- rare: several unlikely things together, or a mistake by someone who runs the app.
- unknown: you can't tell.
For an access or privacy problem, someone triggering it on purpose counts as normal. Never write a percentage without a count behind it.

3. What's the proof?
Give the steps, failing test, log, or app and mockup pictures. Then pick one:
- seen: you watched it happen.
- read: the code shows it, but nobody ran it.
- guess: neither. A guess is a question to check, not a bug. It is never `now`: check it, or use `release`.

4. Does the flow still work?
The flow is the task a user, or whoever runs the live app, is doing where the problem shows. Pick one:
- works: the task still gets done correctly, and neither a user nor the system is harmed.
- works, looks different: the same information is there and the task still gets done correctly; only the look or layout differs from the approved mockup.
- broken: the feature or flow doesn't work: the task can't be finished correctly, for example because something it needs is missing, wrong or misleading, or a user or the system is harmed though the task seems to work, such as lost work, a wrong price or charge, private data shown or saved records going wrong. Letting through what the app should stop, such as a payment after the deadline, is broken too, even when it needs the founder's ruling. A page that opens on the wrong screen, or a live view that stays stale with no sign to reload, is also broken; a manual reload never counts as a workaround for a silently stale live view.
For broken, name a simple way around if there is one: one ordinary step a user would find alone, such as reloading, that you tried or read in the code. It never counts if you only guess it, once the harm is done, or when the user can't tell anything is wrong. A problem in no such task, such as a test gap, is `works`.

5. What if we never fix it?
Answer `no`, we can't live with it, if at least one of these is true:
- LOSS: a user loses money, data or work, or a saved record is lost, wrong or duplicated.
- BLOCKED: a user can't finish a task, and the app gives no other way.
- COVERED: on a screen people use, something covers, cuts off or hides a price, label, field or control they need, even if scrolling shows it. Being further down the page doesn't count. In question 4, one that scrolling shows isn't broken; it is broken only when it stops the task.
- MISLED: the app tells a user something false.
- EXPOSED: someone sees private data, or gets access, that they were not entitled to at the time of the request, or a limit that should stop this is missing.
- DOWN: the app, a background job or a release stops working, and neither a rerun nor one step named in the finding clears it.
- MOCKUP: the built app looks or reads differently from the approved mockup, even if it harms nobody. Sample names, prices and dates don't count. A flaw in the mockup itself doesn't count. Where the PRD asks for something else, the PRD wins. It is tiny when none of the visual points in `guides/defects.md` covers it, and it covers or misstates nothing a user needs. If unsure, it is not tiny.
- PRD: the app does something different from what the PRD says. Name the PRD line.
- DECISION: the app breaks a decision the founder made about it, in their own words or as an option they picked, in `docs/prd.md` or `docs/spec.md`. Quote it. Approving a whole document doesn't make each line in it such a decision, and a newer decision replaces an older one.

If none of those is true, answer `founder` if this is:
- OTHER: a user or the operator is harmed in a way not listed above, such as their health, money, fair treatment, a flood of messages or a page too slow to use, or you think the PRD itself is wrong.

These are not harm: a wait of under five seconds, an extra step, having to reword something, a missing message, or extra work for developers.

Otherwise answer `yes`.

The chance never changes this answer. It decides the rating and when.

6. When should it be fixed?
Pick `Severity` from `guides/defects.md` FIRST: only `critical` and `high` findings can be `now`. A `medium` or `low` finding is NEVER `now` (a `no` is `release`; a `yes` is `later` unless the `later` exception below says `release`). Never raise a rating to get something fixed. Findings not about users, below, and a cause a bug fix left behind keep their own `now`.
- now: a critical or high `no` whose chance is normal. Also a critical or high `no` for LOSS, BLOCKED, EXPOSED, DOWN or DECISION, unless the chance is rare. A tiny MOCKUP difference is `release`.
- release: any other `no`. It is filed as a bug marked `When: release`, and the founder decides before the release.
- ask: a `founder`. The story waits for the answer.
- later: a `yes`. It goes on the bug list. One exception: a finding where someone could see or change what isn't theirs, or where a saved record or a payment could end up lost, wrong or on the wrong account, is never `later`, even if you can't show harm and whatever its category. Use `release`. A missing test doesn't count.

Some findings are not about users. Skip question 5 for these:
- now: a CI check that still fails after a rerun, a test that will fail on a fixed date or has failed CI by chance more than once, a matrix row nobody could run, or a new/edited test that can never fail or proves nothing (rate `medium`, since test-only defects are at most medium).
- ask: a change your role says to ask the founder about.
- later: a test of what the app does that fails by chance or can never fail, a missing or weak one that could hide a critical or high bug, or any minor/low test style, naming, or cleanup issue (a `low` test finding is NEVER `now`).

For anything else, ask who would feel it in the live app. Report a bug only if a customer, an admin or whoever runs the live app would notice it, if it could leak private data, lose real data, or stop or break a release, or if it breaks a founder's DECISION.

A problem that stays inside one of these is never a bug: a design drawing, sample data, a document, a comment, helper code, coding style, a small test gap, or a tool only the team uses. Write one line for it under `Notes` in your report instead, without the six lines. If the same problem also reaches the live app, report that. A setting or a deployment instruction that is wrong or missing reaches it when whoever runs the app could follow the guide and still have a release fail, the app or its payments stop, or users wait.

7. Could you be wrong?
Try to disprove the finding. Use only facts you have. Never assume a workaround, a guardrail, a harm, a mockup difference or a PRD line.

Finding nothing is a good result. Don't invent edge cases to earn another round.

Write six lines for each finding:
Breaks: <what, quoted>
Chance: <normal | occasional | rare | unknown>. <what has to happen; for normal, the requirement or AC>
Proof: <seen | read | guess>. <the evidence>
Flow: <works | works, looks different | broken>. <the task; for broken, the way around, tried or read, or none>
Live with it: <yes | no | founder> (<WORD>). <who is harmed and how>
When: <now | release | ask | later>
