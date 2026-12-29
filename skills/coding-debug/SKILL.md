---
name: coding-debug
description: "Load first when something is broken: a bug, an error, a regression, a failing suite, or why is this broken. Reproduce, prove the root cause, fix minimally. Load it before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

From a symptom to a proved cause, then the smallest fix that removes it, with the
failing case that proves the diagnosis.

## Before starting

- Reproduce it before fixing ([reproduce](playbooks/reproduce.md)), with the exact
  input, and check it fails without the change under suspicion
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
| It will not reproduce | [reproduce](playbooks/reproduce.md): vary data, version, config, order, time. Defer the fix, not the investigation |
| It worked before | [bisect](playbooks/bisect.md): find the commit, then read it |
| It fails only sometimes | Do not rerun until it passes. Find what differs between runs: order, time, concurrency, leftover state |
| You have a hypothesis | Predict what would disprove it and run that, one variable at a time |
| The trace points into a library | Read your call site first |
| The same failure was chased twice | Stop. Say what is known, what is ruled out and what would settle it |
| The cause is proved | **Search for the same mistake elsewhere**, by its shape and not its name. A copy with the same cause is fixed with it; a merely similar one is reported |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: state the mechanism from input to wrong output in one sentence before
  fixing. A change that hides the failure without it has moved the bug
- Never: change a test to match broken behaviour, or add a retry or a longer
  timeout
- Never: leave instrumentation in the diff, a comment about the fix, or a nearby
  improvement

## Verify with

The reproduction failed before the fix and passes after it (evidence:
`executed`), and stays in the suite as the regression test.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The cause is stated in a sentence, its other occurrences are fixed or named, and
any data already written wrongly is named too.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
