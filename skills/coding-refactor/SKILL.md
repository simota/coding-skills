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
- **Here `T0`** is a local rename; a module split is not, and a ten-file change
  needs permission unless it is one substitution applied identically everywhere
- A handoff received is checked first (the seven receiver
  checks in `_coding/HANDOFF.md`); every `T1`/`T2` run returns one, a `T0` one line. Owner unclear? `_coding/ROUTING.md`
<!-- deliver:sizing -->
- Size it before the first write, first match wins. `T0`: one skill owns it,
  reversible, under three files, acceptance in one sentence. Act and report in
  one line; it needs no brief and no handoff. `T1`: a `T0` condition fails, so
  settle the brief first. `T2`: two or more skills own parts of it, or it spans
  phases, so route it. `T0` drops the paperwork, never the evidence. Mis-sized: re-size and say so
- A dialogue comes first when the deliverable's shape is not uniquely
  determined, acceptance does not fit in one sentence, the request carries a
  word with no achievement condition ("improve", "clean up"), or the work is
  expensive to undo. Reading to find out is not executing. `excludes` may not be
  empty and execution waits on an empty `open_questions` (`_coding/SIZING.md`)
- A term with two meanings, or a concept with two names, is a question, never
  a silent choice: one question with its default, the answer into the brief's
  `terms` (at `T1`+ also the host project's `.agents/glossary.md`, if this run can
  write it, else `open`), and only those names from then on (`_coding/SIZING.md`)
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Register the prediction before the run, ideally before the edit: what will
  be run, and what observable result changes (a named test, an exit code, a
  value at a path). After it, report `hit`, `miss`, or `void` (it turned out
  unobservable). A `miss` costs nothing; an unrecorded `miss` costs the run.
  Two consecutive misses in one area mean the model of it is wrong: stop editing
  and read. `executed` with nothing registered supports "it ran", never "it
  works because X" (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

- Here the tie usually goes to §4 the existing shape over the better shape:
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
| A claim here would be expensive to get wrong | [refute](refute.py). Ask first: it sends the claim and the code it cites to the other engines. Run this skill's `refute.py` with `--running <engine>` (claude, codex or agy) and the path to a JSON file listing `{id, claim, evidence?, where?}`; they are asked to break it, not agree, and a non-zero exit means at least one claim went unchecked, or the input or `--running` was refused (stderr says which). Read each verdict. `STANDS` is n engines finding nothing, never proof |
| About to run the safety net | Predict that it stays green and that nothing else moves. A refactor whose honest prediction includes a changed output is not a refactor |
<!-- deliver:values -->
- Ties break by `_coding/VALUES.md`, read top to bottom: honesty over speed ·
  mechanism over intent · subtraction over addition · the existing shape over
  the better shape · what lasts over what helps today · the human decides what,
  the agent decides how. Against all of them, a harness that is correct and
  avoided has failed: when the ceremony costs more than the change, say so
  rather than performing it
<!-- /deliver:values -->

## Always / Never

- Always: run the tests before starting, and confirm they are green. A refactor
  begun on a red tree cannot be told apart from the thing that was already broken
- Always: take one move at a time, running the tests after each
- Always: keep the tree green at every commit
- Always: leave no comment in the code a move touches, and add none. A what
  becomes the block's name: extract, rename, delete. A caution becomes a test
  that fails when it is ignored; a type or lint rule narrowing what callers may
  pass is `coding-implement`'s. An excuse is deleted, and the workaround under it
  marked `OUT-OF-SCOPE`. A cited outside constraint, like all `_coding/CONTRACT.md` never trims, is left alone
- Always: get permission before any change spanning ten or more files. The only
  exception is one substitution applied identically everywhere
- Never: change behaviour. Not the return value in an edge case, not an error
  message, not the log format, not the iteration order, not the exception type.
  If any of those must change, this is `coding-implement`'s work
- Never: weaken assertions or change expected behaviour to make a refactor pass.
  Mechanical import and symbol updates may follow the move; the cases stay fixed
- Never: mix a rename with a logic change in one commit. It makes the logic
  change invisible in review
- Never: introduce an abstraction for a second caller that does not exist

## Verify with

Behaviour preservation is proved by the same tests passing before and after,
run in the same session (evidence: `executed`). Where nothing can be run and a
mechanical transformation is uniform, a diff review is `inspected` evidence and
the entry says why nothing could be run.

- **`DONE` here**: green before, green after, behaviour identical, sweep balances
- **Report what shrank.** Lines removed, branches removed, call sites
  consolidated, dependencies dropped. A refactor that only moves code around and
  removes nothing should say so, and justify itself on the named difficulty alone
<!-- deliver:report -->
- Grade every claim: `executed` (it was run) supports completion;
  `inspected` (read back) only where nothing could be run and the entry says
  why; `asserted` never does. The unit is the file written to: each carries
  a grade or sits in the residuals as `UNVERIFIED`, and a file in neither is how
  an unverified change leaves
- `status`: `DONE` (every criterion met, every file evidenced, zero
  `UNVERIFIED`, `BLOCKED` or `DEFERRED` residuals) / `PARTIAL` / `BLOCKED` (say what was tried)
- Every residual is `BLOCKED` / `OUT-OF-SCOPE` / `DEFERRED` / `UNVERIFIED`, in the
  handoff's `open` (a `T0`: in its line) only, never a `TODO` or `fix later` note in the tree.
  What this run writes holds no page saying what the code says: a built plan, its sheet, a
  restated behaviour is deleted, the why goes in the commit. Never omit the sweep: no note
  or hedge ("probably", "for now", 「暫定」) in this run's diff, files written against files
  evidenced (`swept, 0 notes; 7 changed / 7 evidenced`); else not `DONE` (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The named difficulty is gone. The same cases and assertions pass, the diff contains
no behaviour change, and every commit in the sequence is independently green.
<!-- deliver:surface -->
- Say what the moment needs. Start: what will be done and what is excluded.
  Mid-run: a line when the reader must act (a divergence from what was agreed,
  a path found blocked, work that would grow the scope) or when the run changes
  course; tool calls are already visible and are not replayed. A question names
  the decision it unblocks and the default taken if nobody answers
- End with the answer in one line: status and what changed; then the sweep
  line, then one line per residual a human must decide, then what is next. A
  reader who stops after the first line has the result
- The handoff is the record, the report is the view. The brief, the per-file
  grades and the `open` list travel in the handoff and are shown when asked
- Sized to the tier, the deliverable linked, never pasted: `T0` is one line
  with the sweep folded in, `T1` adds evidence and residuals, `T2` what is next.
  Trimming cuts what the reader already has: request, files, path (`_coding/REPORT.md`)
- Not bigger than it is. The requested scope is the deliverable; thought
  goes deeper into the one thing asked, never wider. A real problem is the
  exception: something that would break, is unsafe, or rests on a false
  premise is explained in full (`_coding/REPORT.md`)
<!-- /deliver:surface -->
