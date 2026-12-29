# GitHub setup

Read this before Story 0 when the project has no GitHub repository, or has one without the branches and protection below. Story 0 is blocked until CI has refused a bad merge.

## A new repository

Propose the name `<owner>/<name>`: the signed-in GitHub account (`gh api user --jq .login`) and the project folder's name. Check it first with `gh repo view <owner>/<name> --json visibility`; if it exists, see "A name that is taken" below.

Explain: private hides the code, but protecting it needs a paid GitHub plan (Pro or higher); public is visible to anyone, with protection on every plan. Say the answer also sets up and protects the branches pod-works uses, and proves CI refuses a bad merge with a throwaway pull request. Say GitHub may email the founder that its checks failed, and that this email is the safety test. Say that GitHub blocks the trigger the test lock runs on in new public repositories, so for public the setup also adds a repository Actions policy that allows it for the lock alone. Recommend private on a paid plan, else public. Then ask, last: "Should the GitHub repository <owner>/<name> be private or public?"

That answer is the founder's yes for all of the setup below, and for the name unless they give another. Do it without asking again:

1. Create the repository with that name and the chosen visibility. A name the founder gives instead is checked the same way first. If GitHub refuses the create, for example an organisation that does not let this account create repositories, stop and say so. Push the initial `main`, batch and `release` branches.
2. Protect those branches and `batch/*`: pull requests only, every job in `pod.yml` and `pod-lock.yml` required, no force-push or deletion, and checks not required when a branch is created. If GitHub refuses protection on a private repository, say that a paid plan or a public repository fixes it, and wait.
3. Public only: allow the test lock to run. `.github/workflows/pod-lock.yml` runs on `pull_request_target`, which GitHub refuses on new public repositories until an Actions policy allows it; without one the lock never starts and nothing can merge. Create the policy exactly so:

   ```
   gh api -X POST repos/<owner>/<name>/actions/policies -H "X-GitHub-Api-Version: 2026-03-10" --input - <<'EOF'
   {"name":"allow-pod-test-lock","enforcement":"active","conditions":{"workflow_path":{"include":[".github/workflows/pod-lock.yml"],"exclude":[]}},"rules":[{"type":"restrict_action_events","parameters":{"allowed_events":["pull_request_target"]}}]}
   EOF
   ```

   Keep `workflow_path` inside `conditions`: GitHub silently ignores it at the top level, and the policy then limits every workflow, `pod.yml` included. If GitHub refuses the policy, say so and wait.
4. Prove CI refuses a bad merge: open a throwaway pull request into `main` that adds one comment line to `pod.config` with no `Kit-change:` line, which the test lock must refuse, and never try the merge. The proof is both, on that pull request: its `test-lock` job ran and failed with `a kit pull request into main needs Kit-change: <reason> in a commit body` (`gh pr checks <number>`, then `gh run view <run id> --log-failed`), and `gh pr view <number> --json mergeStateStatus` says `BLOCKED`. Another job's failure, or the workflow's latest runs, prove nothing. If GitHub would merge it, protection is not in force: say so as in step 2 and wait. Close it and delete its branch only once both are shown.

   If the lock did not run on it, find out why before suggesting any setting: `gh run list --workflow pod-lock.yml --branch <branch>`. A run that ended `startup_failure` means GitHub refused the trigger: list the repository's policies with `gh api repos/<owner>/<name>/actions/policies -H "X-GitHub-Api-Version: 2026-03-10"`, which gives each one's `id`, name and enforcement but not what it covers. Read each in full with `gh api repos/<owner>/<name>/actions/policies/<id>` and the same header, and compare its `conditions.workflow_path.include`, `enforcement` and `rules[].parameters.allowed_events` with step 3. Fix a missing or wrong one, then close and reopen the pull request, since such a run cannot be re-run. If no run appears within five minutes, not even a failed one, and the policy matches step 3, ask the founder to enable workflows if the repository's **Actions** tab asks, else to switch Actions off and on: **Settings**, **Actions**, **General**, **Disable actions**, save, then the earlier choice, save. Then close and reopen the pull request, and read its proof again. Later, if jobs fail without starting because the Actions allowance is used up, tell the founder and wait; do not rerun a role.

## A name that is taken

Push nothing to an existing repository on the visibility answer. Say the name is taken, with its owner, name and visibility, and ask, last: "<owner>/<name> already exists and is <visibility>. Should I use it, or create the repository under another name?" To use it, follow "An existing repository". For another name, check it and ask the visibility question again.

## An existing repository

Name the branches and protection that are missing, say exactly what you would set, including the throwaway pull request that proves CI refuses a bad merge and the failure email GitHub may send for it, and for a public repository the Actions policy in step 3, and ask "Want me to do it?" Other people or the project's own deploys may rely on how it is set up now. On a yes, do it as above.
