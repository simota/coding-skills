---
name: coding-test
description: "Load before writing tests or repairing a flaky one: test cases, coverage, regression tests, asserts, unreliable suite, fuzzing, formal verification. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Before starting

- **Run the tests that reach what you will touch first** (a `.verify/baseline-<sha>`
  for this commit is read instead). A failure found after your change looks like yours

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a rule that cannot
  fail is not a check

| Situation | How to proceed |
|---|---|
| Writing a regression test for a fixed bug | Write it so it fails on the pre-fix code. Verify by removing only the fix, recoverably ([oracles](reference/oracles.md) § The regression-test rule), running it, and restoring |
| The code is hard to test | That is information about the code, not about testing. Usually a missing seam: hand it to `coding-refactor` rather than building elaborate mocks |
| The suite is slow | Find the few slow tests before optimising the many fast ones: `.verify/timings` names the slow check, the runner's durations report the test. Slow suites stop being run, and an unrun suite catches nothing |
| A test fails after a change | Classify it before editing either. If the code may be wrong, the cause is `coding-debug`'s (`registry/capabilities.yaml`); repair only what is shown to be the test's fault |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Verify with

A test is proved by watching it fail and then pass (evidence: `executed`).
Both halves are required — a test that was never seen red is `inspected` at
best, and the entry says why it could not be made to fail.

- **`DONE` here**: cases written, each seen red then green, the tests reaching
  the change green, the full set green or delegated (`_coding/CONTRACT.md`), and the sweep balances. Where repairing the full set was not the task, each remaining failure is shown by the
  baseline to pre-date the change and recorded `OUT-OF-SCOPE`

- A skipped or quarantined test is `UNVERIFIED` for whatever it covered, and
  its `open` entry names what is no longer guarded
