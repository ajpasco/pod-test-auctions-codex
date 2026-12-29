#!/usr/bin/env bash
# ci/project-check.sh test|lint|types: the Pod checks workflow's project check, run in the pull request's merge
# commit. It runs checks/<name>, except before Story 0: while checks/<name> is still the starter init wrote, a pull
# request that changes kit files only (ci/test-lock.sh --kit-paths) passes it, so a Kit-change can reach main.
set -eu
check=${1:-}
case $check in
    test|lint|types) ;;
    *) printf 'usage: ci/project-check.sh test|lint|types\n' >&2; exit 2 ;;
esac
script=checks/$check
starter=$(printf '#!/usr/bin/env bash\nprintf "fill in checks/%s\\n" >&2\nexit 1\n' "$check")
if [[ -f $script && ! -L $script && $(cat -- "$script") == "$starter" ]] && git rev-parse -q --verify 'HEAD^2' >/dev/null; then
    outside=()
    while IFS= read -r path; do outside+=(":(exclude,top,literal)$path"); done < <(bash ci/test-lock.sh --kit-paths)
    if git diff --quiet --no-renames 'HEAD^1' HEAD -- . "${outside[@]}"; then
        printf 'placeholder: Story 0 fills this in\n'
        exit 0
    fi
fi
exec bash "$script"
