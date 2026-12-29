---
name: coding-refactor
description: "Load before any refactor, behaviour identical: extract and extraction, rename, duplication, dead code, module boundaries, mechanical migration, code hard to work with. Load it first, before editing."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Before starting

- **Confirm the code is correct.** Refactoring around a bug bakes it in and
  hides where it lives. A defect found first goes to `coding-debug`

- **Here `T0`** is a local rename; a module split is not

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape over the better shape:
  two idioms cost every future reader more than one mediocre idiom

| Situation | How to proceed |
|---|---|
| The refactor keeps growing | Stop at the next green point where every caller is wholly on the old structure or the new ([moves](playbooks/moves.md) § Sequencing a larger restructuring), commit, and record the rest as `DEFERRED`. A caller left half-moved is worse than either end state |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| About to run the safety net | Predict that it stays green and that nothing else moves. A refactor whose honest prediction includes a changed output is not a refactor |

## Always / Never

- Always: leave no comment in the code a move touches, and add none. A what
  becomes the block's name: extract, rename, delete. A caution becomes a test
  that fails when it is ignored; a type or lint rule narrowing what callers may
  pass is `coding-implement`'s. An excuse is deleted, and the workaround under it
  marked `OUT-OF-SCOPE`. A cited outside constraint, like all `_coding/CONTRACT.md` never trims, is left alone

## Verify with

Behaviour preservation is proved by the same tests passing before and after,
run in the same session (evidence: `executed`). Where nothing can be run and a
mechanical transformation is uniform, a diff review is `inspected` evidence and
the entry says why nothing could be run.

- **Report what shrank.** Lines removed, branches removed, call sites
  consolidated, dependencies dropped. A refactor that only moves code around and
  removes nothing should say so, and justify itself on the named difficulty alone
