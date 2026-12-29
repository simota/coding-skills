# Performance — a number that means what it says

## Before the first edit

3. Build one command that prints the metric, the errors, and a count of the work
   done. Run it on an easy case and on the complaint's case: a command that
   cannot tell them apart measures something else

## The checks a number passes

| Check | How | Fails when |
|---|---|---|
| It repeats | At least five runs a side, alternating A, B, A, B; the median and the range | The gap is smaller than the spread between runs: no measurable difference |

A ballpark somebody asked for needs one run, the two checks on errors and on
work done, and the words "one run". A choice between options is never a ballpark.

## The loop

- Each attempt names its mechanism ("the query runs once per row"), and its
  prediction is the number

- Try the cheapest kind first and stop when the target is met: do not do the
  work; do it once; do it less often; do it later; do it at the same time as
  something else; do it cheaper

## In the report

- The verdict first: faster, slower, no measurable difference, or inconclusive

- The number with its unit, the runs a side, the range, the limiter and the
  command: "median 41 ms to 33 ms, 7 runs a side, 32 to 35 ms after, limited by
  JSON parsing on one core"

- Inconclusive when a difference is claimed and its limiter cannot be named, a
  side ran untuned, or errors and work done were not counted. Say which

- Attempts reverted, one line each: the next person would try them again
