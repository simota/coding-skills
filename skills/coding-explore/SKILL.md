---
name: coding-explore
description: "Load before reading code to answer a question: where something lives, who calls it, how a path works, what a change touches, blast radius, structure, history, unfamiliar code. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

For code that already exists, this skill answers where, how and what breaks:
it locates a feature, traces a value from entry to storage, maps the blast
radius of a proposed change, and reads history for why something is the way it
is. It produces understanding, never a diff.

## Before starting

- **Write the question down as one sentence before searching.** "How does X
  work" is not a question; "which code decides whether X is retried" is. An
  unbounded exploration returns a tour, and a tour answers nothing
- **Decide what would end the search**: the file path, function name, call
  chain or commit that will constitute the answer
- Here `T0` is one obvious lookup answered in a line; several areas is `T1`:
  settle the brief, then order the passes
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under
  three files, acceptance in one sentence: act and report in a sentence or
  two, the evidence still required. Otherwise settle the brief first (`T1`), or route it
  when two or more skills own parts of it (`T2`) (`_coding/SIZING.md`)
- Ask before executing only when the deliverable's shape or its acceptance is
  not determined, a word carries no achievement condition ("improve", "clean
  up"), a term has two meanings, or the work is expensive to undo: one question,
  with the default taken if nobody answers. Reading to find out is not executing
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §1 honesty over speed: a claim you did not
  confirm is a guess, and it is reported as one

| Situation | How to proceed |
|---|---|
| You know a name, symbol, or string | Grep for it first. The cheapest search that could work runs first |
| You know only the behaviour | [search](playbooks/search.md): work inward from the entry point the user can see |
| The question is "what breaks if I change this" | [blast-radius](playbooks/blast-radius.md) |
| The question is "why is it like this" | [history](reference/history.md): `-S` and `-G` search different axes, and `..`/`...` invert between `log` and `diff` |
| Three searches returned nothing | The vocabulary is wrong. Find the entry point and read outward instead of guessing more names |
| The answer looks obvious after one file | Read the line and report it. Look further only where something in [search](playbooks/search.md) § What hides from grep applies |
| Framework or generated code dominates the result | Exclude it by path and search again. Vendored code answers questions about the vendor |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: report `file:line`, never a paraphrase of where something is
- Always: distinguish what was read from what was inferred. "Called from three
  places" is a fact; "probably only used by the admin path" is a guess and is
  labelled one
- Always: state which directories were searched, which were not, and what
  a dynamic call or reflection could be hiding. An exploration reported
  without its boundary reads as exhaustive, and the next person builds on a gap
  they cannot see
- Never: edit, format, or "fix while I'm here". This skill is read-only, and
  finding something wrong does not authorise changing it: record it in `open` and hand it back
- Never: transmit code or findings off the machine without the human's go-ahead
  (`refute` included). Read-only is not permission to publish
- Never: report a call graph derived from names alone. A name match is a
  candidate; a read confirmation is a fact

## Verify with

An answer is proved by the reader being able to check it: every claim carries a
`file:line` a reader can open (evidence: `inspected`), and a claim about
runtime behaviour is `executed`: the test, the script, or the program was run.

- This skill holds no `Edit`/`Write`, so residuals go in the handoff's `open`
  with the `file:line` each concerns, never as a write
- **`DONE` here**: the question answered, every claim anchored to a path,
  confidence stated, unexamined areas named
- Writing nothing, the sweep reads `0 changed / 0 evidenced`; the `file:line`s
  the answer cites are its anchors, each `inspected` (read-only) or `executed` where run
<!-- deliver:report -->
- Grade every claim: `executed` (it was run) supports completion;
  `inspected` (read back) only where nothing could be run and the entry says
  why; `asserted` never does. The unit is the file written to: each carries
  a grade or sits in the residuals as `UNVERIFIED`, and a file in neither is how
  an unverified change leaves
- `status`: `DONE` (every criterion met, every file evidenced, where code
  changed the full suite green or delegated to a required CI check, zero `UNVERIFIED`,
  `BLOCKED` or `DEFERRED` residuals) / `PARTIAL` / `BLOCKED` (say what was tried)
- Every residual is `BLOCKED` / `OUT-OF-SCOPE` / `DEFERRED` / `UNVERIFIED`, in the
  handoff's `open` (a `T0`: in its report) only, never a `TODO` or `fix later` note in the tree.
  What this run writes holds no page saying what the code says: a built plan, its sheet, a
  restated behaviour is deleted, the why goes in the commit. Never omit the sweep: no note
  or hedge ("probably", "for now", 「暫定」) in this run's diff, files written against files
  evidenced (`swept, 0 notes; 7 changed / 7 evidenced`); else not `DONE` (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The one-sentence question has an answer anchored to specific lines, the
confidence in it is stated, and the parts of the codebase that were not looked
at are named.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
