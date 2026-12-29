---
name: coding-garden
description: "Garden pass on a repo before work starts, or when resuming or inheriting one: tree health, red tests, silent checks, doc drift, stale dependencies, over-implementation. Report-only, routed."
allowed-tools: Read, Grep, Glob, Bash
---

## Owns

The state of the tree as it stands, read before new work goes on top of it:
whether the checks still run and still cover what they claim to, whether the
docs still say what the code does, whether the architecture still keeps its
declared rules, and what has grown that nothing needs: dead code, duplicates,
comments excusing the code, dependencies left behind. It reports and routes.
Every finding names the skill that takes it, and finding something wrong never
authorises fixing it here. Ownership of adjacent work is defined in
`registry/capabilities.yaml`.

## Before starting

- **Read the host's gate, then run it first**: its result decides the pass. A
  step writing in the checkout runs in a copy; one changing state outside it or
  fetching from the network runs only on a go-ahead. Unrun, it is reported unchecked

- **Scope by the work about to start**, not by the whole repository. Scope sets
  where the pass runs, never its tier: a pass that routes findings is `T1`, and
  `T0` is only the gate run, asked for alone. No work named: the area is the tree

- **Nothing leaves the machine without a go-ahead.** Asking a package registry
  what is current sends the dependency list. Ask before the pass; without a
  yes, dependencies go in the brief's `excludes` and the report names them

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a finding a command
  produced outranks one a reading produced, and a category with no command is
  reported as unchecked, never filled in by impression

| Situation | How to proceed |
|---|---|
| Starting a pass | [sweep](playbooks/sweep.md): the order, what blocks the start and what is only recorded, and which skill takes each finding |
| Deciding what can check a category mechanically | [checks](playbooks/checks.md): structure first, then a declared rule a tool enforces, then a reading, which proves least |
| The gate is red on the untouched tree | Read which check failed. It fails in the area about to change: stop the pass, and that is the report's first line, routed to `coding-debug`. It is absent or cannot run (no script, a tool not installed): stop, routed to `coding-setup`. It fails only elsewhere: record that with its area and run the remaining steps |
| A check exists and passes on anything | A silent gate is worse than a missing one. It goes on the blocking list for `coding-setup`, and the pass goes on |
| Asked to fix, remove or set something up | Not a pass. Name the owner from [sweep](playbooks/sweep.md) and hand the ask on without running one |
| The host has no tool for a category | Report it unchecked, with the kind of tool that would check it. Adopting one adds a dependency, so it goes to `coding-setup` and the human decides |
| The same kind of finding was fixed before | Search the history for the earlier fix. A second occurrence is also sent to be closed for good: [sweep](playbooks/sweep.md) § The second sighting says by whom |
| A finding rests on judgement: an abstraction nothing needs, prose that reads out of date | `inspected` at best. It goes in as a Question for the human, who decides whether it is work, or it is dropped |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: one finding, one owner. The routing table in
  [sweep](playbooks/sweep.md) names it; a finding with two owners is two findings

- Never: edit, install, upgrade, format, or regenerate in the tree. A generator
  run to detect drift writes files: run it in a `cp -R` copy outside the
  checkout (never a worktree), or report the category unchecked

## Verify with

A finding is proved by its owner being able to reproduce it: each carries the
command that produced it (evidence: `executed`) or the `file:line` it was read
at (`inspected`, with why nothing could be run).

- Findings travel in `done` with list, owner and evidence, never as `BLOCKED`,
  and `next` is none; `open` holds residuals at the `file:line` each concerns

- **`DONE` here**: the gate's state is known, every category in scope was run or
  is a finding saying why it could not be, and every finding has one owner. A
  pass stopped at the gate is `PARTIAL`, each step not run `DEFERRED` until the gate runs green

- Writing nothing, the sweep reads `0 changed / 0 evidenced`, and `git status`
  and a hash of `git diff` read back after the pass match those taken before it

## Done when

The gate's state on the untouched tree is known, each category in scope has
been run or reported unchecked with its reason, and every finding sits on one
of two lists, blocks the start or recorded, with the skill that takes it.
