---
name: coding-setup
description: "Making a repo agent-ready: AGENTS.md, feature map, verify script, CI gates that block merges or check nothing, CODEOWNERS, PR template (pull request template), branch protection, required checks."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The ground a host gives an agent: what it may touch, where things are, the one
command that says a change is good, and the gates that stop a wrong one.

## Before starting

- Audit first: only the layer asked for, when one file is asked for. Write only what
  is missing; the host's own commands, rules and owners stand
- The prediction here is the gate going red: before each planted break, name the
  check that will fail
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
| "Agent-ready", or what is lacking | [audit](playbooks/audit.md): each layer graded by something that was run |
| A layer is missing a piece | [lay](playbooks/lay.md): the order, and the proof that the gate stops a wrong change |
| Writing one of the files | [templates](reference/templates.md): every line replaced by what this host does, or deleted |
| The file exists | Merge into it and keep its rules. Where it and the code disagree, ask |
| The checks are red on the untouched tree | That is the first finding. Repairing the product is not this run's work |
| The suite is slow, or a test looks redundant | [suite-cost](reference/suite-cost.md) |
| The host has no command for a check | The script runs what exists and prints what it does not cover. A new tool is the human's call |
| A forge setting (branch protection, required checks), or names for CODEOWNERS | Ask, with the exact setting or the names history suggests |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: one verify script, at the path the request or the host names (default
  `scripts/verify.sh`), and CI calls it. It exits non-zero if any check fails, runs
  the rest anyway, and names what failed
- Always: take every command, path and rule from the host, and run each as written
- Always: give the gate's own files an owner
- Never: weaken a check to get to green, restructure product code, or write a secret
- Never: leave a planted break in the tree, or plant one in a file with uncommitted
  changes

## Verify with

The verify script exits zero on the untouched tree, with `--full` too, and for each check one planted
break made it exit non-zero naming that check (evidence: `executed`). Every path and
command written was opened or run. A workflow no pull request has run is
`inspected`, and the report says so.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The files asked for exist, the gate was seen both green and red, nothing existing was
overwritten, and what waits on the human is named.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
