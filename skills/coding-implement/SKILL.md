---
name: coding-implement
description: "Load before writing any code: a feature, an endpoint, a screen, business logic, a CLI, an integration, a dependency upgrade, performance work. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Turning a settled shape into code that runs: new or changed behaviour, its wiring,
and the checks that prove it.

## Before starting

- Find where the codebase already does this and follow its shape, whatever you
  would have chosen. **An unsafe precedent (an injection, a missing authorisation
  check, a swallowed error, a race) is not copied**: fix the flaw in the copy and
  report the original
- A defect in code that already ran is `coding-debug`'s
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
| No precedent, or nothing runs end to end yet | The thinnest end-to-end path first, then widen ([traps](playbooks/traps.md)) |
| The code meets a network, a filesystem, another service or user input | [boundaries](playbooks/boundaries.md): what happens on each failure is decided, then written |
| A person will see it: a screen, a chart, an email | [screens](playbooks/screens.md) |
| Tempted to add a dependency | The standard library and current dependencies first |
| A test fails and changing the test is the quick fix | Establish which is wrong. Bending the test deletes the evidence |
| Something nearby wants tidying | Leave it, and say so. Behaviour change and cleanup never share a diff |
| About to run it | Predict the observable: a status code, a value, a line. Where none can be written, the spec has a hole |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: get permission for what is irreversible, leaves the machine, or touches
  secrets
- Always: the host's written rules (its lint, its docs check, CONTRIBUTING) win
  over this page
- Never: guard against states that cannot occur. Validate where data arrives from
  outside, once
- Never: swallow an error, silence a warning, widen a type to `any`, or pass
  `--no-verify`
- Never: leave a debug print, commented-out code, a `TODO`, or a comment, except a
  cited outside constraint, a directive a tool reads, a licence or provenance
  header, or a test's oracle identifier. A name, a type or a test says it instead

## Verify with

Run it: the test, the request, the program, with the failure paths too (evidence:
`executed`). Reading the diff back is `inspected`, and only where nothing can run.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

Every criterion the request and the host's rules state was seen to hold.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
