---
name: coding-explore
description: "Load before reading code to answer a question: where something lives, who calls it, how a path works, what a change touches, blast radius, structure, history, unfamiliar code. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---

## Before starting

- Here `T0` is one obvious lookup answered in a line; several areas is `T1`:
  settle the brief, then order the passes

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

| Situation | How to proceed |
|---|---|
| The question is "why is it like this" | [history](reference/history.md): `-S` and `-G` search different axes, and `..`/`...` invert between `log` and `diff` |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Never: edit, format, or "fix while I'm here". This skill is read-only, and
  finding something wrong does not authorise changing it: record it in `open` and hand it back

## Verify with

An answer is proved by the reader being able to check it: every claim carries a
`file:line` a reader can open (evidence: `inspected`), and a claim about
runtime behaviour is `executed`: the test, the script, or the program was run.

- This skill holds no `Edit`/`Write`, so residuals go in the handoff's `open`
  with the `file:line` each concerns, never as a write
