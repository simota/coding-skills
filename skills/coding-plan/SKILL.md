---
name: coding-plan
description: "Deciding the shape before code exists: interfaces and signatures, the data model, error and state design, build order, and the trade-off between options. Use when the approach is not obvious."
allowed-tools: Read, Grep, Glob, Bash, Write
---
<!-- coding:contract -->

## Owns

Choosing what shape the code takes before any is written: the interfaces
and their contracts, the model for state and data, which failures are
represented and which are not, what gets built in what order, and which of
several viable approaches to take and why. It produces a decision with its
reasoning, and at most a written plan. It does not implement.

## Before starting

- **A plan is only worth writing when the shape is not uniquely determined.**
  If one obvious approach exists and the acceptance fits in a sentence, this
  skill is overhead: hand straight to `coding-implement`
- **Read the neighbours first.** How this codebase already models similar things
  outranks how it should be modelled. Planning without reading produces a design
  the codebase rejects
- **Name the constraints that are actually fixed**: existing data, a deployed
  client, a deadline, a dependency that cannot change. A plan that ignores one
  of these is fiction
- **A plan is never `T0`**: a request that sizes `T0` has an obvious shape and goes
  to `coding-implement`, not through a plan
- **The dialogue is mandatory here**, whatever the size of the change
- A handoff received is checked first (`_coding/HANDOFF.md`, seven receiver
  checks), and every run returns one. Owner unclear? `_coding/ROUTING.md`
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

## Decide first

- Here the tie usually goes to §3 subtraction over addition: the option
  that removes something beats the one that adds a flag to guard it

| Situation | How to proceed |
|---|---|
| The codebase already solves something similar | Follow that shape. A second idiom costs every future reader, forever |
| Two or more approaches are viable | [options](playbooks/options.md): name them, price them, recommend one |
| The design centres on an interface others will call | [interfaces](playbooks/interfaces.md) |
| The design moves between states and the order of steps matters (a flow, a protocol, a lease) | [states](playbooks/states.md): model it, check every reachable state against its rules, chart the shortest path to each break |
| It touches persisted data or a public format | Plan the migration and the rollback before the feature. Data outlives code |
| The work is large or has an unclear middle | [sequencing](playbooks/sequencing.md): get a thin end-to-end path first |
| A requirement is ambiguous | Ask. One question now is cheaper than a plan built on a guess |
| You are tempted to design for a future caller | There is one caller. Design for it; add the seam when the second arrives |
| The plan is growing past a page | It is two pieces of work. Split it and say where the seam is |
| A claim here would be expensive to get wrong | [refute](refute.py). Ask first: it sends the claim and the code it cites to the other engines. Run this skill's `refute.py` with `--running <engine>` (claude, codex or agy) and the path to a JSON file listing `{id, claim, evidence?, where?}`; they are asked to break it, not agree, and a non-zero exit means at least one claim went unchecked, or the input or `--running` was refused (stderr says which). Read each verdict. `STANDS` is n engines finding nothing, never proof |
<!-- deliver:values -->
- Ties break by `_coding/VALUES.md`, read top to bottom: honesty over speed ·
  mechanism over intent · subtraction over addition · the existing shape over
  the better shape · what lasts over what helps today · the human decides what,
  the agent decides how. Against all of them, a harness that is correct and
  avoided has failed: when the ceremony costs more than the change, say so
  rather than performing it
<!-- /deliver:values -->

## Always / Never

- Always: state what the plan excludes as explicitly as what it includes
- Always: give each option a cost in the terms that matter here: files touched,
  reversibility, who has to know about it, what it forecloses
- Always: name the one assumption that, if wrong, invalidates the plan, and say
  how to check it cheaply before building
- Always: make a recommendation. A survey of options with no recommendation
  hands the work back rather than doing it
- Never: write implementation code. A signature or a schema sketch is the plan;
  a working function is `coding-implement`'s
- Never: plan around a fact that could have been looked up. Read the file
- Never: copy into the plan what the code already says. Cite it by `file:line`;
  the plan holds only what no code says yet: the decision, its reason, the
  options rejected
- Never: introduce an abstraction whose only justification is a hypothetical
  second use

## Verify with

A plan is checked against the code it will live in, not against itself: every
claim about existing behaviour is anchored to `file:line` (evidence:
`inspected`), and any load-bearing assumption is proved by running something
(evidence: `executed`) or is declared unproved.

- This skill holds `Write` but not `Edit`, so a residual inside an existing file
  goes in the handoff's `open` and in the plan document, never as an in-place edit
- **`DONE` here**: decision made, grounds stated, exclusions named
- **The report carries what is next at every tier, not only `T2`**: the first
  buildable step. The plan goes where the repo keeps design docs; with none,
  ask (default `docs/plans/<slug>.md`)
- **The plan names its own falsification.** "This is wrong if X" is what makes
  a plan checkable rather than persuasive
- **The plan is scaffolding and says so**: each step names what is deleted from
  it once built, and the file is deleted when the last step lands. The decision
  and its reason move into the commit that builds it; the shape is the code's,
  because the codebase is the only documentation (`_coding/CONTRACT.md`)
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

One approach is chosen, its cost and what it forecloses are stated, the
rejected options and the reason are recorded, the exclusions are explicit, and
the first buildable step is small enough to start immediately.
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
