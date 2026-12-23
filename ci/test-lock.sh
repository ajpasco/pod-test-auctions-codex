#!/usr/bin/env bash
set -eu

# The tests-first lock. A commit whose body has `Tests: STR-<n>` (or BUG-<n>) locks the files it adds
# or changes, except for project check scripts under checks/. A later commit in <base>..<head> that changes or deletes a locked file needs
# `Test-change: <id> <reason>` naming one of the stories that locked it, plus a Why: line.
# Pure additions to registries declared in the base commit are exempt. Locks are read from
# all of <head>'s history, so a story cannot change an earlier story's tests unannounced.
# A merge commit answers only for what it changes itself. When every side held the lock, a locked
# file must end as git's own merge of the two parents would leave it. When only some sides held
# it, the file must end exactly as one of those sides had it. Anything else (a conflict
# resolution, undoing a side's change, a mode change, any locked change in an octopus merge)
# needs its own Test-change line unless it only adds registry lines.
# The v1.4 ids S-<n> and B-<n> still count and match STR-<n> and BUG-<n>, so older locks hold.
# Kit paths are checked in the prospective pull request merge. BASE_REF comes from the pull
# request metadata, and origin/main comes from the base repository.

die() { printf "test-lock: %s\n" "$*" >&2; exit 1; }
kit_files=(AGENTS.md CLAUDE.md roles guides run-role design-brief cost release hooks ci
    run-role.cmd design-brief.cmd cost.cmd release.cmd
    .github/workflows/pod.yml .github/workflows/pod-lock.yml pod.config)
if [[ $# == 1 && $1 == --kit-paths ]]; then
    printf "%s\n" "${kit_files[@]}"
    exit 0
fi
trial=""
if [[ ${1:-} == --merge ]]; then trial=yes; shift; fi
[[ $# == 2 ]] || die "usage: ci/test-lock.sh [--merge] <base> <head> | --kit-paths"
base=$(git rev-parse --verify --end-of-options "$1^{commit}") || die "invalid base: $1"
head=$(git rev-parse --verify --end-of-options "$2^{commit}") || die "invalid head: $2"
# --merge judges the merge commit GitHub would make of <head> into <base>, before it exists: two stories
# that each pass on their own can still merge into a change to a test one of them locked.
if [[ -n $trial ]]; then
    tree=$(git merge-tree --write-tree --no-messages "$base" "$head") || die "$2 does not merge cleanly into $1"
    head=$(GIT_AUTHOR_NAME=test-lock GIT_AUTHOR_EMAIL=test-lock@localhost GIT_COMMITTER_NAME=test-lock \
        GIT_COMMITTER_EMAIL=test-lock@localhost git commit-tree --no-gpg-sign "${tree%%$'\n'*}" \
        -p "$base" -p "$head" -m "Merge $2 into $1") || die "cannot make the trial merge"
fi
base_ref=${BASE_REF:-}
paths=$(mktemp)
trap 'rm -f "$paths"' EXIT
count=0
status=0
id_pattern="(STR|BUG|S|B)-[0-9]+"
tests_pattern="^Tests: ($id_pattern)$"
change_pattern="^Test-change: ($id_pattern)[[:blank:]]+[^[:space:]]"
why_pattern='^Why:[[:blank:]]*[^[:space:]]'
restore_pattern='^Restores: ([0-9a-f]{7,40})$'
put_back_pattern="^Test-change: $id_pattern put back ([0-9a-f]{7,40})\$"
kit_pattern="^Kit-change:[[:blank:]]+[^[:space:]]"
is_ancestor() {
    local result=0
    git merge-base --is-ancestor "$1" "$2" || result=$?
    ((result < 2)) || die "cannot determine ancestry of $1 and $2"
    return "$result"
}
# Sets id_canon to the current form of a story or bug id.
canon() {
    case $1 in
        S-*) id_canon=STR-${1#S-} ;;
        B-*) id_canon=BUG-${1#B-} ;;
        *) id_canon=$1 ;;
    esac
}

# A file's mode and content in a commit or tree, or "none" when it is absent.
blob() {
    local entry
    entry=$(git --literal-pathspecs ls-tree --full-tree "$1" -- "$2" | cut -f1)
    printf "%s" "${entry:-none}"
}

# Read declarations as data from the base, never from the proposed change: registries, the default
# branch (branch.main, else main) and the private files, exact paths. The adoption pull request is the
# one exception: its base has no kit yet, so the default branch and the private files come from the
# installation, the pull request's first commit to add pod.config.
registries=() main_branch=main private_paths=() kit_at_base="" declared=$base
if [[ $(git cat-file -t "$base:pod.config" 2>/dev/null) == blob ]]; then
    kit_at_base=yes
else
    declared=$(git rev-list --reverse --first-parent "$base..$head" -- pod.config | sed -n 1p) || declared=""
fi
if [[ -n $declared && $(git cat-file -t "$declared:pod.config" 2>/dev/null) == blob ]]; then
    while IFS= read -r line || [[ -n $line ]]; do
        line=${line%$'\r'}
        case $line in
            registry=?*) [[ -z $kit_at_base ]] || registries+=("${line#registry=}") ;;
            branch.main=?*) main_branch=${line#branch.main=} ;;
            private=?*) private_paths+=(":(top,literal)${line#private=}") ;;
        esac
    done < <(git cat-file blob "$declared:pod.config")
fi

registry_addition() {
    local path=$1 before=$2 after=$3 registry old_mode new_mode old_kind new_kind old_oid new_oid added removed
    for registry in "${registries[@]+"${registries[@]}"}"; do
        [[ $registry == "$path" ]] || continue
        read -r old_mode old_kind old_oid <<<"$before"
        read -r new_mode new_kind new_oid <<<"$after"
        [[ $old_mode == "$new_mode" && $old_kind == blob && $new_kind == blob ]] || return 1
        case $old_mode in 100644|100755) ;; *) return 1 ;; esac
        read -r added removed _ < <(git diff --no-ext-diff --no-textconv --numstat "$old_oid" "$new_oid")
        [[ $added =~ ^[1-9][0-9]*$ && $removed == 0 ]]
        return
    done
    return 1
}

protected_diff() {
    git diff --no-renames --no-ext-diff --ignore-submodules=none "$@"
}

check_kit() {
    local target_tree main_head shared_main common path rules synced
    local -a kit_paths project_paths batch_paths
    case $base_ref in
        "$main_branch"|batch/*|release) ;;
        *) return 0 ;;
    esac
    main_head=$(git show-ref --verify --hash -- "refs/remotes/origin/$main_branch" 2>/dev/null) || main_head=""
    if [[ $base_ref == release ]]; then
        [[ $head == "$main_head" ]] || die "release takes main's head only"
        return 0
    fi
    target_tree=$(git merge-tree --write-tree --no-messages "$base" "$head") ||
        die "pull request does not merge cleanly into $base_ref"
    target_tree=${target_tree%%$'\n'*}

    # No pull request changes a private file, the adoption's included. The merge result decides, so a
    # private file changed only on the base still passes. Into a batch only, a sync may bring the copy a
    # clean merge of main into the batch gives; matching a stale main alone is no sync.
    if ((${#private_paths[@]})) && ! protected_diff --quiet "$base" "$target_tree" -- "${private_paths[@]}"; then
        synced=""
        if [[ $base_ref == batch/* && -n $main_head ]]; then
            synced=$(git merge-tree --write-tree --no-messages "$base" "$main_head") || synced=""
        fi
        if [[ -z $synced ]] || ! protected_diff --quiet "${synced%%$'\n'*}" "$target_tree" -- "${private_paths[@]}"; then
            printf "test-lock: pull request changes private files:\n" >&2
            protected_diff --name-only "$base" "$target_tree" -- "${private_paths[@]}" >&2
            die "private files stay closed to stories"
        fi
    fi

    kit_paths=() project_paths=()
    for path in "${kit_files[@]}"; do
        kit_paths+=(":(top,literal)$path")
        project_paths+=(":(exclude,top,literal)$path")
    done

    if [[ $base_ref == "$main_branch" ]]; then
        # The adoption pull request brings the kit to a default branch that has none to protect yet.
        [[ -n $kit_at_base ]] || return 0
        if protected_diff --quiet "$base" "$target_tree" -- "${kit_paths[@]}"; then return 0; fi
        protected_diff --quiet "$base" "$target_tree" -- "${project_paths[@]}" ||
            die "a kit pull request into main must contain only kit changes"
        [[ -n $(git log -1 --format=%H -E --grep="$kit_pattern" "$base..$head") ]] ||
            die "a kit pull request into main needs Kit-change: <reason> in a commit body"
        return 0
    fi

    # rules/project.md, the founder's bug rules, also changes in the batch's planning. The merge result keeps
    # the batch's copy, or the one a clean merge of main into the batch gives: matching main alone could put
    # main's older rules back over the batch's newer ones, or remove rules main never had.
    rules=':(top,literal)rules/project.md'
    if ! protected_diff --quiet "$base" "$target_tree" -- "$rules"; then
        synced=""
        if [[ -n $main_head ]]; then
            synced=$(git merge-tree --write-tree --no-messages "$base" "$main_head") || synced=""
        fi
        if [[ -z $synced ]] || ! protected_diff --quiet "${synced%%$'\n'*}" "$target_tree" -- "$rules"; then
            die "pull request would change rules/project.md in $base_ref: keep the batch's copy, or sync main into the batch"
        fi
    fi
    batch_paths=("${kit_paths[@]}" ':(top,literal).github/workflows'
        ':(glob)**/AGENTS.md' ':(glob)**/CLAUDE.md' ':(glob)**/AGENTS.override.md'
        ':(glob)**/CLAUDE.local.md' ':(glob)**/.mcp.json'
        ':(glob)**/.agents' ':(glob)**/.agents/**' ':(glob)**/.codex' ':(glob)**/.codex/**'
        ':(glob)**/.claude' ':(glob)**/.claude/**')
    if [[ -n $main_head ]] && protected_diff --quiet "$main_head" "$target_tree" -- "${batch_paths[@]}"; then
        return 0
    fi
    if [[ -n $main_head ]]; then
        # Check every merge base. One can be on main but missing from the batch even when
        # another is already in the batch. Keeping the old kit in that case can undo a later sync.
        shared_main=$(git merge-base --all "$main_head" "$head") || {
            [[ $? == 1 ]] || die "cannot compare the pull request's history with main"
        }
        for common in $shared_main; do
            is_ancestor "$common" "$base" || die "head holds main commits the batch lacks without matching main's protected paths"
        done
    fi
    protected_diff --quiet "$base" "$target_tree" -- "${batch_paths[@]}" && return 0
    printf "test-lock: pull request would change protected paths in %s:\n" "$base_ref" >&2
    protected_diff --name-only "$base" "$target_tree" -- "${batch_paths[@]}" >&2
    die "sync the protected paths from main"
}

[[ $(blob "$head" .pod/fallback) == none ]] || die ".pod/fallback must stay untracked"
check_kit

# A Restores line cannot excuse an unrelated edit. Compare modes, blob IDs and paths
# with the original change in reverse. Reports are excluded, as in run-role.
exact_put_back() {
    local commit=$1 hash=$2 target message original reversed
    target=$(git rev-parse -q --verify "$hash^{commit}") || return 1
    [[ $target != "$commit" ]] && is_ancestor "$target" "$commit" || return 1
    message=$(git show -s --format=%b "$target") || return 1
    grep -Eq "$change_pattern" <<<"$message" || return 1
    if grep -q '^Restores:' <<<"$message"; then return 1; fi
    original=$(set -o pipefail; git diff --raw --no-abbrev --no-renames -z "$target^" "$target" -- ':(top,exclude).pod' |
        git hash-object --stdin) || return 1
    reversed=$(set -o pipefail; git diff --raw --no-abbrev --no-renames -z "$commit" "$commit^" -- ':(top,exclude).pod' |
        git hash-object --stdin) || return 1
    [[ $original == "$reversed" ]]
}

# Reads one commit's message into `locking` and `allowed`. Malformed lines are refused only in
# commits after base; older history is read as it is.
read_message() {
    local commit=$1 strict=$2 subject line why=0 restore="" put_back=""
    locking=() allowed=()
    {
        IFS= read -r subject
        case $subject in
            *Tests:*|*Test-change:*|*Kit-change:*) ((strict == 0)) || die "$commit has Tests:, Test-change: or Kit-change: in the subject; use the commit body" ;;
        esac
        while IFS= read -r line; do
            if [[ $line =~ $tests_pattern ]]; then
                locking+=("${BASH_REMATCH[1]}")
            elif [[ $line == Tests:* ]]; then
                ((strict == 0)) || die "$commit has an invalid Tests: line: $line"
            elif [[ $line =~ $change_pattern ]]; then
                canon "${BASH_REMATCH[1]}"
                allowed+=("$id_canon")
                if [[ $line =~ $put_back_pattern ]]; then put_back=${BASH_REMATCH[2]}; fi
            elif [[ $line == Test-change:* ]]; then
                ((strict == 0)) || die "$commit has an invalid Test-change: line: $line"
            elif [[ $line =~ $why_pattern ]]; then
                why=1
            elif [[ $line =~ $restore_pattern ]]; then
                restore=${BASH_REMATCH[1]}
            fi
        done
    } < <(git show -s --format="%s%n%b" "$commit")
    if ((strict && !why)) && [[ -n ${allowed[0]:-} ]]; then
        if [[ ${#allowed[@]} == 1 && -n $restore && $restore == "$put_back" ]] &&
            exact_put_back "$commit" "$restore"; then
            return 0
        fi
        die "$commit has Test-change: and requires a Why: line"
    fi
}

# 1. Every lock in head's history.
for commit in $(git rev-list --reverse --topo-order -E --grep="^Tests:" "$head"); do
    strict=1
    if is_ancestor "$commit" "$base"; then strict=0; fi
    read_message "$commit" "$strict"
    [[ -n ${locking[0]:-} ]] || continue
    if git rev-parse -q --verify "$commit^2" >/dev/null; then
        # A merge locks what it brings into its first parent.
        git diff --no-renames --diff-filter=ACMT --name-only -z "$commit^1" "$commit" -- >"$paths"
    else
        git diff-tree --root --no-commit-id --no-renames --diff-filter=ACMT --name-only -r -z "$commit" >"$paths"
    fi
    while IFS= read -r -d "" path; do
        # CI scripts are project configuration. Reviews flag their changes for the founder.
        [[ $path != checks && $path != checks/* ]] || continue
        for id in "${locking[@]}"; do
            locked_paths[count]=$path lock_ids[count]=$id lock_commits[count]=$commit
            ((strict == 0)) || printf "%s locks %q\n" "$id" "$path"
            count=$((count + 1))
        done
    done <"$paths"
done

# 2. Every commit after base: each locked file it changes from any parent.
check_paths() {
    local path index exception parent holders kept merged auto id previous only_additions where
    local -a ids
    while IFS= read -r -d "" path; do
        merged=$(blob "$commit" "$path") auto=none
        [[ -z $auto_tree ]] || auto=$(blob "$auto_tree" "$path")
        ids=()
        for ((index=0; index<count; index++)); do
            [[ ${locked_paths[index]} == "$path" ]] || continue
            holders=0 kept=0 only_additions=1
            for parent in "${parents[@]}"; do
                is_ancestor "${lock_commits[index]}" "$parent" || continue
                holders=$((holders + 1))
                previous=$(blob "$parent" "$path")
                if [[ $previous == "$merged" ]]; then
                    kept=1
                elif ! registry_addition "$path" "$previous" "$merged"; then
                    only_additions=0
                fi
            done
            ((holders > 0)) || continue
            # Every side held the lock, so each side's commits answered for their own changes:
            # the merge must leave the file as git's own merge would. Otherwise the file must stay
            # exactly as a side that holds the lock had it.
            if ((holders == ${#parents[@]} && ${#parents[@]} > 1)); then
                [[ -z $auto_tree || $auto != "$merged" ]] || continue
            elif ((${#parents[@]} == 2 && kept == 1)); then
                continue
            fi
            if ((only_additions && kept < holders)); then continue; fi
            ids+=("${lock_ids[index]}")
        done
        [[ -n ${ids[0]:-} ]] || continue
        for exception in "${allowed[@]+${allowed[@]}}"; do
            for id in "${ids[@]}"; do canon "$id"; [[ $exception != "$id_canon" ]] || continue 3; done
        done
        where=""
        ((${#parents[@]} < 2)) || where=" in that merge's own message"
        printf "test-lock: %s modified %q locked by %s; requires Test-change: <one of them> <reason>%s\n" \
            "$commit" "$path" "$(printf "%s\n" "${ids[@]}" | sort -u | paste -sd, - | sed 's/,/, /g')" "$where" >&2
        status=1
    done <"$paths"
}

for commit in $(git rev-list --reverse --topo-order "$base..$head"); do
    read_message "$commit" 1
    ((count > 0)) || continue
    read -r -a parents <<<"$(git show -s --format=%P "$commit")"
    auto_tree=""
    if [[ -z ${parents[0]:-} ]]; then
        git diff-tree --root --no-commit-id --no-renames --name-only -r -z "$commit" >"$paths"
        check_paths
        continue
    fi
    if (( ${#parents[@]} == 2 )); then
        result=0
        auto_tree=$(git merge-tree --write-tree --no-messages "${parents[0]}" "${parents[1]}" 2>/dev/null) || result=$?
        # Unrelated histories have no merge of their own; then every locked change needs a line.
        if ((result < 2)); then auto_tree=${auto_tree%%$'\n'*}; else auto_tree=""; fi
    fi
    for parent in "${parents[@]}"; do
        git diff --no-renames --ignore-submodules=none --name-only -z "$parent" "$commit" --
    done | sort -zu >"$paths"
    check_paths
done
exit "$status"
