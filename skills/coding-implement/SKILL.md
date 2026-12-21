---
name: coding-implement
description: "Load before writing any code: a feature, an endpoint, a screen, business logic, a CLI, an integration, a dependency upgrade, performance work. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Turning a settled shape into code that runs: new behaviour, changed behaviour,
and the wiring between them, with checks that prove the change. Ownership of
adjacent work is defined in `registry/capabilities.yaml`.

## Before starting

- **Find where this is already done.** One precedent in the codebase outranks
  any general best practice. Follow its shape, including choices you would have
  made differently. **The exception is a precedent that is unsafe or wrong**:
  an injection, a missing authorisation check, a swallowed error, a race. Copy
  the shape, fix the flaw in the copy, and report that the original carries it
  (`_coding/VALUES.md` §4)
- **A defect in code that already ran is `coding-debug`'s**, even when the cause
  looks obvious (`registry/capabilities.yaml`). In code this run is writing, a
  defect whose cause does not fit in one sentence is a stop too. Hand it to
  `coding-debug` with the reproduction: implementing against a guessed cause
  produces a second bug on top of the first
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
<!-- deliver:predict -->
- Before running a check, write what it will show (a named test, an exit code,
  a value at a path); after it, `hit`, `miss` or `void`. Two misses in a row in
  one area: stop editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4, the existing shape over the better shape,
  with its carve-out: a precedent that is unsafe or wrong is not copied

| Situation | How to proceed |
|---|---|
| A similar implementation exists | Read it fully, then match its shape. Do not introduce a second idiom |
| No precedent anywhere | Get the thinnest end-to-end path running first, then widen |
| The change spans more than about three files | Split it into steps that each leave the tree green |
| The code meets something you do not control: network, filesystem, another service, user input | [boundaries](playbooks/boundaries.md) |
| Tempted to add a dependency | Check the standard library and current dependencies first. Weigh install, upgrade, audit, and supply chain against the lines saved |
| Nothing runs end to end yet, progress feels fast and unverifiable, or a diff is about to be handed off | [traps](playbooks/traps.md) |
| The change would also tidy something nearby | Do not. Behaviour change and cleanup in one diff is unreviewable. Mark it and hand it to `coding-refactor` |
| A test fails and the quickest fix is to change the test | Establish which is wrong first. Changing the test to match the code deletes the only evidence you had |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| About to run it for the first time | Predict the observable: the status code, the value written, the line logged. Where the prediction cannot be written, the spec has a hole, and it is cheaper to find it here |

## Always / Never

- Always: get permission first for anything irreversible, anything that leaves
  the machine (push, deploy, send, publish), and anything touching secrets or
  credentials
- Always: match the surrounding naming, error handling, and level of abstraction
- Always: build the means of checking the change alongside the change. A change
  with no way to run it gets split into one that can be run
- Always: handle the failure routes you decided to handle, and leave the ones
  you decided not to as a deliberate, stated choice
- Never: guard against states that cannot occur. Trust internal callers and
  framework guarantees; validation belongs where data actually arrives from
  outside (a user, a network, another system)
- Never: swallow an exception, silence a warning, widen a type to `any`, or pass
  `--no-verify` to make a failure disappear. The failure is the information
- Never: leave commented-out code, a stray debug print, or a `TODO`, `FIXME` or
  `#TODO(agent):` note. What is unfinished is a residual in `open`
- Never: write a comment. Nine in ten excuse the code: a name that does not say
  what, a workaround not fixed, a case not handled. Fix that and nothing is left
  to say: a what becomes a name; a caution a type, a test, or a lint rule. What stays:
  a cited outside constraint, a directive a tool reads, a licence or provenance header,
  a test's oracle identifier (`_coding/CONTRACT.md`)
- Never: leave a page saying what the code now says (a plan step just built, a
  note on this behaviour). Delete the copy; the why goes in the commit. Documentation the
  host publishes to its users is updated instead (`_coding/CONTRACT.md`)

## Verify with

Confirm by running it: the test, the build, the request, the program (evidence:
`executed`). Reading the diff back is `inspected` and supports completion only
where nothing can be run, with the reason stated.

- **Achievement requires every axis the brief agreed.** Judged on one oracle,
  there is always an axis that can be declared satisfied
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

Every acceptance criterion is met, the change has been observed working rather
than reasoned about, and the sweep balances.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
