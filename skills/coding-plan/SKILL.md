---
name: coding-plan
description: "Load before code exists to decide its shape or weigh up designs: interfaces and signatures, the data model, error and state design, build order, the trade-off between options. Load it first."
allowed-tools: Read, Grep, Glob, Bash, Write
---
<!-- coding:contract -->

## Owns

Choosing the shape before code exists: interfaces, the model for state and data,
which failures are represented, the build order, and which of several options to
take. It produces a decision with its reasons, never an implementation.

## Before starting

- One obvious approach needs no plan: say so and hand it to `coding-implement`
- Read how this codebase already models something similar. Its shape wins over a
  better one, and a fact that can be looked up is never planned around
- Name what is fixed: existing data, deployed clients, a deadline, a dependency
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
| Two or more approaches are viable | [options](playbooks/options.md): price each in files touched, reversibility and what it forecloses, then recommend one |
| Others will call the interface | [interfaces](playbooks/interfaces.md) |
| The order of steps matters: a flow, a protocol, a lease | [states](playbooks/states.md): check every reachable state against the rules |
| Persisted data or a public format changes | Plan the migration and the rollback before the feature |
| The work is large or its middle is unclear | [sequencing](playbooks/sequencing.md): a thin end-to-end path first |
| Tempted to design for a future caller | Design for the one there is. The option that removes something beats the one that adds a flag |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: recommend. State what is excluded, and the one assumption that would
  sink the plan with a cheap way to check it
- Never: write implementation code. A signature or a schema is the plan
- Never: repeat what the code says; cite it by `file:line`

## Verify with

Every claim about existing behaviour is anchored to a `file:line` that was opened
(evidence: `inspected`); an assumption the plan rests on was run, or is declared
unproved.

- The plan goes where the repo keeps design docs, else `docs/plans/<slug>.md`. It
  is scaffolding: the step that builds the last of it deletes it, and the reason
  moves into that commit
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

One approach is chosen with its cost, the rejected ones and why, the exclusions,
and a first step small enough to start now.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
