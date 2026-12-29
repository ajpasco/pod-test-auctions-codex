#!/usr/bin/env bash
set -eu

# ./run-role --findings: what is still open, with no model, for the orchestrator to paste unchanged
# before each approval question. It reads only fields with a strict format and never the prose of a
# report or a finding, so it cannot drop an open item by misreading one; the founder reads them whole.
#
# - Open bugs: every stories/BUG-<n>.md (and older stories/B-<n>.md) without a line that is exactly
#   `Status: fixed`, counted by its one `Severity: critical|high|medium|low` line (the format
#   ci/severity-check.sh enforces). No such line, or more than one, counts as unrated. Each critical,
#   high and unrated bug is named with its title: the text of a first line `# <id>: <title>` (or with
#   one dash), unless it holds a control character. A file that cannot be read or is a link has none.
#   A linked stories folder is never read: the bugs are then unknown.
# - Checks: per checker role, the newest report whose `verdict:` is pass or changes, with the date in its
#   name, and any newer one that did not finish. Story `review` reports stay out: review's findings are
#   fixed in the batch or filed as bugs, so the bug files cover them. A passing check may still list findings.
# - docs/mockup-findings.md, if present, is shown and not counted.
# - Rule files: once stories exist, so at "build" and before each merge, each file in rules/ that differs
#   from main on GitHub (origin/main), or every one before the project is there: its removed lines under
#   Before and its added lines under After, with no Git IDs. On a batch branch stories and rule files are
#   read from the branch on GitHub, fetched first, which its pull request merges; if it cannot be fetched
#   no rule file shows and the merge approval waits. Elsewhere, as in planning, the working files, and so on
#   batch/adopt before GitHub has it. Main is branch.main in pod.config when set. They are shown, never
#   interpreted. A link is named and never read.
#
# It prints the counts and verdicts and the path of a page, written on every run, holding them and
# every open bug, the mockup findings and those check reports in full, escaped, with no script and
# nothing loaded. While planning (no stories/STR-<n>.md yet) the page is a section of the screens page,
# .pod/screenshots/screens/index.html, between marker comments; otherwise it is
# .pod/screenshots/findings/index.html. Nothing is ever written through a link.

die() { printf "findings: %s\n" "$*" >&2; exit 2; }
# Byte-wise everywhere: macOS awk and sort stop at a byte that is not UTF-8 in other locales.
export LC_ALL=C
root=$(git rev-parse --show-toplevel 2>/dev/null) || die "run from a project worktree"
cd -- "$root" || die "cannot enter $root"
shopt -s nullglob
work=$(mktemp -d) || die "cannot create a scratch folder"
trap 'rm -rf -- "$work"' EXIT

title() {
    case $1 in
        critical) printf Critical ;;
        high) printf High ;;
        medium) printf Medium ;;
        low) printf Low ;;
        *) printf Unrated ;;
    esac
}

# Private files (private= lines in pod.config, here and on the default branch): a private bug or rule
# file is named only, never shown.
main_branch=$(awk 'index($0, "branch.main=") == 1 { v = substr($0, 13) } END { print v }' pod.config 2>/dev/null) || main_branch=""
# During adoption the default branch has no kit yet, so the installation's committed list counts too:
# removing a line here closes nothing less.
private=()
while IFS= read -r line; do private+=("${line%/}"); done < <({
    cat pod.config 2>/dev/null || :
    if ! git show "refs/remotes/origin/${main_branch:-main}:pod.config" 2>/dev/null; then
        installed=$(git rev-list --reverse --first-parent HEAD -- pod.config 2>/dev/null | sed -n 1p) || installed=""
        [[ -z $installed ]] || git show "$installed:pod.config" 2>/dev/null || :
    fi
} | awk 'index($0, "private=") == 1 { v = substr($0, 9); sub(/\r$/, "", v); if (v != "") print v }')
closed() {
    local entry
    for entry in ${private[@]+"${private[@]}"}; do [[ $1 != "$entry" && $1 != "$entry"/* ]] || return 0; done
    return 1
}

# Open bugs, most serious first: rank, number, severity, file, title. A file that cannot be read is
# unrated and untitled, and so is a link, which is never read: its target could be anywhere, and so is a
# private file. A linked stories folder is not even listed.
: >"$work/bugs"
bugs=()
[[ -L stories ]] || bugs=(stories/BUG-*.md stories/B-*.md)
for bug in ${bugs[@]+"${bugs[@]}"}; do
    [[ -L $bug || -f $bug ]] || continue
    number=${bug##*/}
    number=${number#*-}
    number=${number%.md}
    [[ $number =~ ^[0-9]+$ ]] || number=0
    if [[ -L $bug ]] || closed "$bug"; then
        printf '3\t%s\tunrated\t%s\n' "$number" "$bug" >>"$work/bugs"
        continue
    fi
    awk -v file="$bug" -v number="$number" -v dashes=$'\342\200\224 \342\200\223' '
        { sub(/\r$/, "") }
        !seen && /[^ \t]/ { seen = 1; if (substr($0, 1, 2) == "# ") heading = substr($0, 3) }
        /^Status: fixed[ \t]*$/ { fixed = 1 }
        /^Severity:/ { lines++; severity = $0 }
        END {
            if (fixed) exit
            if (lines == 1 && severity ~ /^Severity: (critical|high|medium|low)[ \t]*$/) {
                severity = substr(severity, 11); sub(/[ \t]+$/, "", severity)
            } else severity = "unrated"
            rank = severity == "critical" ? 1 : severity == "high" ? 2 : severity == "unrated" ? 3 : severity == "medium" ? 4 : 5
            # The title, without a leading id such as BUG-7 and the one separator after it: a colon, a
            # spaced hyphen or a dash. A hyphen that starts a word, as in --help or -1, stays.
            gsub(/\t/, " ", heading); sub(/^ +/, "", heading); sub(/ +$/, "", heading)
            id = file; sub(/.*\//, "", id); sub(/\.md$/, "", id)
            if (index(heading, id) == 1 && substr(heading, length(id) + 1, 1) !~ /[0-9A-Za-z_]/) {
                heading = substr(heading, length(id) + 1); sub(/^ +/, "", heading)
                if (substr(heading, 1, 1) == ":" || substr(heading, 1, 2) == "- ") heading = substr(heading, 2)
                else {
                    n = split(dashes, dash, " ")
                    for (i = 1; i <= n; i++) if (index(heading, dash[i]) == 1) { heading = substr(heading, length(dash[i]) + 1); break }
                }
                sub(/^ +/, "", heading)
            }
            if (heading ~ /[[:cntrl:]]/) heading = ""
            printf "%d\t%d\t%s\t%s\t%s\n", rank, number, severity, file, heading
        }
    ' "$bug" >>"$work/bugs" 2>/dev/null || printf '3\t%s\tunrated\t%s\n' "$number" "$bug" >>"$work/bugs"
done
sort -t "$(printf '\t')" -k1,1n -k2,2n -k4,4 "$work/bugs" >"$work/open"

critical=0 high=0 medium=0 low=0 unrated=0
while IFS=$'\t' read -r _ _ severity _; do
    case $severity in
        critical) critical=$((critical + 1)) ;;
        high) high=$((high + 1)) ;;
        medium) medium=$((medium + 1)) ;;
        low) low=$((low + 1)) ;;
        *) unrated=$((unrated + 1)) ;;
    esac
done <"$work/open"
counts=""
for pair in "critical $critical" "high $high" "medium $medium" "low $low" "unrated $unrated"; do
    [[ ${pair#* } == 0 ]] || counts="${counts:+$counts, }${pair#* } ${pair%% *}"
done
if [[ -L stories ]]; then
    printf "Open bugs: unknown. The stories folder is a link, not read.\n" >"$work/lines"
elif [[ -n $counts ]]; then
    printf "Open bugs: %s.\n" "$counts" >"$work/lines"
else
    printf "No open bugs.\n" >"$work/lines"
fi
# Critical, high and unrated bugs by name and title, one a line, however many there are.
while IFS=$'\t' read -r rank _ severity bug heading; do
    ((rank <= 3)) || continue
    name=${bug##*/}
    if [[ -n $heading ]]; then
        printf "%s: %s \342\200\224 %s (%s)\n" "$(title "$severity")" "${name%.md}" "$heading" "$bug" >>"$work/lines"
    else
        printf "%s: %s (%s)\n" "$(title "$severity")" "${name%.md}" "$bug" >>"$work/lines"
    fi
done <"$work/open"

# The checks, as label, verdict and report, the newest finished one of each role followed by any newer
# one that did not finish (verdict failed or blocked) or is a link, which is never read.
# The verdict is the first word of the first `verdict:` line before the `---` line, as run-role reads it.
verdict_of() {
    awk '/^---[[:space:]]*$/ { exit } /^verdict:/ {
        v = $0; sub(/^verdict:[[:blank:]]*/, "", v); if (match(v, /^[A-Za-z]+/)) print tolower(substr(v, 1, RLENGTH)); exit
    }' "$1"
}
# The design check, counted per screenshot from the kit's own records: each PNG in .pod/screenshots/prd as it is now
# is judged by the newest finished design-check report whose run-role line saw it reach the model as it is now, and
# stays open while that report holds a sure medium finding on it ("Sure" and a path in backticks read too). A later
# report about other screenshots resolves nothing; a redrawn one is judged again. A changes report still judging a
# screenshot with no sure medium finding that can be read is shown for inspection, never passed. Prints the screenshots
# opened, all of them, those still with a finding and the reports that cannot be read, then each report holding one or
# unread. Fails when there are no screenshots.
design_state() {
    local names=() name hash report i=0
    local -a reports=()
    while IFS= read -r name; do names+=("$name"); done < <(cd .pod/screenshots/prd 2>/dev/null &&
        find . -maxdepth 1 -type f -name '*.png' -print | sed 's#^[.]/##' | sort)
    ((${#names[@]})) || return 1
    : >"$work/shots"
    while IFS= read -r hash; do printf '%s@%s\n' "${names[i]}" "${hash:0:12}" >>"$work/shots"; i=$((i + 1)); done < <(
        printf '.pod/screenshots/prd/%s\n' "${names[@]}" | git hash-object --no-filters --stdin-paths)
    ((i == ${#names[@]})) || return 1
    while IFS=$'\t' read -r _ report; do reports+=("$report"); done < <(for report in .pod/reports/*-design-check-*.md; do
        name=${report##*/}
        if [[ -f $report && ! -L $report && $name =~ -design-check-([0-9]{8}T[0-9]{6}Z)\.md$ ]] && ! closed "$report"; then
            when=${BASH_REMATCH[1]}
            [[ " pass changes incomplete " != *" $(verdict_of "$report") "* ]] || printf '%s\t%s\n' "$when$name" "$report"
        fi
    done | sort)
    awk -v shots="$work/shots" '
        FNR == 1 { body = 0; rep[++r] = FILENAME }
        /^---[[:space:]]*$/ { body = 1; next }
        !body { if (/^verdict:[[:blank:]]*[Cc]hanges/ && !(FILENAME in verdict)) changes[FILENAME] = 1; if (/^verdict:/) verdict[FILENAME] = 1; next }
        /^run-role: screenshots opened: / { seen[FILENAME] = substr($0, 31) }
        /^- / && split($0, f, "|") >= 6 {
            shot = f[3]; sub(/^[ \t`]+/, "", shot); sub(/[ \t`]+$/, "", shot); sub(/.*\//, "", shot)
            sure = tolower(f[6]); gsub(/[ \t`]/, "", sure)
            if (tolower(f[5]) ~ /medium/ && sure == "sure") { open[FILENAME, shot] = 1; rows[FILENAME] = 1 }
        }
        END {
            for (i = 1; i <= r; i++) { n = split(seen[rep[i]], w, " "); for (j = 1; j <= n; j++) judge[w[j]] = rep[i] }
            while ((getline s < shots) > 0) {
                total++
                if (!(s in judge)) continue
                opened++; name = s; sub(/@[^@]*$/, "", name); current[judge[s]] = 1
                if (!((judge[s], name) in open)) continue
                bad++
                if (!(judge[s] in listed)) { listed[judge[s]] = 1; list[++k] = judge[s] }
            }
            for (i = 1; i <= r; i++) if ((rep[i] in current) && (rep[i] in changes) && !(rep[i] in rows)) {
                unread++
                if (!(rep[i] in listed)) { listed[rep[i]] = 1; list[++k] = rep[i] }
            }
            printf "%d %d %d %d\n", opened, total, bad, unread
            for (i = 1; i <= k; i++) print list[i]
        }' ${reports[@]+"${reports[@]}"} </dev/null
}
said=""
: >"$work/checks"
: >"$work/notes"
for role in prd-check design-check spec-check batch-review qa; do
    case $role in
        prd-check) label="PRD check" ;;
        design-check) label="design check" ;;
        spec-check) label="spec check" ;;
        batch-review) label="batch review" ;;
        qa) label="QA" ;;
    esac
    finished="" newer=() dated=""
    while IFS=$'\t' read -r _ report; do
        if [[ -L $report ]] || closed "$report"; then
            newer+=("$report")
            continue
        fi
        case $(verdict_of "$report") in
            pass | changes) finished=$report; break ;;
            incomplete) if [[ $role == design-check ]]; then finished=$report; break; fi; newer+=("$report") ;;
            *) newer+=("$report") ;;
        esac
    done < <(for report in .pod/reports/*-"$role"-*.md; do
        name=${report##*/}
        # The role named exactly: a report whose first line, role:, says final-qa is not a QA report, even under an ID ending -final.
        # Only a plain file that is neither a link nor private is read, as everywhere else in this script.
        first=""
        if [[ $name =~ -final-$role-[0-9]{8}T[0-9]{6}Z\.md$ && -f $report && ! -L $report ]] && ! closed "$report"; then
            IFS= read -r first <"$report" 2>/dev/null || true
        fi
        [[ $first != "role: final-$role" ]] || continue
        if [[ (-L $report || -f $report) && $name =~ -$role-([0-9]{8}T[0-9]{6}Z)\.md$ ]]; then
            printf '%s\t%s\n' "${BASH_REMATCH[1]}$name" "$report"
        fi
    done | sort -r)
    a="A"
    if [[ $role == design-check ]] && design_state >"$work/design"; then
        read -r opened total bad unread <"$work/design"
        if ((opened < total)); then said="${said:+$said; }$label incomplete, opened $opened of $total screenshots"
        elif ((bad)); then said="${said:+$said; }$label found problems on $bad of $total screenshots"
        elif ((unread == 1)); then said="${said:+$said; }$label has a changes report the kit cannot read, shown for inspection"
        elif ((unread)); then said="${said:+$said; }$label has $unread changes reports the kit cannot read, shown for inspection"
        else said="${said:+$said; }$label passed"; fi
        # The page shows each report still holding a finding or unread, else the newest finished one.
        while IFS= read -r report; do printf '%s\tchanges\t%s\n' "$label" "$report" >>"$work/checks"; done < <(sed 1d "$work/design")
        if ((!bad && !unread)) && [[ -n $finished ]]; then printf '%s\t%s\t%s\n' "$label" "$(verdict_of "$finished")" "$finished" >>"$work/checks"; fi
        [[ -z $finished ]] || a="A newer"
        # Problems or an unread report are dated by the oldest report still holding one.
        if ((opened == total && (bad || unread))); then
            while IFS= read -r report; do
                if [[ -z $dated || ${report: -19:16} < ${dated: -19:16} ]]; then dated=$report; fi
            done < <(sed 1d "$work/design")
        fi
    elif [[ -n $finished ]]; then
        verdict=$(verdict_of "$finished")
        if [[ $verdict == pass ]]; then said="${said:+$said; }$label passed"; else said="${said:+$said; }$label found problems"; fi
        printf '%s\t%s\t%s\n' "$label" "$verdict" "$finished" >>"$work/checks"
        a="A newer"
    fi
    # The date in the name of the report read, so an old check looks old.
    dated=${dated:-$finished}
    [[ -z $dated ]] || { day=${dated: -19:8}; said="$said (report of ${day:0:4}-${day:4:2}-${day:6:2})"; }
    for ((i = ${#newer[@]} - 1; i >= 0; i--)); do
        state="did not finish"
        [[ ! -L ${newer[i]} ]] || state="is a link, not read"
        ! closed "${newer[i]}" || state="is private, not read"
        printf '%s\t%s\t%s\n' "$label" "$state" "${newer[i]}" >>"$work/checks"
        printf "%s %s report %s: %s/%s\n" "$a" "$label" "$state" "$root" "${newer[i]}" >>"$work/notes"
    done
done
if [[ -n $said ]]; then printf "Newest checks: %s.\n" "$said" >>"$work/lines"; else printf "No check has run yet.\n" >>"$work/lines"; fi
cat "$work/notes" >>"$work/lines"

# The page.
screens=.pod/screenshots/screens/index.html
alone=.pod/screenshots/findings/index.html
start_mark="<!-- pod-works open findings: start -->"
end_mark="<!-- pod-works open findings: end -->"
no_links() {
    local path
    for path in "$@"; do [[ ! -L $path ]] || return 1; done
}
# Replace page $1 with what the command after it prints, through a new temporary file in the page's
# folder, which the caller has checked: a link planted at any name there is never written through, and
# the page is left as it was if the command fails.
replace() {
    local page=$1 temp
    shift
    temp=$(mktemp "${page%/*}/.findings.XXXXXX") || return 1
    if "$@" >"$temp" && chmod 644 "$temp" && mv -f "$temp" "$page"; then return 0; fi
    rm -f -- "$temp"
    return 1
}
# Print page $1 without any findings section, with section file $2 (if any) after the page's
# navigation, else its header, else before </body>, else at the end. A start marker with no end marker
# after it is dropped alone. Lines may end in CR LF.
# shellcheck disable=SC2329 # run through replace
without_section() {
    awk -v start="$start_mark" -v end="$end_mark" -v section="${2:-}" '
        function bare(s) { sub(/\r$/, "", s); return s }
        function put() { if (section != "" && !done) { while ((getline l < section) > 0) print l; close(section); done = 1 } }
        NR == FNR {
            l = bare($0)
            if (l == end) last_end = FNR
            if (l ~ /<\/nav>/ && !nav) nav = FNR
            if (l ~ /<\/header>/ && !header) header = FNR
            if (l ~ /<\/body>/ && !body) body = FNR
            next
        }
        FNR == 1 { if (nav) anchor = "nav"; else if (header) anchor = "header"; else if (body) anchor = "body" }
        { l = bare($0) }
        skip { if (l == end) skip = 0; next }
        l == start { if (FNR < last_end) skip = 1; next }
        l == end { next }
        anchor == "body" && l ~ /<\/body>/ { put() }
        { print }
        anchor == "nav" && l ~ /<\/nav>/ { put() }
        anchor == "header" && l ~ /<\/header>/ { put() }
        END { put() }
    ' "$1" "$1"
}
# The section: the chat lines, then each open bug, the mockup findings and each check report in full.
section() {
    {
        while IFS=$'\t' read -r _ _ severity bug _; do
            if [[ -L $bug ]]; then printf 'bug\t%s\tlink\t%s\n' "$severity" "$bug"
            elif closed "$bug"; then printf 'bug\t%s\tprivate\t%s\n' "$severity" "$bug"
            else printf 'bug\t%s\t\t%s\n' "$severity" "$bug"; fi
        done <"$work/open"
        if [[ -L docs/mockup-findings.md ]]; then
            printf 'notes\tMockup findings\tlink\tdocs/mockup-findings.md\n'
        elif closed docs/mockup-findings.md; then
            printf 'notes\tMockup findings\tprivate\tdocs/mockup-findings.md\n'
        elif [[ -f docs/mockup-findings.md ]]; then
            printf 'notes\tMockup findings\t\tdocs/mockup-findings.md\n'
        fi
        while IFS=$'\t' read -r label verdict report; do printf 'check\t%s\t%s\t%s\n' "$label" "$verdict" "$report"; done <"$work/checks"
    } >"$work/parts"
    awk -F '\t' -v start="$start_mark" -v end="$end_mark" -v lines="$work/lines" '
        function esc(s) {
            sub(/\r$/, "", s)
            gsub(/&/, "\\&amp;", s); gsub(/</, "\\&lt;", s); gsub(/>/, "\\&gt;", s)
            gsub(/"/, "\\&quot;", s); gsub(/'"'"'/, "\\&#39;", s); gsub(/=/, "\\&#61;", s); gsub(/:\/\//, "\\&#58;//", s)
            return s
        }
        function cap(s) { return toupper(substr(s, 1, 1)) substr(s, 2) }
        # A file in full, every line escaped.
        function whole(path, link,    l, n, got) {
            if (link == "link") { print "<p>This file is a link, so it was not read or shown.</p>"; return }
            if (link == "private") { print "<p>This file is private, so it was not read or shown.</p>"; return }
            printf "<pre>"
            while ((got = (getline l < path)) > 0) printf "%s%s", (n++ ? "\n" : ""), esc(l)
            if (got < 0 && !n) printf "(this file could not be read)"
            close(path)
            print "</pre>"
        }
        # The time in a report name, <story>-<role>-<YYYYMMDD>T<HHMMSS>Z.md.
        function when(path,    s) {
            if (!match(path, /[0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]Z\.md$/)) return ""
            s = substr(path, RSTART, 15)
            return ", " substr(s, 1, 4) "-" substr(s, 5, 2) "-" substr(s, 7, 2) " " substr(s, 10, 2) ":" substr(s, 12, 2) " UTC"
        }
        BEGIN {
            print start
            print "<section id=\"open-findings\" aria-labelledby=\"open-findings-title\">"
            print "<style>"
            print "#open-findings{max-width:1240px;margin:0 auto;padding:28px 16px 8px;box-sizing:border-box}"
            print "#open-findings h2{font-size:28px;line-height:1.15;margin:0 0 12px}"
            print "#open-findings h3{font-size:18px;margin:28px 0 4px;overflow-wrap:anywhere}"
            print "#open-findings p{margin:0 0 6px;max-width:48em;overflow-wrap:anywhere}"
            print "#open-findings .meta{color:#6c6c70;font-size:14px}"
            print "#open-findings p.item{margin:20px 0 0}"
            print "#open-findings .serious{color:#b3261e}"
            print "#open-findings pre{white-space:pre-wrap;overflow-wrap:anywhere;word-break:break-word;max-width:100%;box-sizing:border-box;margin:8px 0 0;padding:12px;background:#fff;border:1px solid #d1d1d6;border-radius:10px;font:13px/1.45 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace}"
            print "</style>"
            print "<h2 id=\"open-findings-title\">Open bugs and the newest checks</h2>"
            while ((getline l < lines) > 0) print "<p>" esc(l) "</p>"
            close(lines)
            print "<p class=\"meta\">Below, in full: each open bug (a bug is fixed only by a line that says exactly Status: fixed), the mockup findings and the newest report of each check. A check that passed may still list findings.</p>"
        }
        $1 == "bug" {
            if (!bugs++) print "<h3>Open bugs</h3>"
            cls = ($2 == "critical" || $2 == "high" || $2 == "unrated") ? " class=\"serious\"" : ""
            print "<p class=\"item\"><strong" cls ">" cap($2) "</strong>: " esc($4) "</p>"
            whole($4, $3)
        }
        $1 == "notes" { print "<h3>" esc($2) "</h3>"; print "<p class=\"meta\">" esc($4) "</p>"; whole($4, $3) }
        $1 == "check" {
            print "<h3>" esc(cap($2)) ": " ($3 == "pass" ? "passed" : $3 == "changes" ? "found problems" : esc($3)) "</h3>"
            print "<p class=\"meta\">" esc($4 when($4)) "</p>"
            whole($4, $3 == "is a link, not read" ? "link" : $3 == "is private, not read" ? "private" : "")
        }
        END {
            if (!bugs) print "<h3>Open bugs</h3>\n<p>None.</p>"
            print "</section>"
            print end
        }
    ' "$work/parts"
}
# The page of its own: the same section in a plain document.
# shellcheck disable=SC2329 # run through replace
standalone() {
    printf '%s\n' '<!DOCTYPE html>' '<html lang="en">' '<head>' '<meta charset="utf-8">' \
        '<meta name="viewport" content="width=device-width, initial-scale=1">' '<title>Still open</title>' \
        '<style>:root{color-scheme:light}body{margin:0;background:#f2f2f7;color:#1c1c1e;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}</style>' \
        '</head>' '<body>'
    cat "$work/section"
    printf '%s\n' '</body>' '</html>'
}

# The screens page takes the section only when it is a plain file with no script, which the page could
# otherwise run; else it is left alone.
screens_ok=0
if no_links .pod .pod/screenshots .pod/screenshots/screens "$screens" && [[ -f $screens ]] && ! grep -qi '<script' "$screens"; then
    screens_ok=1
fi
alone_ok=0
if no_links .pod .pod/screenshots .pod/screenshots/findings "$alone"; then alone_ok=1; fi
# On a batch branch, what its pull request merges is the branch on GitHub, fetched now, so stories and rule
# files come from there: an unpushed commit, a moved file or an older copy here cannot hide what merges.
merging="" pushed=""
case $(git symbolic-ref -q HEAD || :) in
    refs/heads/batch/*)
        merging=$(git symbolic-ref -q --short HEAD)
        if GIT_TERMINAL_PROMPT=0 git fetch -q --no-tags origin "+refs/heads/$merging:refs/remotes/origin/$merging" \
            </dev/null >/dev/null 2>&1; then
            pushed=$(git rev-parse -q --verify "refs/remotes/origin/$merging^{commit}") || pushed=""
        elif [[ $merging == batch/adopt ]]; then
            # Before the adoption pull request GitHub has no batch/adopt (ls-remote exits 2): the founder's
            # "adopt" approves this worktree, so its working files show, against the default branch.
            absent=0
            GIT_TERMINAL_PROMPT=0 git ls-remote -q --exit-code origin refs/heads/batch/adopt </dev/null >/dev/null 2>&1 ||
                absent=$?
            [[ $absent != 2 ]] || merging=""
        fi
        ;;
esac
# Planning lasts until the stories stop writes stories/STR-<n>.md: the PRD and tier stops. A batch that
# cannot be fetched is not taken for planning, so the founder is told its rule files are unconfirmed.
planning=1
if [[ -n $merging ]]; then
    planning=0
    if [[ -n $pushed ]]; then
        git ls-tree -z --name-only "$pushed" -- stories/ | tr '\0' '\n' | grep -q '^stories/STR-.*\.md$' || planning=1
    fi
else
    stories=(stories/STR-*.md)
    ((${#stories[@]} == 0)) || planning=0
fi

# True when path $1, or a folder above it, is a link: never read, as its target could be anywhere.
linked() {
    local part=$1
    while :; do
        [[ ! -L $part ]] || return 0
        [[ $part == */* ]] || return 1
        part=${part%/*}
    done
}
# Rule file $1 against main on GitHub, or against nothing before the project is there.
rule_change() {
    local path=$1 had=0 has=0
    : >"$work/rule-before"
    : >"$work/rule-after"
    if [[ -n $rules_base && $(git cat-file -t "$rules_base:$path" 2>/dev/null) == blob ]]; then
        git cat-file blob "$rules_base:$path" >"$work/rule-before" && had=1
    fi
    if [[ -n $rules_head ]]; then
        case $(git ls-tree --full-tree "$rules_head" -- "$path") in
            120000\ *) printf "Rule file %s is a link, not read.\n" "$path"; return 0 ;;
            100644\ blob\ * | 100755\ blob\ *) git cat-file blob "$rules_head:$path" >"$work/rule-after" && has=1 ;;
        esac
    elif linked "$path"; then
        printf "Rule file %s is a link, not read.\n" "$path"
        return 0
    elif [[ -f $path ]]; then
        cp -- "$path" "$work/rule-after" 2>/dev/null || { printf "Rule file %s could not be read.\n" "$path"; return 0; }
        has=1
    fi
    ((had || has)) || return 0
    if ((had && has)) && cmp -s "$work/rule-before" "$work/rule-after"; then return 0; fi
    if closed "$path"; then printf "Rule file %s is private and changed; not shown.\n" "$path"; return 0; fi
    printf "Rule file %s, before and after:\n" "$path"
    ((had)) || printf "Before: (no file)\n"
    diff -- "$work/rule-before" "$work/rule-after" | awk '
        { sub(/\r$/, "") }
        /^[<>][ \t]*$/ { next }
        /^< / { print "Before: " substr($0, 3) }
        /^> / { print "After: " substr($0, 3) }'
    ((has)) || printf "After: (no file)\n"
}
if ((!planning)) && [[ -n $merging && -z $pushed ]]; then
    printf "Rule files are not shown: %s could not be confirmed against GitHub, so wait to approve the merge.\n" \
        "$merging" >>"$work/lines"
elif ((!planning)); then
    # The default branch is pod.config's branch.main (init --adopt records it), else main. An adopted
    # project's own rule files count too: its root AGENTS.md and CLAUDE.md and each path docs/spec.md
    # lists under "## Rules in place".
    rules_base=$(git rev-parse -q --verify "refs/remotes/origin/${main_branch:-main}^{commit}") || rules_base=""
    rules_head=$pushed
    # A file as it merges: from the pushed batch, else the working copy, never through a link.
    merged() { if [[ -n $rules_head ]]; then git cat-file blob "$rules_head:$1" 2>/dev/null; elif ! linked "$1"; then cat -- "$1" 2>/dev/null; fi; }
    sources=(':(top,literal)rules')
    if [[ -f guides/kit-rules.md ]]; then
        sources+=(':(top,literal)AGENTS.md' ':(top,literal)CLAUDE.md')
        while IFS= read -r path; do
            [[ -z $path ]] || sources+=(":(top,literal)$path")
        done < <(awk '{ sub(/\r$/, "") } /^## / { on = ($0 == "## Rules in place"); next }
            on && match($0, /^- `[^`]+`/) { print substr($0, 4, RLENGTH - 4) }' < <(merged docs/spec.md || :))
    fi
    while IFS= read -r -d '' path; do
        rule_change "$path" >>"$work/lines"
    done < <({
        [[ -z $rules_base ]] || git ls-tree -r -z --name-only "$rules_base" -- "${sources[@]}"
        if [[ -n $rules_head ]]; then
            git ls-tree -r -z --name-only "$rules_head" -- "${sources[@]}"
        else
            git ls-files -z --cached --others --exclude-standard -- "${sources[@]}"
        fi
    } | sort -z -u)
    # The founder's severity.<category> lines in pod.config, only those that changed.
    if [[ -n $rules_base ]]; then git show "$rules_base:pod.config" 2>/dev/null | grep '^severity\.' >"$work/rule-before" || :; fi
    [[ -n $rules_base ]] || : >"$work/rule-before"
    { merged pod.config || :; } | grep '^severity\.' >"$work/rule-after" || :
    if ! cmp -s "$work/rule-before" "$work/rule-after"; then
        printf "Bug severity rules in pod.config, before and after:\n" >>"$work/lines"
        diff -- "$work/rule-before" "$work/rule-after" | awk '/^< / { print "Before: " substr($0, 3) } /^> / { print "After: " substr($0, 3) }' >>"$work/lines"
    fi
fi
page="" trouble=""
if ! section >"$work/section"; then
    trouble="the page could not be made"
elif ((planning && screens_ok)); then
    if replace "$screens" without_section "$screens" "$work/section"; then page=$screens; else trouble="$screens could not be changed"; fi
elif ((!alone_ok)); then
    trouble="$alone would be written through a link"
elif mkdir -p .pod/screenshots/findings && replace "$alone" standalone; then
    page=$alone
else
    trouble="$alone could not be written"
fi
if ((screens_ok)) && [[ $page != "$screens" ]] && grep -qF -- "$start_mark" "$screens"; then
    replace "$screens" without_section "$screens" || :
fi
if ((alone_ok)) && [[ $page != "$alone" ]]; then rm -f -- "$alone"; fi

cat "$work/lines"
if [[ -n $page ]]; then
    printf "Read the open bugs and the newest check reports in full: %s/%s\n" "$root" "$page"
else
    printf "No page could be written (%s). Read the open bug files in stories/ and the newest reports in .pod/reports/.\n" "$trouble"
fi
exit 0
