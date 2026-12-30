# Rules for this repository

Read this file, then your role in `roles/`. With no assigned role, follow `roles/orchestrator.md`. At each story, each stop and whenever a conversation opens with a summary, the orchestrator re-reads `.pod/memory/now.md` and its named card in `guides/flows/`. A card's `Handoff:` line ends the orchestrator's turn.

## Who decides

The founder decides at five stops.

1. Approve the PRD and mockup (if any) in words.
2. Pick an architecture tier.
3. Approve the story order and say build.
4. Merge the batch pull request into `main`.
5. Say release. That word approves merging the release pull request from `main` to `release`.

No agent approves, merges into `main` or releases on its own. Silence is not a yes.

## Rules for all work

- Tests first. Commit a story's tests in one commit whose message has the trailer line `Tests: STR-<n>` (`Tests: BUG-<n>` for a bug). Then write the code.
- CI locks those test files. A later commit may change one only with the trailer `Test-change: <id> <reason>` and two lines in the message body:
  - `Why:` what is wrong with the test, naming every check removed or loosened and why that is safe.
  - `To pass as written:` the real code that would pass the test unchanged, and why that code would be wrong (it breaks a requirement or another test). Real code means the logic the test is checking, never a special case for the test's input.
  If correct code could pass the test as written, the test is right: write that code instead. A story review rules on every test change; an invalid one is put back.
  - A change to a locked test gets its own commit, with no app code in it.
  - Never edit a locked test to add checks. Write a new test instead. Adding a whole new test to a locked file, with no line removed or changed and nothing added inside an existing test, still needs `Test-change:`, but with just the `Why:` line. A new test may go inside an existing group and bring its own helpers. Changing a helper that existing tests use is a test change.
  - Putting back a test that review ruled invalid: `Test-change: <id> put back <hash>` and a `Restores: <hash>` line. `run-role` checks the file matches and no ruling is needed.
  - The lock refuses `Test-change:` without `Why:`, except a put-back with `Restores:`.
  - Pure additions to a registry declared as `registry=path` in the trusted base's `pod.config` need no trailer. Removed or changed lines still do.
  - A weakened or invalid locked-test change is never a backlog bug.
  - A test that contradicts the PRD or another story is not a test change: hand back `blocked`; the founder decides.
- Use [the defect guide](guides/defects.md) for severity and category on every finding and bug story.
- The author never reviews its own work. A separate agent does every check, review and QA.
- Judge every finding by [the finding guide](guides/findings.md). The orchestrator asks the founder about an `ask` finding before that story merges, and shows every open bug not marked `later` before the release.
- Build each story in its own worktree on branch `story/STR-<n>`. Stories collect on `batch/<name>`, which reaches `main` by pull request. Push to `main` or `release` only to create them. Never use `--no-verify` on a commit or a push.
- Commit the kit files right after `init`, before any other work.
- Kit paths are `AGENTS.md`, `CLAUDE.md`, `roles/`, `guides/`, `run-role`, `design-brief`, `cost`, `release`, their `.cmd` wrappers, `hooks/`, `ci/`, `pod.config`, `.github/workflows/pod.yml` and `.github/workflows/pod-lock.yml`. A PR changing them in `main` must contain only kit changes in the merge result and have a `Kit-change: <reason>` line in a commit body. The founder merges it.
- Batch pull requests also protect `.github/workflows/`, `rules/project.md` and agent configuration at any depth: `AGENTS.md`, `CLAUDE.md`, `AGENTS.override.md`, `CLAUDE.local.md`, `.agents/`, `.codex/`, `.claude/` and `.mcp.json`. The merge result must match the batch on those paths and the kit, provided the head holds no commits from `main` that the batch lacks, or it must match `main` on those paths. Sync by merging `main` in a pull request to the batch.
- `checks/` is project-owned and exempt from the test lock. Story 0 fills in the test, lint and type-check scripts. Review and batch review report script changes as `ask` findings.
- `release.config` is a project file. It reaches `main` through a project pull request, directly or in a batch. `.pod/fallback` stays untracked.
- Stack rules live in `rules/<stack>.md`. The spec role writes them. Builders follow them; reviewers check against them. An exception the founder approved, listed in `docs/spec.md`, wins over the rule.

## Running a role

```
./run-role <role> <story-id> [--provider claude|codex] [--base <branch>]
```

Use a trusted `main` or `batch/*` launcher from this repository. The batch supplies policy unless `--base` names a base with identical kit paths. Story roles use trusted stories, rules, PRD, mockup and `docs/design/`; review, batch review and final review also get the approved `docs/spec.md`. Batch review runs in the batch worktree, reads its files and compares against `main` by default. Planning roles read working documents. Exit 0 means `done` or `pass`, 1 another verdict, 2 a usage or config error. The report path prints last.

## Report file

Each run writes one report to the path it is given, `.pod/reports/<story-id>-<role>-<UTC time>.md`:

```
role: build
story: STR-3
provider: claude
model: claude-opus-5-5
effort: medium
sandbox: full
started: 2026-11-30T16:00:00Z
finished: 2026-11-30T16:42:10Z
exit: 0
tokens: input=1200 cached=480000 cache_write=9000 output=3100
turns: 4
cost_usd: 0.21
verdict: done          (build, fix, prd, spec, stories, release: done | blocked | failed)
                       (prd-check, design-check, spec-check, review, qa, final-qa, batch-review, final-review: pass | changes | failed; qa, final-qa: or blocked; design-check: or incomplete; final-pm-audit: done | failed)
commits: 3f2a1bc 9d0e7aa
tests: passed=41 failed=0 command="npm test"
screenshots: .pod/screenshots/STR-3/before-desktop.png .pod/screenshots/STR-3/after-phone.png
---
What was done, in under 200 words. A report that checks work (`review`, `batch-review`, `qa`,
`final-qa`, `final-review` and each `-check`) has no word limit: it gives every finding, those already fixed and the
others. In `review`, `batch-review` and `qa`, each has its `When:`. Also in `final-qa` and `final-review`. `final-pm-audit`'s has no word limit either. For blocked: each question
for the founder, with a recommendation (prd may list several).
```

If an instruction breaks a kit rule, follow the kit rule. Put one line in every report: `Conflicts: none`, or `Conflicts: <the instruction> against <the kit rule and its file>`.

Write the whole report. `run-role` fills `role` through `cost_usd`, using `unknown` for missing usage or pricing and `not recorded` for tokens without Python 3. Leave unused `commits:`, `tests:` and `screenshots:` empty.

## Where files live

- `docs/prd.md`, `docs/mockup.html`, `docs/spec.md`: the product and its architecture.
- `docs/design-brief.md`: optional design guidance for the mockup.
- `stories/STR-<n>.md`: stories. `STR-0` is the production baseline. Older `S-`, `B-`, `R-` and `J-` ids stay as written.
- `.pod/reports/`: committed reports.
- `.pod/screenshots/`, `.pod/demo/`, `.pod/memory/`: local files.
