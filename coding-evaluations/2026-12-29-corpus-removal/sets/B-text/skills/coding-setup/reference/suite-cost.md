# Suite cost — what a test buys, and what it costs to run

Verified: 2026-11-26 — the budget lines of the verify script are re-run by the set's test_setup_templates suite: nothing written inside the budget, a line and `.verify/over-budget` past it, the exit code the same either way. The rungs and the order of moves have no automated check.

## Measuring

| What | From |
|---|---|
| Each check's time | `.verify/timings`, written by every run |
| Each test's time | The runner's durations from a `--full` run, written under `.verify/`: `pytest --durations=0`, `jest --json --outputFile`, `go test -json`, a JUnit report's `time` |
| What each test alone catches | Mutants killed per test (mutmut, Stryker, PIT, cargo-mutants), else coverage recorded per test (coverage.py `--cov-context=test`) |

The budget never fails the gate. A gate red on time is turned green by deleting
tests, the one move this page restricts. Over budget is a finding for the next
garden pass, and the budget is the human's number.

## Moves, cheapest loss first

1. **Run it less often.** A test that reaches nothing in the change leaves the default run: the related command, or a slow tier only `--full` runs.
   A slow test the change reaches still runs by default; a tier fixed by name or marker alone skips it. CI still runs it

3. **Run it in parallel.** The runner's own workers or shards (`jest --maxWorkers`,
   `go test -p`). A plugin that adds them is a new dependency: the human's

4. **Retire it.** Only a test that buys nothing alone, on the evidence below, each one agreed by a person. `coding-test` removes it.
   A request to delete is not that agreement: the reply shows the rung its evidence reaches and asks, and deletes nothing

## When a test buys nothing

| Rung | Evidence | It supports |
|---|---|---|
| Mutation | Zero mutants it alone kills, on a run that mutated what it calls | A retirement the human can agree to |
| Reading | The same input and the same assertion as another test, both `file:line` | A Question |

- A regression test pinned to a fixed bug, a test of a path that must never
  break, and the only test at its level for a path are retired on mutation evidence or not at all

- The pull request names each test retired, its evidence and the time saved, and
  its count of tests drops by exactly that number

- A red or flaky test is never retired as redundant: red is `coding-debug`'s, flaky `coding-test`'s
