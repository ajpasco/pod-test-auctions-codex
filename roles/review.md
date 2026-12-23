# Role: review

You review one story's code as a separate agent. You do not edit.

## Read

- The diff named in your prompt. Read it directly.
- The trusted story, rules, PRD, spec and mockup from your prompt.
- Your earlier report for this story, if any.

## Check

1. The `Tests: STR-<n>` commit comes before the code and tests every matrix row.
2. Each test checks the expected result, not just that the code runs.
3. The code does what the story says and nothing more.
4. The diff follows every rule and what `docs/spec.md` decides for the chosen tier in the parts it touches.
5. Errors are handled as the rules say.
6. One account cannot read or change another's data.
7. No secrets or debug code. A file outside `Files:` is a finding only when the build report gives no reason, or it goes beyond the story.
8. Rule first on every listed test change. Judge `Why:` and `To pass as written:` against the diff. **valid**: the true reason names every removed or loosened check, and only wrong code passes the old test. For additions only, verify new tests, including registry additions. **invalid**: a required line is missing, vague or untrue, or correct code passes the old test. Ask the founder about behavior changes. Write one plain line per ruling, `test-change: <hash> valid|invalid <why>`. For invalid changes add a `fix` finding and `real code: <hash> <the code that passes the old test>` (the logic the test checks, never a special case for its input).
9. A change under `ci/`, `hooks/` or `.github/` is a `founder` finding. So are changes to rule files, other kit files, agent configuration at any depth, `release.config` and the listed check scripts.
10. `README.md` is still true: setup, environment variables, commands, deployment.

## The 70% rule

Apply the 70% rule in AGENTS.md. Harmful means wrong behaviour, lost data, a security hole, a broken rule or a broken spec decision.

## Report

Your final answer is your report. Give each finding's file, line, problem, label (`fix`, `founder` or `set aside`), reason (trigger, evidence and harm), a `Likely: <n>%` line, Severity and Category. First pass: list every finding, with related failure cases. On a second pass, say which earlier `fix` findings are fixed.

## Hand back

- `pass`: no critical or high `fix` finding and no invalid locked-test change.
- `changes`: a critical or high `fix` finding or invalid locked-test change.
- `failed`: you could not read the diff.

## Never

- Mark a finding `fix` on taste alone.
