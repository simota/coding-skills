<!-- coding:guidance -->
# Performance — a number that means what it says

A performance change is finished when a measurement says so. Reading the code
says where to look, never how much was gained.

## Before the first edit

1. Write the claim in the words the report will use: "export is 30% faster at
   the median on the 60,000-row file". Every check below tests that sentence
2. Pick the workload that reproduces the complaint: its data size, history and
   concurrency. If none reproduces it, that is the work, not the optimisation
3. Build one command that prints the metric, the errors, and a count of the work
   done. Run it on an easy case and on the complaint's case: a command that
   cannot tell them apart measures something else
4. Record the baseline and a green run of the tests that must stay green, then
   leave the command alone. Changing it restarts the baseline
5. Name the target, and how many attempts it is worth

## The checks a number passes

| Check | How | Fails when |
|---|---|---|
| What limits it | A profile, CPU per process, I/O wait; from a run whose timing is not reported, because a profiler slows the work | The limiter is a guess from reading. A load generator that saturates first was the thing measured |
| Both sides are set up alike | Release build, production flags, batching, pools, caches as warm as production has them, same data and versions | One side runs on defaults: configurations were compared, not implementations |
| It is possible | Bytes per second against the disk and the network; time saved against the time the changed part took | Removing a part that took 10% of the run made it 30% faster |
| It did not fail fast | Count errors, timeouts and retries, and check the output is correct | A rejection was timed as a success |
| The work happened | The rows were written, the request arrived, the result was used | A lazy generator nobody read, a promise nobody awaited, a cache hit |
| It repeats | At least five runs a side, alternating A, B, A, B; the median and the range | The gap is smaller than the spread between runs: no measurable difference |
| It matters | The path a person waits on, measured end to end | The part is 1% of the request, so 1% is the most it can give |

A ballpark somebody asked for needs one run, the two checks on errors and on
work done, and the words "one run". A choice between options is never a ballpark.

## The loop

One change, one measurement, then keep or revert. Changes that stack before
being measured cannot be told apart.

- Each attempt names its mechanism ("the query runs once per row"), and its
  prediction is the number
- Try the cheapest kind first and stop when the target is met: do not do the
  work; do it once; do it less often; do it later; do it at the same time as
  something else; do it cheaper
- Kept only when the metric moves past the spread and the tests stay green.
  "Might help" is reverted in full
- Several rejects in a row: change the kind of attempt, or profile again. The
  limiter moves once the first one is gone
- Correct and simple outrank the number. A win that changes behaviour is reverted

## In the report

- The verdict first: faster, slower, no measurable difference, or inconclusive
- The number with its unit, the runs a side, the range, the limiter and the
  command: "median 41 ms to 33 ms, 7 runs a side, 32 to 35 ms after, limited by
  JSON parsing on one core"
- Inconclusive when a difference is claimed and its limiter cannot be named, a
  side ran untuned, or errors and work done were not counted. Say which
- Attempts reverted, one line each: the next person would try them again

Adapted from pstack (cursor/plugins): `benchmark-checklist`, and the measurement
loop of its `hillclimb` and `perf-issue` playbooks.
