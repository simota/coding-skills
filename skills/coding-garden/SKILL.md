---
name: coding-garden
description: "Garden pass on a repo before work starts, or when resuming or inheriting one: tree health, red tests, silent checks, doc drift, stale dependencies, over-implementation. Report-only, routed."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

The state of the tree before work starts: do the checks run and still catch
anything, do the docs match the code, what has rotted. It reports and names an owner
for each finding; it fixes nothing.

## Before starting

- Run the host's gate first, in a copy when it writes to the checkout. Not run, it is
  reported unchecked
- Scope by the work about to start; with none named, the whole tree. Record the
  commit and whether it was clean
- Asking a registry what is current sends the dependency list out: ask, or leave it
  out and say so
<!-- deliver:sizing -->
- Do a small reversible ask directly. Only when, after reading, the deliverable is still
  open or a mistake is expensive to undo, ask one question with its default
  (`_coding/SIZING.md`). What the request allows is not asked again
- Owner unclear: `_coding/ROUTING.md`. Goods conflict: `_coding/VALUES.md`. Another skill
  takes over: `_coding/HANDOFF.md`
<!-- /deliver:sizing -->

## Decide first

| Situation | How to proceed |
|---|---|
| Starting | [sweep](playbooks/sweep.md): the order, what blocks the start, and who takes each finding |
| What can check a category | [checks](playbooks/checks.md): a command before a reading |
| A gate exists | Read what it runs, and see it fail on a planted break in a copy. **A check that passes on anything is worse than none**: empty globs, `|| true`, skipped tests, assertions on nothing |
| The gate is red | In the area about to change: stop and lead with it. Elsewhere: record it and go on |
| Docs and config | Try each command, path, option and default they state against the code |
| Asked to fix something | Not a pass. Name the skill that owns it |
| It rests on judgement | It is a question for the human, or it is dropped |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: per finding, one owner and the command or `file:line` it rests on
- Always: keep what blocks the start apart from what is only recorded
- Never: edit, install, upgrade or regenerate in the tree
- Never: pass on raw tool output, or run what changes state outside the checkout

## Verify with

Each finding carries the command that showed it (evidence: `executed`) or the
`file:line` it was read at (`inspected`), and `git status` is the same after as
before.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The gate's real state is known, each category was run or is reported unchecked, and
every finding is on one of two lists: blocks the start, or recorded.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
