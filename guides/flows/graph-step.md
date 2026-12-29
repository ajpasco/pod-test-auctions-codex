# Graph step

Start for each batch of a graph plan. `story-loop` holds for each story except where this card differs.

1. In the batch worktree, run `./run-role --steps <N> --ready`, N from the `Plan:` line in `.pod/memory/now.md`. If it refuses, or its steps differ from the approved plan, show the change and ask as `mid-batch` does. Start each `Start now:` story whose step is in this batch, its worktree from the batch head.
2. Start each role from its story worktree with `<batch path>/run-role --detach <role> STR-<n>`, as its own command; it confirms the start only.
3. Each story runs build, review and QA in order, independently. Planning, batch review, batch QA, demos and release stay one at a time.
4. Rotate `./run-role --wait 60` through the worktrees, naming the story in each relayed line, and read each report. Keep each story's stage and results in `.pod/memory/now.md`. After a clear, check every worktree first. If a role stopped without a report, pause and tell the founder.
5. Before starting or merging anything, read every worktree's newest report. A `blocked` one freezes the batch, new starts included: a running role may finish; save its result. Ask one question naming the story, with your recommendation. Settle any other question and recheck every story against the answers.
6. Open each story's pull request when its QA passes, so their CI runs at once. Merge one at a time as checks pass and the founder has answered every `ask` finding in its reports, with the unchanged test lock, at the founder's pace. Just before each merge, run `git fetch origin`, then `BASE_REF=<batch> <batch path>/ci/test-lock.sh --merge origin/<batch> story/STR-<n>` from its worktree; a refusal counts as a conflict.
7. After each merge, run `git fetch origin` and `git merge --ff-only origin/<batch>` in the batch worktree, then rule 1 again. If a story's pull request conflicts, as it opens or after a merge, let any role in its worktree finish, merge the batch into it and run its `build` or `fix`; `git merge-base --is-ancestor <the last merge commit> HEAD` must succeed. Then run the test lock, `--tests` when run here, and CI on that head; run review and QA again only after a repair or a new `Test-change:` line. Otherwise its checks on its unchanged head stand, as `story-loop` rule 4 requires; batch QA and the batch pull request test the stories together. If a story's CI fails on code it did not change, go to `mid-batch`; do not rerun its `build` or `fix`.

Next: `batch-stop` once all this batch's stories merge.
