---
name: coding-test
description: "Load before writing tests or repairing a flaky one: test cases, coverage, regression tests, asserts, unreliable suite, fuzzing, formal verification. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The mechanism that catches a defect: choosing which cases are worth writing,
writing them so they fail for the right reason, repairing tests that lie
(flaky, tautological, or asserting the wrong thing), and getting a red suite
green honestly.

## Before starting

- **Name what would break and go unnoticed.** That is the test worth writing.
  Coverage percentage is not a goal; it measures lines executed, not behaviour checked
- **Read the existing tests first.** Their structure, fixtures, and naming are
  the house style, and a second style makes the suite harder to work in than an
  imperfect consistent one
- **Run the tests that reach what you will touch first** (a `.verify/baseline-<sha>`
  for this commit is read instead). A failure found after your change looks like yours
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

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a rule that cannot
  fail is not a check

| Situation | How to proceed |
|---|---|
| Choosing which cases to write | [cases](playbooks/cases.md). Derive from behaviour and boundaries, not from lines |
| A test passes sometimes | [flaky](playbooks/flaky.md). Never fix it with a retry or a longer sleep |
| Deciding what the expected value should be | [oracles](reference/oracles.md). Ask where it came from. A value copied from the output asserts that the code equals itself. No single value exists: a property over generated inputs (§ 3. Property). It must hold for every input, or a prover is in the repo: [proofs](reference/proofs.md) |
| Untrusted bytes reach a parser, decoder or protocol handler | [fuzzing](reference/fuzzing.md). A crash is the floor; the harness asserts the output, and each finding is pinned as a regression case |
| Writing a regression test for a fixed bug | Write it so it fails on the pre-fix code. Verify by removing only the fix, recoverably ([oracles](reference/oracles.md) § The regression-test rule), running it, and restoring |
| The code is hard to test | That is information about the code, not about testing. Usually a missing seam: hand it to `coding-refactor` rather than building elaborate mocks |
| A test needs six mocks to run | The unit is wrong. Test a level up, where fewer things need faking |
| The suite is slow | Find the few slow tests before optimising the many fast ones: `.verify/timings` names the slow check, the runner's durations report the test. Slow suites stop being run, and an unrun suite catches nothing |
| A test fails after a change | Classify it before editing either. If the code may be wrong, the cause is `coding-debug`'s (`registry/capabilities.yaml`); repair only what is shown to be the test's fault |
| Asked to raise coverage to a number | Say what the number will and will not buy, then cover the behaviour that would break silently |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| About to run a new test | Predict the failure first: which assert, what message. A test that passes on its first run predicted nothing, and may be asserting nothing. For behaviour that already works, get the red by breaking the code under test on purpose, then restore it |

## Always / Never

- Always: see a new test fail first, for the reason it claims, before making
  it pass. An assertion never observed failing proves nothing
- Always: assert on behaviour the caller depends on: the returned value, the
  persisted state, the message sent. Not on how the code got there
- Always: name the test after the case it pins: what, under what condition,
  expecting what
- Always: keep tests independent: no shared mutable state, no ordering
  dependency, no leakage between runs
- Never: make a test pass by weakening it. Loosening an assertion, adding a
  retry, extending a timeout, marking it skipped, or asserting only that it did
  not raise. Each of these deletes the evidence and leaves the suite reporting green
- Never: mock the thing under test, or assert that a mock was called as the only
  assertion. That tests the wiring of the test
- Never: put branching logic in a test. A conditional means the test asserts
  different things on different runs and no longer names one case. Parameterised
  cases and property-based generators are not this: they run the same assertion
  over many inputs, which keeps one case per assertion
- Never: commit a test that depends on the wall clock, the network, the
  filesystem outside a temp dir, or a specific machine
- Never: comment a test with what its assertion already says. The name carries
  the case; the one comment a test owes is the identifier of its oracle

## Verify with

A test is proved by watching it fail and then pass (evidence: `executed`).
Both halves are required — a test that was never seen red is `inspected` at
best, and the entry says why it could not be made to fail.

- **`DONE` here**: cases written, each seen red then green, the tests reaching
  the change green, the full set green or delegated (`_coding/CONTRACT.md`), and the sweep balances. Where repairing the full set was not the task, each remaining failure is shown by the
  baseline to pre-date the change and recorded `OUT-OF-SCOPE`
- A skipped or quarantined test is `UNVERIFIED` for whatever it covered, and
  its `open` entry names what is no longer guarded
- **Report what is still uncovered.** A test report without its gaps reads as
  proof of correctness, which no suite has ever been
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

Each new case was observed failing for its stated reason and then passing, the
tests reaching the change are green, the full set is green or delegated to a required check, or, where repairing it was not the task, each remaining failure is shown to pre-date the change,
no assertion was weakened to get there, and the behaviours still unguarded are named.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
