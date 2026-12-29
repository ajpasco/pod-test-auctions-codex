# Batch stop

Start after the batch's last story merges.

1. If the founder asked to re-rate bugs, commit "Re-rate every open bug." under `## Founder's words` in `docs/prd.md`. In the batch worktree run `./ci/severity-check.sh`; resolve all but missing-picture errors. Run `batch-review`, then batch `qa`; with `Full tests on: this computer`, first run `./run-role --tests <batch name>` and wait for its report, which batch `qa` then uses. Write batch review's corrections into each bug file. Fix blockers by `mid-batch`; refresh the checks.
2. Rerun `./ci/severity-check.sh`; it must pass. Open the batch pull request to the default branch, with the `./cost` total and unknown and not-recorded counts. Check it can merge before waiting on CI; sync if it conflicts. With `Full tests on: this computer`, run `./run-role --tests <batch name>` in the batch worktree at the pull request's head unless the last report's `commit:` line is that head. Keep the report path it prints, repeat `./run-role --wait` until it says no role is running, and that report's `verdict:` line must say `pass`. A `--tests` report with `exit: 124` hit `tests.minutes` in `pod.config`: rerun nothing; tell the founder and ask whether to raise that limit.
3. Offer `demo` before requesting the merge at every batch, at every pace. Show final QA screenshots. List every open bug not marked `When: later`, with its chance and proof, and ask "Which should I fix before you merge?" Name each open mockup difference plainly. Fix chosen bugs by `mid-batch`; show refreshed checks. Have the founder answer every outstanding batch review and QA `ask`, and each they put off since the last batch, quoting their words from `.pod/memory/log.md`: fix it now, put it on the bug list as `When: release`, or drop it?
4. Run `./run-role --findings` in the batch worktree. Ask "Will you merge the pull request into your main code?" End it with "After you merge, open a new session here and type: start pod-works."

Confirm the founder merged. Run `./run-role --kit-check` and pass on any line it prints. For Story 0's batch, with a host, deliver the deploy workflow in its own project PR to `main`.

Next: `story-loop` for another batch or `complete`.
