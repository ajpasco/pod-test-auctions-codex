# Adopting an existing app

Adoption learns what the app does, shows where the code does it, then makes the first change safely. It changes no product behavior. The orchestrator asks and reads reports; `survey` and `survey-check` read the code, `stories` writes Story 0. Save the founder's answer under `## Founder's words` with paths to any specifications offered, as the welcome does.

## Rules in place

The team's rule files stay where they are. `docs/spec.md` lists them under `## Rules in place`, one line each: `` - `<path>`: <scope> ``. `run-role` names the root `AGENTS.md` and `CLAUDE.md` and each listed file to every role, review included. Nobody copies, renames or rewrites them. Put links or founder bug rules in `rules/project.md` (kit text within 150 words) and stack guidance in `rules/<stack>.md` only if needed. With no conventions, show the survey's short draft for approval. Show the founder any conflict with the kit, and any needed file that could not be read.

## Feature files

Any app may keep feature files. `docs/prd.md`'s `## Features` indexes one `docs/features/<feature>.md` per feature a user would name, about a page:

```
# <Feature>
Roles: <user roles that use it>
Shares with: `docs/features/<other>.md` (<shared code or data>)
## What it does
REQ-<n> claims with `As built:` and `Tested:`
## Gotchas
Limits, assumptions, undelivered promises, parts not read
```

No story edits them yet.

## Private files

`private=<path>` lines in `pod.config` list them, exact. `run-role` closes them to read and planning roles; the test lock refuses a story pull request that changes one. Build, QA and fix keep access. Adding a path is a kit change to `pod.config`.

## Baseline (option C)

The only source is CI results for the exact commit surveyed; 0.6.5 runs no local baseline. Name what exists before asking, and wait. Only on yes record `Baseline: CI <run> on <commit>` in `docs/spec.md`; otherwise `Baseline: not run`, why and the command if known. Without a baseline, under "theirs" an old failing test blocks the adoption merge; under "ours" it stays outside the new harness. A failing required check still needs fixing.

**Inherited failures.** A serious failure may stay only if the approved baseline proves the identical failure on the original commit. File a bug with the evidence yourself, without asking, and skip only that exact test by name in the comparison, visibly. Never skip a suite or bypass a required check. Fix serious inherited bugs before new features. A changed or unproven failure is a new bug: file it the same way, never skipped.

## Story 0

Record `Harness: theirs` or `Harness: ours` in `docs/spec.md` and `stories/STR-0.md`.

- **Theirs**: `checks/*` call the project's commands; journey tests go in new files in its framework.
- **Ours**: a pod harness beside the team's suite; their commands and CI run unchanged.
- **No tests**: the pod harness, without asking; it is the project's first suite.

`stories/STR-0.md` asks for tests of the core flow and each main journey at the highest level that runs. Each test is shown passing, then failing under a named temporary break that is never committed. Commit only the new tests with `Tests: STR-0`, then wire the checks. No product code changes; review rejects one and flags any edit to an older test for the founder. QA captures real screens, or a command-line tool's or API's actual output, and lists what could not run under "Not checked".

## Confirm, then fit

Nothing is rated or filed before the founder confirms the documents. On a correction, update the documents, recheck the changed evidence and show the latest findings. Then file the survey's notes as bugs; `stories` writes Story 0 and reports rule conflicts. The adoption stop shows Story 0's test plan, baseline, bugs, rule conflicts, any rule draft, the branches, the rule changes `--findings` shows (this worktree, uncommitted and unpushed changes included, against the default branch), what the merge changes and the cost.

## Branches

The default branch is `branch.main` in `pod.config`: `run-role`, the test lock, `--findings`, `pre-push` and `pod-lock.yml` use it. Nothing targets the team's release branch; with `branch.release=<name>` in `pod.config`, `pre-push` refuses every push to it. Say which CI judges which pull requests. Show any conflict with the team's branch rules before the first push: the founder adopts with the kit's branches or stops.

## Before Story 0

Explain the deployment triggers in `.pod/adopt/map.md` before pushing. With the founder's yes, require the ordinary checks on `batch/adopt`, not yet the test lock, and prove one blocks a throwaway pull request into it, a hosted app included: a named temporary break that fails a check and triggers no deployment. Without CI, the kit's `pod.yml` supplies it. Close it unmerged. If blocking cannot be shown, stop before the build. Give each story worktree the batch worktree's `core.hooksPath` and `pod.hooks.chain` with `git config --worktree`.

## The adoption merge

Build, review and check Story 0 on the batch. The first `batch-review` uses the batch's kit and compares with the default branch. Run `BASE_REF=<default> ci/test-lock.sh origin/<default> batch/adopt` and the project checks. Keep every existing required check, verify the new checks ran and passed on the pull request, and tell the founder which failures GitHub can block on this first merge: the hosted test lock starts after it. Wait for the founder to merge.

Right after the merge, with the founder's yes, require the checks and test lock on the default branch and `batch/*`. Prove a bad locked-test change is blocked and a clean one passes, closing both unmerged. Without that proof, stop. Ask separately before any other hosted operation.

## Story 1

Start only once both proofs after the merge pass. Return to the usual feature flow. Learn any newly affected area, update the PRD and spec for the change and plan only the new work. Keep Story 0. Built requirements need no stories. Draw only new or changed screens. Deployment stays the project's own. Never run a deployment, paid script or migration against live data.
