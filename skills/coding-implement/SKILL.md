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

- Here the tie usually goes to `_coding/VALUES.md` §4, the existing shape over the better shape,
  with its carve-out: a precedent that is unsafe or wrong is not copied

| Situation | How to proceed |
|---|---|
| No precedent anywhere | Get the thinnest end-to-end path running first, then widen |
| The change spans more than about three files | Split it into steps that each leave the tree green |
| The code meets something you do not control: network, filesystem, another service, user input | [boundaries](playbooks/boundaries.md) |
| The change draws something a person sees: a screen, a component, a chart, an email | [screens](playbooks/screens.md) |
| The point is speed, memory or throughput, or a measured number will be reported | [performance](playbooks/performance.md) |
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
- Never: write a comment, except a cited outside constraint, a directive a tool reads, a
  licence or provenance header, or a test's oracle identifier. What it would say becomes
  a name, a type, a test or a lint rule, and what it would excuse is fixed (`_coding/CONTRACT.md`)

## Verify with

Confirm by running it: the test, the build, the request, the program (evidence:
`executed`). Reading the diff back is `inspected` and supports completion only
where nothing can be run, with the reason stated.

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

Every acceptance criterion is met, the change has been observed working rather
than reasoned about, and the sweep balances.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
