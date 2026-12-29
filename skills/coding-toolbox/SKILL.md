---
name: coding-toolbox
description: "Load before writing or looking for a helper script: check the project toolbox, keep a throwaway script for reuse between runs, prune stale tools. Load it first, before searching or writing one."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Helper scripts kept for the next agent in the host's `.agents/toolbox/`: one
executable per tool, with a header saying when to use it. Find before writing, keep
what was costly to derive, tend what is kept.

## Before starting

- Read `.agents/toolbox/INDEX.md`, and look where the repo already keeps scripts. A
  near fit is repaired in place, never forked
- The first lines of a tool are its header, in comments, and `Proves` is the
  prediction for the run that proves it. The index is built from them:

```sh
# Purpose: <the job, in a requester's words>
# Use when: <the situation that sends an agent here>
# Run: <exact command from the repo root>
# Proves: <what a good run shows>
# Side effects: <read-only, scratch or mutates> — <what it changes>
# Verified: <YYYY-MM-DD> by <what was run, against what>
```
<!-- deliver:sizing -->
- Do a small reversible ask directly. Only when, after reading, the deliverable is still
  open or a mistake is expensive to undo, ask one question with its default
  (`_coding/SIZING.md`). What the request allows is not asked again
- Owner unclear: `_coding/ROUTING.md`. Goods conflict: `_coding/VALUES.md`. Another skill
  takes over: `_coding/HANDOFF.md`
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Before the check that decides, write what it will show. Two misses in a row: stop
  editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

| Situation | How to proceed |
|---|---|
| About to write a script | Use the one that fits. Its `Run:` line says how |
| Asked to keep a script, or one would have to be derived again | Move it to `.agents/toolbox/tools/`, executable, with pinned paths turned into arguments. The first keep adds a line to `AGENTS.md`: read the index before writing a script. A request that allows that edit is the go-ahead; otherwise ask |
| Nobody asked, and it is unclear whether a script earns its place | [keep](playbooks/keep.md) § The gate |
| Tools have gone stale | [tend](playbooks/tend.md): run each, then fix, merge or delete |
| Anything there changed | From the repo root, this skill's [toolbox](toolbox.py): `python3 <skill>/toolbox.py index && python3 <skill>/toolbox.py check`. It names what is wrong, and needs no reading first |
| It only serves this change | Do not keep it; say so |
| It checks the product's behaviour | It is a test, and lives in the suite |
| It deletes or overwrites state | `Side effects:` starts with `mutates` and says what. Prove it on a scratch target; the real one needs a go-ahead |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Never: edit product code here. A tool that failed because the app moved is fixed;
  one that failed because the app is broken is reported
- Never: keep a secret or a person's data in a tool
- Never: edit `.agents/toolbox/INDEX.md` by hand

## Verify with

Each tool touched was run from `.agents/toolbox/tools/` and showed what `Proves:`
says (evidence: `executed`), and `toolbox.py check` exits zero. One not run is
`inspected`, and the report says why.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The index matches the tools, each touched tool was seen working from where it lives,
and the rules point at the index.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
