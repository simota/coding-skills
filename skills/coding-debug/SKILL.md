---
name: coding-debug
description: "Load first when something is broken: a bug, an error, a regression, a failing suite, or why is this broken. Reproduce, prove the root cause, fix minimally. Load it before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

Getting from a symptom to a proved cause, and then to the smallest fix that
removes it, with the failing case that proves the diagnosis.

## Before starting

- **Reproduce it before fixing.** Read what is needed to identify the trigger
  and a safe setup first. A bug you cannot trigger cannot be claimed fixed
  ([reproduce](playbooks/reproduce.md))
- **Write down the symptom precisely**: what was expected, what happened, and
  the exact input with its environment and version. "It's broken" is a report, not a symptom
- **Establish the baseline.** Does it fail on a clean checkout? On the last
  release? A failure that predates the change under suspicion is a different bug
- **Here `T0`** is a one-line cause with a one-line fix; a bisect, or anything
  spanning modules, is not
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

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a cause you cannot
  demonstrate at will is a correlation

| Situation | How to proceed |
|---|---|
| It cannot be reproduced yet | [reproduce](playbooks/reproduce.md). Inspect the input and environment; defer the fix, not the investigation |
| It worked before and does not now | [bisect](playbooks/bisect.md). Find the commit, then read it |
| It reproduces sometimes | Do not chase it by rerunning. Find what differs between runs: order, time, concurrency, leftover state |
| You have a hypothesis | Design the observation that would disprove it, and run that. A confirmation-only test confirms anything |
| Two changes were made to test one hypothesis | Revert one. Two variables means the next result is uninterpretable |
| The stack trace points at library code | The cause is almost always in the argument you passed. Read the call site before the library |
| The fix is not obvious after the cause is proved | Hand the shape decision to `coding-plan` rather than improvising in a hot file |
| The same failure has been chased twice with no progress | Stop and state what is known, what was ruled out, and what would settle it |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| The fix is written and about to be run | Predict what the reproduction does now (which assert, what output) before running it. A fix confirmed by a run nobody predicted is a fix nobody can explain |

## Always / Never

- Always: prove the cause before fixing: the mechanism from input to wrong
  output, stated in one sentence and demonstrated
- Always: change one thing at a time, and observe after each change
- Always: after the fix, confirm the original reproduction now passes and
  that it failed before the fix. A fix never seen to change a failing result is
  a guess with better formatting
- Always: check whether the same cause exists elsewhere in the codebase. The
  copied pattern is the reason a fix does not take
- Never: fix a symptom you cannot explain. A change that makes the failure
  disappear without a mechanism has moved it, not removed it
- Never: change a test to match broken behaviour, delete a failing assertion, or
  add a retry to make a flake pass. That deletes the evidence
- Never: leave debug instrumentation, added logging, or a loosened timeout in
  the diff
- Never: leave a comment narrating the fix. What changed is the commit message's
  job; a caution the bug taught becomes the regression test, not a comment
- Never: expand the fix into nearby improvements. The diff must be small enough
  to be obviously about this bug

## Verify with

The reproduction is the oracle: it failed before, it passes after, and both were
observed in the same session (evidence: `executed`). Anything else about the
cause is a hypothesis.

- **`DONE` here**: cause proved, fix verified, the same cause searched for
  elsewhere, damage already done named, sweep balances
- **State the blast radius of the cause**: everywhere else this pattern occurs,
  and whether data already written is affected. A bug that corrupted data is not
  fixed when the code is fixed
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

The mechanism is stated in one sentence, the reproduction that failed now
passes, the same cause elsewhere has been searched for, and any damage already
done is named.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
