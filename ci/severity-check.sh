#!/usr/bin/env bash
set -eu

# Run from the batch root before batch review, and after the founder changes the bug rules
# (guides/defects.md). Each `severity.<category>=<lowest>-<highest>` line in pod.config replaces that
# category's limits below. The limits hold for open bugs; a bug with `Status: fixed` keeps the rating it was
# fixed with, and a bug file with more than one Status line fails. Data and security always stay critical,
# whatever the status. A `Flow:` line holds works, works, looks different or broken. An open bug with its
# finding's `Flow: broken` line, as bugs are filed from the flow rule on, must be critical, or high with a
# `Workaround:` line ending in tried or read, and is never visual or test; one with no `Flow:` line keeps the
# core-flow rule below, so bugs rated before it are left alone. An open bug whose one `Chance:` line says
# occasional, rare or unknown may be medium where those rules ask for high or critical, or high for deploy;
# data and security stay critical; with no such line the rules stay as they were. The kit's words in
# rules/project.md, the founder's bug rules included, stay within 150: every word added since the commit that
# first added pod.config, within the team's lines too. Only the team's text from before that commit is not
# counted. An open medium or high visual bug with a `When:` line, as bugs are filed from 0.6.7, needs one
# `Picture:` line naming a .png file tracked in the repository; a low one may have none, but a picture it
# names is checked too. Fixed and older bugs are left alone.
shopt -s nullglob
status=0
# True when path $1, or a folder above it, is a link: never read, as its target could be anywhere.
linked() {
    local part=$1
    while :; do
        [[ ! -L $part ]] || return 0
        [[ $part == */* ]] || return 1
        part=${part%/*}
    done
}
overrides=""
if [[ -f pod.config ]]; then
    overrides=$(awk '
        function problem(message) {
            print "pod.config: " key ": " message | "cat 1>&2"
            failed = 1
        }
        BEGIN { rank["low"] = 1; rank["medium"] = 2; rank["high"] = 3; rank["critical"] = 4 }
        { sub(/\r$/, "") }
        /^severity\./ {
            key = $0; sub(/=.*/, "", key)
            value = substr($0, length(key) + 2); sub(/[ \t]+#.*/, "", value)
            sub(/^[ \t]+/, "", value); sub(/[ \t]+$/, "", value)
            category = substr(key, 10)
            if (category !~ /^(data|security|core-flow|deploy|prd|visual|test)$/)
                problem("expected severity.data|security|core-flow|deploy|prd|visual|test")
            else if (value !~ /^(critical|high|medium|low)-(critical|high|medium|low)$/)
                problem("expected <lowest>-<highest>, each critical|high|medium|low")
            else {
                split(value, bound, "-")
                if (rank[bound[1]] > rank[bound[2]]) problem(bound[1] " is above " bound[2])
                else if (category ~ /^(data|security)$/ && value != "critical-critical") problem(category " stays critical")
                else limit[category] = category "=" rank[bound[1]] "-" rank[bound[2]]
            }
        }
        END {
            for (category in limit) printf "%s ", limit[category]
            exit failed
        }
    ' pod.config) || status=1
fi

if linked rules/project.md; then
    printf "rules/project.md: a link, not read\n" >&2
    status=1
elif [[ -f rules/project.md ]]; then
    # Git's word diff against the file before pod.config (or none) gives each word added, within a team
    # line too. A file it takes for binary, or cannot read, fails rather than counting nothing. A word is
    # anything between spaces, and the flags override every Git setting that could change the count.
    installed=$(git log --diff-filter=A --format=%H -- pod.config 2>/dev/null | tail -n 1)
    before=$(mktemp)
    added=$(mktemp)
    trap 'rm -f -- "$before" "$added"' EXIT
    if [[ -n $installed ]]; then git cat-file blob "$installed^:rules/project.md" >"$before" 2>/dev/null || :; fi
    code=0
    git diff --no-index --no-color --no-ext-diff --no-textconv --diff-algorithm=myers --word-diff=porcelain \
        --word-diff-regex='[^[:space:]]+' -- "$before" rules/project.md >"$added" 2>/dev/null || code=$?
    words=$(sed -n '/^@@/,$s/^+//p' "$added" | wc -w | tr -d ' ')
    if ((code > 1)) || grep -q '^Binary files ' "$added"; then
        printf "rules/project.md: not read as text\n" >&2
        status=1
    elif ((words > 150)); then
        printf "rules/project.md: %s words of kit text, over 150\n" "$words" >&2
        status=1
    fi
fi

for story in stories/BUG-*.md stories/B-*.md; do
    if linked "$story"; then
        printf "%s: a link, not read\n" "$story" >&2
        status=1
        continue
    fi
    awk -v overrides="$overrides" '
        function problem(message) {
            print FILENAME ": " message
            failed = 1
        }
        BEGIN {
            split("low medium high critical", name, " ")
            rank["low"] = 1; rank["medium"] = 2; rank["high"] = 3; rank["critical"] = 4
            lowest["data"] = 4; lowest["security"] = 4; lowest["deploy"] = 3; lowest["core-flow"] = 3
            lowest["prd"] = 1; lowest["visual"] = 1; lowest["test"] = 1
            highest["data"] = 4; highest["security"] = 4; highest["deploy"] = 4; highest["core-flow"] = 4
            highest["prd"] = 4; highest["visual"] = 3; highest["test"] = 2
            n = split(overrides, item, " ")
            for (i = 1; i <= n; i++) {
                split(item[i], pair, "="); split(pair[2], bound, "-")
                lowest[pair[1]] = bound[1]; highest[pair[1]] = bound[2]; from[pair[1]] = " under pod.config"
            }
        }
        /^Severity:/ { severity = $0; sub(/^Severity: /, "", severity); severities++ }
        /^Category:/ { category = $0; sub(/^Category: /, "", category); categories++ }
        # A way around counts only as a real step, then a separate tried or read: "reload the page. Tried".
        /^Workaround: [^[:space:]]/ {
            workaround = 1; w = tolower($0); sub(/^workaround:[ \t]*/, "", w); sub(/[ \t\r]+$/, "", w); sub(/\.$/, "", w)
            if (w ~ /[^ .]\. (tried|read)$/) { step = w; sub(/\. (tried|read)$/, "", step); if (step !~ /^(none|no|nothing|n\/a)([ .,;]|$)/) way = 1 }
        }
        /^Flow:/ {
            flow = $0; sub(/^Flow:[ \t]*/, "", flow); sub(/\..*$/, "", flow); sub(/[ \t\r]+$/, "", flow)
            if (flow !~ /^(works|works, looks different|broken)$/) problem("expected Flow: works|works, looks different|broken")
            if (flow == "broken") broken = 1
        }
        /^Chance:/ { chance = tolower($0); sub(/^chance:[ \t]*/, "", chance); sub(/[^a-z].*$/, "", chance); chances++ }
        /^Status:/ { statuses++ }
        !/^When:/ && /^[^[:alnum:]]*When[^[:alnum:]:]*:/ { problem("write the When: line as When: <value>, with no marks") }
        !/^Flow:/ && /^[^[:alnum:]]*Flow[^[:alnum:]:]*:/ { problem("write the Flow: line as Flow: <value>, with no marks") }
        /^Status: fixed[ \t\r]*$/ { fixed = 1 }
        END {
            if (severities != 1 || severity !~ /^(critical|high|medium|low)$/)
                problem("expected one Severity: critical|high|medium|low line")
            if (categories != 1 || category !~ /^(data|security|core-flow|deploy|prd|visual|test)$/)
                problem("expected one Category: data|security|core-flow|deploy|prd|visual|test line")
            # Two Status lines may contradict each other, so neither is taken: a fixed bug is not assumed.
            if (statuses > 1) problem("expected at most one Status: line")
            if (!failed) {
                # Without an override, a core flow with a workaround may be rated lower.
                low = lowest[category]; high = highest[category]; override = category in from
                if (category == "core-flow" && workaround && !override) low = 1
                # A broken flow is critical, or high with a way around that was tried or read (guides/defects.md), and never
                # visual or test; data and security stay critical.
                if (broken && category ~ /^(visual|test)$/) problem("a broken flow is never " category ": change the category")
                else if (broken && category !~ /^(data|security)$/ && !override) {
                    low = way ? 3 : 4; high = 4; from[category] = " with Flow: broken"
                }
                # An occasional, rare or unknown chance lets those floors drop to medium, or to high for deploy
                # (guides/defects.md), never for data or security; a higher rating still passes, so bugs rated before
                # are left alone.
                floor = category == "deploy" ? 3 : 2
                if (chances == 1 && chance ~ /^(occasional|rare|unknown)$/ && category !~ /^(data|security)$/ &&
                    !override && low > floor) {
                    low = floor; from[category] = (category in from ? from[category] " and" : " with") " Chance: " chance
                }
                if (fixed && category !~ /^(data|security)$/) { low = 1; high = 4 }
                if (low == high && rank[severity] != low) problem(category " must be " name[low] from[category])
                else if (rank[severity] < low) problem(category " must be at least " name[low] from[category])
                else if (rank[severity] > high) problem(category " must be at most " name[high] from[category])
            }
            exit failed
        }
    ' "$story" >&2 || status=1
    # The picture shows what is wrong: a path inside the repository, never a link, never read, only seen to be a file
    # git tracks at exactly that path, with a name ending in .png.
    if grep -q '^Category: visual$' "$story" && grep -q '^When:' "$story" &&
        ! grep -Eq '^Status: fixed[[:space:]]*$' "$story"; then
        pictures=$(grep -c '^Picture:' "$story") || :
        picture=$(sed -n 's/^Picture:[[:space:]]*//p' "$story" | head -n 1 | tr -d '\r')
        picture=${picture%"${picture##*[![:space:]]}"}
        tracked=
        if [[ -n $picture ]]; then tracked=$(git ls-files -z -- ":(literal)$picture" 2>/dev/null | tr -d '\0') || :; fi
        if [[ $pictures == 0 ]] && grep -q '^Severity: low$' "$story"; then
            :
        elif [[ $pictures != 1 || -z $picture ]]; then
            printf "%s: a visual bug with a When: line needs one Picture: line\n" "$story" >&2
            status=1
        elif [[ $picture == /* || /$picture/ == */../* ]] || linked "$picture" || [[ $tracked != "$picture" ]]; then
            printf "%s: Picture: %s is not a file in the repository\n" "$story" "$picture" >&2
            status=1
        elif [[ $picture != *.png ]]; then
            printf "%s: Picture: %s is not a .png file\n" "$story" "$picture" >&2
            status=1
        fi
    fi
done
exit "$status"
