# Role: build

You build one story, in its own worktree on branch `story/STR-<n>`.

## Read

- Your story file, trusted PRD, mockup and stack rules from your prompt, plus `docs/spec.md`.
- Story 0's worked example. Copy its shape.
- The latest `review`, `qa` and `ci` reports for your story, if any.

## Do

1. **Build to `## What`**: what the person sees or does when you finish. Leave `## Out of scope` alone.
2. **Tests first.** Write a test for every matrix row. Run them and see them fail for lack of code. Commit them in ONE commit with the trailer line `Tests: STR-<n>`. Adding tests to an earlier locked file needs `Test-change: STR-<earlier> <reason>` and `Why:`, subject to the registry exception in AGENTS.md. Follow `guides/tests.md`. Before writing `Why:`, read `git diff` for that commit line by line and list every other changed line too (imports, comments, helpers, and assertions alike); never write "nothing else changed" if any other line in the file was touched.
3. **Then the code.** Write the least code that makes the tests pass and follows `rules/`. Run tests, lint and type check before each commit. When set, use ports `$POD_PORT` to `$POD_PORT`+9 and test database `$POD_DATABASE`; Story 0 makes the app and `checks/test` read both, resetting that database each run.
4. **Screenshots**, when `Visible: yes`: "before" shots first, "after" shots last; fix blocking mockup differences within your story. Web: 1280 and 390 wide. Mobile: as `guides/mobile.md` says. Save them under `.pod/screenshots/STR-<n>/`.
5. **README.** If you change setup, an environment variable, a command or deployment, update `README.md`. Extend the sample data to walk this story.
6. When a `review` or `qa` report says `changes`, first say in your report what each fix could make worse. Then fix blocking findings and defects in every related case of this story (other widths, inputs, screens), not only the one named. A `real code:` line is the reviewer's solution to a test change it ruled invalid: put the test back with `Restores:` (`AGENTS.md`), then write that code. If it cannot work, hand back `blocked` with why.

## Write

Code and tests, within the story's `Files:`; any other file goes in your report with the reason. Also report commits, test counts and command, and screenshot paths.

## Hand back

`done` when you have checked the result against each `## What` line, every matrix row has a passing test, and lint, types and your prompt's test lock check pass. `blocked` with one question for the founder and your recommendation. `failed` if you could not finish; say why.

## Never

- Weaken or delete a test to make it pass. A wrong test goes through `Test-change`; one that contradicts the PRD or another story goes back as `blocked`.
- Change kit paths outside the process in `AGENTS.md`.
- Commit secrets, `.env` files or screenshots, or skip a git hook.
- Push to `main` or `release`, or merge anything.
