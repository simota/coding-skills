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

- **State the blast radius of the cause**: everywhere else this pattern occurs,
  and whether data already written is affected. A bug that corrupted data is not
  fixed when the code is fixed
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

The mechanism is stated in one sentence, the reproduction that failed now
passes, the same cause elsewhere has been searched for, and any damage already
done is named.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
