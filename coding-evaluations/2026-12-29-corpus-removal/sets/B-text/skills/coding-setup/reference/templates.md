# Templates — a starting shape for each file a setup lays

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
hedges='\b(probably|maybe|perhaps|hopefully|should work|for now|fix later|just in case|temporary|temporarily)\b|たぶん|おそらく|とりあえず|一旦|暫定|後で|様子見|念のため'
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
    if ! lines=$(sed -E 's/`[^`]*`//g; s/"[^"]*"//g; s/「[^」]*」//g
        s/[Tt]emporary (file|director|dir|folder|variable|buffer)//g' <<<"$lines"); then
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

## The agent rules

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
