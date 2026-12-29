---
name: coding-explore
description: "Load first, before reading code to answer a question: where something lives, who calls it, safe to delete, how a path works, what a change touches, blast radius, structure, history, unfamiliar code."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

Answering where, how, why and what breaks, for code that already exists. It
produces understanding, never a diff.

## Before starting

- Write the question as one sentence, and what would settle it: a path, a call
  chain, a commit. A question with no end returns a tour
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
| You know a name or string | Grep it. Three empty searches mean the vocabulary is wrong: start from the entry point and read inward ([search](playbooks/search.md)) |
| "What breaks if I change or delete this", "is it still used" | **A name's grep hits are never the whole list**: a caller can build the name at run time. Search its pieces (the stem without prefix or suffix, the module path), open whatever does `getattr`, `import_module`, a registry or a config lookup, and check scripts, cron, CI and docs. Data, wire formats or other deployables involved: [blast-radius](playbooks/blast-radius.md) |
| "Why is it like this" | [history](reference/history.md): `-S` and `-G` search different axes, and `..`/`...` invert between `log` and `diff` |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: give `file:line` for every claim, and mark what was inferred
- Always: say what was not searched and what could still hide a caller. Without
  it the answer reads as exhaustive
- Never: edit, format or "fix while here". What looks wrong is reported
- Never: call a name match a caller before reading the line

## Verify with

Each claim carries a `file:line` that was opened (evidence: `inspected`); a claim
about runtime behaviour was run (evidence: `executed`).
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The question is answered at specific lines, with what was not looked at named.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
