# Story loop

Start after "build", a story merge or a `mid-batch` fix.

1. Start each `batch/<name>` from committed plans for four to six stories, or the rest. Graph plan: end batches between `./run-role --steps <N>` steps; run each batch by `graph-step`.
2. Before Story 0, set up GitHub as `guides/github.md` says. Story 0 is blocked without proof CI can refuse a bad merge.
3. Create each `story/STR-<n>` worktree from the batch. From it, use the batch launcher's absolute path for `build`, `review` and `qa`. For a bug use `fix`; use the trusted base from `mid-batch` when applicable.
4. When both pass, run `git fetch origin +refs/heads/<main>:refs/remotes/origin/<main>`, where `<main>` is `branch.main` in `pod.config`, else `main`. Run `BASE_REF=<batch> <batch path>/ci/test-lock.sh <batch> story/STR-<n>` from the story worktree. Open the story pull request into the batch and check it can merge before waiting on CI. Sync first if it conflicts. With `Full tests on: this computer` in the story worktree's `docs/spec.md`, run `<batch path>/run-role --tests STR-<n>` there and keep the report path it prints. Repeat `./run-role --wait` until it says no role is running; that report's `verdict:` line must say `pass`. Merge with a merge commit after it and CI pass. After a `fix` merges, add `Status: fixed` to its bug file on the batch. If CI fails, save its log as `.pod/reports/STR-<n>-ci-<UTC time>.md` in the story worktree. If either fails, rerun `build` or `fix`. But a `--tests` report with `exit: 124` hit `tests.minutes` in `pod.config`: rerun nothing; tell the founder and ask whether to raise that limit.
5. After QA and merge: at show-each pace, share the story's screenshots and keep building. At pause pace, for a `Product: yes` story, offer `demo`, show how to try it and wait for "go on". At straight-through pace, say in one line that the story merged, then start the next story in the same turn.

Next: repeat for the next story, read `mid-batch` for a decision or fix, or `batch-stop` when the batch is done.
