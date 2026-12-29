<!-- coding:deferred -->
# Templates — a starting shape for each file a setup lays

Purpose: One starting shape per file — the agent rules, the feature map, the verify script, the CI workflow, the pull request template, the review rules and CODEOWNERS — so a setup run edits a shape, never invents one.

Read when: about to write one of those files into a host that has none, or checking an existing one for a missing part.

Source: none — these are this set's own shapes. The verify script finds the change with git (`diff --name-only`, `merge-base`, `ls-files --others`). The workflow names two hosted actions by major version as an example; the host's own pins replace them.

Verified: 2026-11-12 — the verify script is re-run by the set's test_setup_templates suite on every check: green, red on a planted break with the check named, and the tree restored; the default run is shown to run only the related check, to widen to every check on a widening or deleted path, to write the timings, to report a default run over its budget without failing on it, and to leave a baseline only from a full run over a tree with nothing uncommitted. The same suite holds the workflow's triggers and its artefact settings. The agent rules, the feature map, the review rules and CODEOWNERS have no automated check.

Every `<…>` is replaced by what the host does, and a line with nothing to
replace it is deleted. A shape copied whole is a set of claims nobody checked.

---

## The verify script

`scripts/verify.sh`, made executable. Each `run` line wraps one command the host already has, quickest first.
Output goes to `.verify/`, which the same change adds to the host's ignore file.

```sh
#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")/.." || exit 2
mkdir -p .verify && : >.verify/timings || exit 2

failed=()
run() {
  local name=$1 start=$SECONDS log=".verify/$1.log"; shift
  printf '== %s\n' "$name"
  if "$@" >"$log" 2>&1; then
    printf '   ok\n'
  else
    printf '   FAILED: see %s\n' "$log"
    tail -n 40 "$log"
    failed+=("$name")
  fi
  printf '%s\t%ss\n' "$name" "$((SECONDS - start))" >>.verify/timings
}

widens='^(scripts/verify\.sh|\.github/|<dependency manifests>|<lockfiles>|<build and test config>|<shared code>)'
full=0 changed=() budget=${VERIFY_BUDGET:-<seconds a default run may take>}; [ "${1:-}" = "--full" ] && full=1
scope() {
  local base revision path
  git ls-files -z --cached --others --exclude-standard >.verify/files || return
  [ "$full" = 1 ] && return 0
  base=${VERIFY_BASE:-}
  if [ -z "$base" ]; then base=$(git merge-base HEAD <default branch>) || return; fi
  if ! revision=$(git rev-parse --verify --end-of-options "${base}^{tree}"); then
    printf 'verify: cannot resolve base %s\n' "$base"; return 1
  fi
  git diff --name-only -z --no-renames "$revision" -- >.verify/changed || return
  git ls-files -z --others --exclude-standard >>.verify/changed || return
  while IFS= read -r -d '' path; do
    if [ ! -e "$path" ] || [[ $path =~ $widens ]]; then echo "verify: $path widens the change"; full=1; fi
    changed+=("$path")
  done <.verify/changed
}
if ! scope >.verify/scope.log 2>&1; then
  echo "verify: FAILED: scope; see .verify/scope.log"; cat .verify/scope.log; exit 2
fi
cat .verify/scope.log

notes='\b(TODO|FIXME|XXX|HACK)\b'
hedges='\b(probably|maybe|perhaps|hopefully|should work|for now|fix later|just in case|temporary (fix|hack|workaround|solution|measure|patch)|temporarily (disabled?|skip(ped)?|bypass(ed)?|ignored?|commented))\b'
hedges+='|たぶん|おそらく|とりあえず|暫定|様子見|念のため|一旦(これ|この|仮|無視|無効|保留|スキップ)|(後|あと)で(直|対応|修正|実装|追加|削除|消|やる|考え)'
comment='^[[:space:]]*(#|//|/\*|\*|--|<!--|;)|[[:space:]](#|//)[[:space:]]'
pages='\.(md|mdx|rst|adoc)$'
index='^((README|AGENTS|CLAUDE|REVIEW)\.md|docs/feature-map\.md|docs/plans/.*|\.github/.*|\.agents/.*|LICENSE.*)$'
index+='|^(<other index pages, published docs and kept changelog of the host>)$'
noise() {
  local path lines line status hit=0
  while IFS= read -r -d '' path; do
    if [ -f "$path" ] && [[ $path =~ $pages ]] && ! [[ $path =~ $index ]]; then
      printf '%s: a page outside the index\n' "$path"; hit=1
    fi
  done <.verify/files
  while IFS= read -r -d '' path; do
    [ -f "$path" ] && [ "$path" != scripts/verify.sh ] || continue
    if [[ $path =~ $pages ]]; then lines=$(grep -In '' -- "$path"); else lines=$(grep -InE "$comment" -- "$path"); fi
    status=$?
    if [ "$status" -gt 1 ]; then printf '%s: could not inspect contents\n' "$path"; hit=1; continue; fi
    if ! lines=$(sed -E 's/`[^`]*`//g; s/"[^"]*"//g; s/「[^」]*」//g' <<<"$lines"); then
      printf '%s: could not inspect contents\n' "$path"; hit=1; continue
    fi
    if lines=$(grep -iE "$notes|$hedges" <<<"$lines"); then
      while IFS= read -r line; do printf '%s:%s\n' "$path" "$line"; done <<<"$lines"
      hit=1
    elif [ "$?" -gt 1 ]; then printf '%s: could not inspect contents\n' "$path"; hit=1; fi
  done < <(if [ "$full" = 1 ]; then cat .verify/files; else printf '%s\0' "${changed[@]}"; fi)
  return "$hit"
}

run noise   noise
# run format  <format check>
# run lint    <lint>
# run types   <type check>
if [ "$full" = 1 ]; then
  : # run unit        <unit tests, each test's time written under .verify/>
  : # run build       <build>
  : # run integration <integration tests>
  : # run e2e         <end-to-end tests>
elif [ "${#changed[@]}" -gt 0 ]; then
  : # run related <the host's command for the tests that reach these files> "${changed[@]}"
fi

baseline=
if [ "$full" = 1 ]; then
  if ! state=$(git status --porcelain); then failed+=(state)
  elif [ -z "$state" ]; then
    if head=$(git rev-parse --verify HEAD); then baseline=".verify/baseline-$head"; else failed+=(state); fi
  fi
fi
summary="verify: ok"; [ "${#failed[@]}" -gt 0 ] && summary="verify: FAILED: ${failed[*]}"
if [ -n "$baseline" ]; then
  printf '%s\n' "$summary" >"$baseline" || { echo "verify: FAILED: baseline write"; exit 2; }
fi
[ "$full" = 0 ] && rm -f .verify/over-budget && [ "$SECONDS" -gt "$budget" ] &&
  echo "verify: ${SECONDS}s, over the ${budget}s budget: see .verify/timings" | tee .verify/over-budget
echo "not covered: <what the host has no check for>"
echo "$summary"
[ "${#failed[@]}" -eq 0 ]
```

Every check runs even after one fails, so all failures are repaired in one pass.
`noise` fails on a page outside the index, and on a residual note or a hedge in a comment or a page the change touches (every file under `--full`); a quoted or backticked word is a mention.
`related` is the host's related-tests command: `jest --findRelatedTests`, `pytest --testmon`, the feature map's narrowest one.
The budget is reported, never failed: [suite-cost](suite-cost.md) says why, and what to cut.

## The agent rules

`AGENTS.md`. Five sections, each rule in the host's own terms.

```markdown
# AGENTS.md

## Architecture
- <the dependency direction, as paths: what may import what>
- <where business logic lives, and where it must not>
- Change only what the task needs. Unrelated edits go in their own pull request

## Coding
- Before the first tool call on a coding request, load the coding-* skill whose description matches it. Search, read, git and shell come after it
- New behaviour comes with a test for it
- No existing test is deleted or skipped without a person agreeing
- A type error or lint warning is fixed, never silenced
- No comment in code, except a cited outside constraint (ticket, spec, upstream issue), a directive a tool reads, a licence or provenance header, or a test's oracle identifier. No `TODO`, `FIXME` or `#TODO(agent):` note and no hedge ("probably", "for now", "fix later") in code or docs. What a comment would excuse is fixed in the code; what is unfinished is reported, not written down
- The codebase is the only documentation. A page outside the code is an index (paths, symbols, commands); one that describes behaviour, a design, usage or a decision is deleted, and the why goes in the commit. A plan is deleted once built, and no changelog file is started. Documentation published to users and a changelog already kept are updated instead. `./scripts/verify.sh` fails on a page outside the index and on a note or hedge
- <the host's own conventions that a linter does not hold>

## Verification
- After every change: `./scripts/verify.sh` (the checks that reach it; slow ones
  in `.verify/timings`, a run over budget in `.verify/over-budget`). Before a pull request: `./scripts/verify.sh --full`
- A change to <the UI paths> also runs <the end-to-end command>
- A failing check is investigated and repaired. Its log is under `.verify/`
- To find a feature's code and tests: `docs/feature-map.md`

## Safety
- Production is never changed directly
- No secret or credential is printed, committed or pasted into a file
- These need a person before the change is made: a schema change, a new
  dependency, anything under <the paths CODEOWNERS guards>

## Pull requests
- Fill every section of the template, with the verification output
- Say what was not verified and what could go wrong
- A pull request with a failing required check is not merged

## Discipline — nothing checks these
- <each rule above that no command or owner enforces, repeated here by name>
```

## The feature map

`docs/feature-map.md`. An index: paths and commands, no prose about how the
code works.

```markdown
# Feature map

| Feature | Entry | Logic | Tests | Run only these |
|---|---|---|---|---|
| <the name issues use> | <route, command or screen file> | <module paths> | <test paths> | <the narrowest test command> |
```

## The CI workflow

`.github/workflows/ci.yml`, for a host on GitHub. It calls the verify script
and lists no check of its own.

```yaml
name: ci
on:
  pull_request:
  merge_group:
  push:
    branches: [<default branch>]
permissions:
  contents: read
jobs:
  verify:
    runs-on: ubuntu-latest
    timeout-minutes: <a bound a real run stays under>
    steps:
      - uses: actions/checkout@v4
      - run: <the host's install command, or its setup script once one exists>
      - run: ./scripts/verify.sh --full
      - if: failure()
        uses: actions/upload-artifact@v4
        with:
          name: verify-output
          include-hidden-files: true
          path: |
            .verify/
            <where end-to-end traces and screenshots land>
```

## The pull request template

`.github/pull_request_template.md`.

```markdown
## Purpose
<the issue or the need, in one or two sentences>

## What changed
<the behaviour that is different, not the list of files>

## Verification
<each command that was run, its result, and how many tests ran>

## Not verified
<what could not be run, and why>

## Risks
<what could go wrong, and how it would show>

## Risk class
<low, medium or high — decided by the paths touched>
```

## The review rules

`REVIEW.md` at the root, read by Claude Code Review from the pull request's base branch when a ruleset
protects it, else from the default branch; never from the pull request. Only what changes a review: the
rules every task needs stay in `AGENTS.md` (the local `/code-review` reads `CLAUDE.md`, not this file).

```markdown
# REVIEW.md

## What Important means here
- A behaviour break, a data leak, a blocked rollback
- Any change under <the high-risk paths CODEOWNERS guards> without its owner's evidence

## Do not report
- What `./scripts/verify.sh` checks: <its check names>
- <generated paths>

## Always check
- <each rule under the Discipline heading of AGENTS.md, by name>
- Each finding cites `file:line`
```

## CODEOWNERS

`.github/CODEOWNERS`. The last matching line wins, so the general owner is
first and the guarded paths follow it.

```text
*                         <the team that reviews by default>

<migrations path>         <owner>
<dependency manifests>    <owner>
<lockfiles>               <owner>
<auth paths>              <owner>
<infrastructure paths>    <owner>

/AGENTS.md                <owner>
/scripts/verify.sh        <owner>
/REVIEW.md                <owner>
/.github/                 <owner>
```
