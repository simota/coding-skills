---
name: coding-refactor
description: "Load before any refactor, behaviour identical: extract and extraction, rename, duplication, dead code, module boundaries, mechanical migration, code hard to work with. Load it first, before editing."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Changing how code is organised with behaviour identical: extract, rename,
deduplicate, delete the unused, move, or one mechanical substitution.

## Before starting

- Name the difficulty this removes. "Cleaner" is churn
- Run the tests that cover the code, and see what they do not reach
- **List what others reach by the current location**: grep for importers of each
  name, `module.NAME = `, `patch(`, dotted strings, logger and pickled names. Every
  one still works after the move, from the old path, including a value others
  replace at run time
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
| No test reaches what will move | Pin current behaviour first, edge cases and error messages included. Hard to call at all: [safety-net](playbooks/safety-net.md) |
| Choosing the move | The smallest that removes the difficulty. A rename of stored names, or a restructuring in steps: [moves](playbooks/moves.md) |
| Code moves to another module | Re-export every public name from the old one. A constant others assign to stays where they assign it and is read from there at call time: a re-exported copy ignores the patch |
| Behaviour should change too, or a defect turns up | Not in this diff. Report it, or do it after |
| It keeps growing | Stop at a green point where no caller is half-moved |
| Blocks look alike | Merge them only if they change for the same reason |
| Code looks unused | Prove it: grep, dynamic lookups, history. Then delete it |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: one move at a time, tests after each
- Always: leave no comment in the code a move touches, and add none: it becomes a
  name or a test. A cited outside constraint, like all `_coding/CONTRACT.md` never
  trims, is left alone
- Never: change a return value or its type, an exception, a message, a log name or
  an order

## Verify with

The same checks pass before and after in one session, and the prediction is that no
output moves (evidence: `executed`). For numeric or formatted output, compare old
and new over many generated inputs.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The difficulty is gone, every old entry point still works, and nothing a caller can
observe changed.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
