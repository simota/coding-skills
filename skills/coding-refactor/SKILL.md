---
name: coding-refactor
description: "Load before any refactor, behaviour identical: extract and extraction, rename, duplication, dead code, module boundaries, mechanical migration, code hard to work with. Load it first, before editing."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Changing how code is organised without changing what it does: extracting,
inlining, renaming, deduplicating, deleting the unused, moving things to where
they belong, and applying one mechanical substitution across a codebase.
Observable behaviour before and after must be identical, including error
messages, ordering, and timing that anything depends on.

## Before starting

- **Name the specific difficulty this removes.** "Cleaner" is not a goal;
  "this function is edited on every feature and nobody can tell which branch
  applies" is. A refactor with no named difficulty is churn with a merge conflict
- **Find the safety net before touching anything.** Which tests cover this? Run
  them and confirm green *now*. If nothing covers it, that is the first piece of
  work, not an afterthought ([safety-net](playbooks/safety-net.md))
- **Confirm the code is correct.** Refactoring around a bug bakes it in and
  hides where it lives. A defect found first goes to `coding-debug`
- **Here `T0`** is a local rename; a module split is not
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Before a check, write what it will show; after it, `hit`, `miss` or `void`. Two
  misses in a row in one area: stop editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape over the better shape:
  two idioms cost every future reader more than one mediocre idiom

| Situation | How to proceed |
|---|---|
| Choosing what move to make | [moves](playbooks/moves.md). Pick the smallest one that removes the named difficulty |
| Nothing covers the code | [safety-net](playbooks/safety-net.md). Characterise current behaviour first, then refactor |
| A behaviour change is also wanted | Refactor first, verify, commit. Then change behaviour separately. Never in one diff |
| The refactor keeps growing | Stop at the next green point where every caller is wholly on the old structure or the new ([moves](playbooks/moves.md) § Sequencing a larger restructuring), commit, and record the rest as `DEFERRED`. A caller left half-moved is worse than either end state |
| Duplication found in three places | Check whether they are the same thing or three things that currently look alike. Wrong abstraction costs more than duplication |
| Code appears unused | Prove it: grep, dynamic dispatch check, then history. Then delete it. Do not comment it out |
| The tests break during the refactor | Distinguish changed behaviour from broken imports or names. Revert behaviour changes; update only mechanical test references for the latter |
| Someone else is working in these files | Coordinate or defer. A large refactor across an active branch is a merge conflict with a delay on it |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| About to run the safety net | Predict that it stays green and that nothing else moves. A refactor whose honest prediction includes a changed output is not a refactor |

## Always / Never

- Always: take one move at a time, running the tests after each
- Always: keep the tree green at every commit
- Always: leave no comment in the code a move touches, and add none. A what
  becomes the block's name: extract, rename, delete. A caution becomes a test
  that fails when it is ignored; a type or lint rule narrowing what callers may
  pass is `coding-implement`'s. An excuse is deleted, and the workaround under it
  marked `OUT-OF-SCOPE`. A cited outside constraint, like all `_coding/CONTRACT.md` never trims, is left alone
- Always: get permission before anything irreversible, anything that leaves the
  machine, and anything touching secrets or credentials
- Never: change behaviour. Not the return value in an edge case, not an error
  message, not the log format, not the iteration order, not the exception type.
  If any of those must change, this is `coding-implement`'s work
- Never: introduce an abstraction for a second caller that does not exist

## Verify with

Behaviour preservation is proved by the same tests passing before and after,
run in the same session (evidence: `executed`). Where nothing can be run and a
mechanical transformation is uniform, a diff review is `inspected` evidence and
the entry says why nothing could be run.

- **Report what shrank.** Lines removed, branches removed, call sites
  consolidated, dependencies dropped. A refactor that only moves code around and
  removes nothing should say so, and justify itself on the named difficulty alone
<!-- deliver:report -->
- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The named difficulty is gone. The same cases and assertions pass, the diff contains
no behaviour change, and every commit in the sequence is independently green.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
