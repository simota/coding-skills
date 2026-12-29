---
name: coding-test
description: "Load before writing tests or repairing a flaky one: test cases, coverage, regression tests, asserts, unreliable suite, fuzzing, formal verification. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The checks that catch a defect: choosing cases, writing them so they fail for the
right reason, and repairing tests that lie or flake.

## Before starting

- Name what would break unnoticed. That is the test worth writing; a coverage
  number is not
- Read the existing tests for the house style, and run them: a failure found later
  looks like yours
<!-- deliver:sizing -->
- Do a small reversible ask directly. Only when, after reading, the deliverable is still
  open or a mistake is expensive to undo, ask one question with its default
  (`_coding/SIZING.md`). What the request allows is not asked again
- Owner unclear: `_coding/ROUTING.md`. Goods conflict: `_coding/VALUES.md`. Another skill
  takes over: `_coding/HANDOFF.md`
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Before the check that decides, write what it will show. Two misses in a row: stop
  editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

| Situation | How to proceed |
|---|---|
| Choosing cases | [cases](playbooks/cases.md): each rule the code states, both sides of each boundary, each error path |
| A test passes sometimes | [flaky](playbooks/flaky.md). Find which side is wrong: a flake can be a race in the product. Never a retry, a skip or a longer sleep |
| What the expected value should be | [oracles](reference/oracles.md): from the spec, never copied from the output. No single value: a property, or a [proof](reference/proofs.md) where the repo has a prover |
| Untrusted bytes reach a parser | [fuzzing](reference/fuzzing.md) |
| A regression test for a fixed bug | See it fail with only the fix removed, then restore ([oracles](reference/oracles.md) § The regression-test rule) |
| The code disagrees with its spec | The test asserts the spec, and the defect is reported or goes to `coding-debug`. Never pin the wrong value silently |
| It needs many mocks | Test a level up |
| The suite is slow | Find the few slow tests by the runner's durations |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

## Always / Never

- Always: assert what a caller depends on (value, state, message), and name the test
  for its case
- Always: keep tests independent of order, the clock, the network and the machine
- Never: weaken an assertion, or assert only that nothing was raised or that a mock
  was called
- Never: branch inside a test. Parameterise instead

## Verify with

Each new test was seen red, then green (evidence: `executed`): predict the failing
assert, break the code on purpose, run, restore. Never seen red is `inspected`.
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The cases are green after being red, nothing was weakened, and the behaviour still
unguarded is named.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
