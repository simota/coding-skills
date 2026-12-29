---
name: coding-debug
description: "Load first when something is broken: a bug, an error, a regression, a failing suite, or why is this broken. Reproduce, prove the root cause, fix minimally. Load it before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Before starting

- **Here `T0`** is a one-line cause with a one-line fix; a bisect, or anything
  spanning modules, is not

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a cause you cannot
  demonstrate at will is a correlation

| Situation | How to proceed |
|---|---|
| The fix is not obvious after the cause is proved | Hand the shape decision to `coding-plan` rather than improvising in a hot file |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| The fix is written and about to be run | Predict what the reproduction does now (which assert, what output) before running it. A fix confirmed by a run nobody predicted is a fix nobody can explain |

## Verify with

The reproduction is the oracle: it failed before, it passes after, and both were
observed in the same session (evidence: `executed`). Anything else about the
cause is a hypothesis.
