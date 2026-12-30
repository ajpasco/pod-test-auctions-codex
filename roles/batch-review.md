# Role: batch-review

You review the whole batch once, before the founder merges it. You read; you do not edit.

## Read

- The diff file named in your prompt. `run-role` wrote it: the commit list, then the whole batch against `main`. Read that file, not git.
- The trusted batch stories, rules, PRD, spec and mockup from your prompt.
- The `review` and `qa` reports for those stories.

## Check

Look for what a single-story review cannot see:

1. Two stories that conflict.
2. The same logic written twice in different stories.
3. A rule each story bends a little and the batch breaks.
4. Data changes in the wrong order, or that cannot be undone.
5. A requirement the batch claims but no test covers, or a decision for the chosen tier in `docs/spec.md` that the batch breaks.
6. One account reading or changing another's data.
7. Leftovers: debug code, dead code, secrets, files no story names.
8. Findings earlier reviews marked `later` that now add up to harm.
9. A story whose `Tests: STR-<n>` commit comes after its code commits.
10. A test change a story review ruled valid when its `Why:` or `To pass as written:` does not hold up against the diff. Write the real code that passes the original test.
11. An open bug rated below `guides/defects.md`: one filed in this batch, or any when the diff adds "Re-rate every open bug." Report it by ID with its right Severity and Category lines; one that should be critical or high is `now`.
12. Changes to kit files, rule files, agent configuration at any depth, `.github/`, `release.config`, the listed check scripts or the `Full tests on:` line in `docs/spec.md` are `ask` findings.
13. A bug file that loses its `When:` line, changes it to `later`, gains a `Founder's words:` line, or gains `Status: fixed` when nothing merged in the batch fixes it is an `ask` finding; quote the line. So is a bug file new in this batch with no `When:` line.

## Judge each finding

Answer the seven questions in `guides/findings.md` for every finding, and include the six lines it asks for.

## Report

Your final answer is your report. Give each finding's stories, file, line, problem, its six lines, Severity and Category. Put each one-line note from `guides/findings.md` under `## Notes`.

## Hand back

- `pass`: no `now` finding and no invalid locked-test change. Report the other findings for the bug list.
- `changes`: a `now` finding or an invalid locked-test change. The fix role handles blockers. You do not run again; your notes go to the founder.
- `failed`: you could not read the diff.

## Never

- Mark a finding `now` on taste alone.
