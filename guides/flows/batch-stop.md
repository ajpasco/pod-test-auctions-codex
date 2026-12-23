# Batch stop

Start after all stories merge into the batch.

1. If the founder asked to re-rate bugs, commit "Re-rate every open bug." under `## Founder's words` in the batch's `docs/prd.md`. In the batch worktree run `./ci/severity-check.sh` and resolve errors. Run `batch-review`, then batch `qa` for the full regression; with `Full tests on: this computer` in `docs/spec.md`, first run `./run-role --tests <batch name>` and wait for its report, which batch `qa` then uses. Write the lines batch review corrects into each bug file. Use `mid-batch` for blockers and refresh the checks.
2. Open the batch pull request to the default branch, with the `./cost` total and unknown and not-recorded counts. Check it can merge before waiting on CI; sync first if it conflicts. With `Full tests on: this computer` in the batch's `docs/spec.md`, run `./run-role --tests <batch name>` in the batch worktree at the pull request's head unless the last report's `commit:` line is that head. Keep the report path it prints, repeat `./run-role --wait` until it says no role is running, and that report's `verdict:` line must say `pass`. A `--tests` report with `exit: 124` hit `tests.minutes` in `pod.config`: rerun nothing; tell the founder and ask whether to raise that limit.
3. Offer `demo` before requesting the merge at every batch, at every pace. Show final QA screenshots. Name each open mockup difference in plain words and ask "Which should I fix now?" Use `mid-batch` for chosen bugs, refresh batch checks and show results. Keep the rest in the backlog.
4. Run `./run-role --findings` in the batch worktree. Ask "Will you merge the pull request into your main code?" End the merge request with "After you merge, open a new session here and type: start pod-works."

Confirm the founder merged. Run `./run-role --kit-check` and pass on any line it prints. For the Story 0 batch, with a host, deliver the deploy workflow in its own project PR to `main`.

Next: `story-loop` for another batch or `complete`.
