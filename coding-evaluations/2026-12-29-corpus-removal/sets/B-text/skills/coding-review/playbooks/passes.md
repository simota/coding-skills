# Passes — what a review of a diff has to cover

Each pass is a set of questions owed to every changed file, not a separate
reading. A small diff can answer them all in one; a pass has run when each of its
questions was asked of the whole diff.

## Pass 4 — cost and clarity

- The comment that excuses or warns: a workaround, an apology, a "do not
  call before X". Agents copy what is nearby, so it spreads. Name the type,
  test, or lint rule that would enforce it instead

- The page that restates: a README, guide or plan in the diff describing what
  the code does. The same cover test: nothing lost means it is deletable down
  to a pointer; a why or an outside constraint lost means that part stays

## Pass 5 — the checks

- Does each new assertion touch a value or path that exists only in this diff? A
  test that would pass verbatim against the base is not guarding the change. Say
  so, and leave proving it by reverting to `coding-test`

## Order and stopping

Settle 0, then 1, then cover 2 to 5 in any order. Stop and report early if pass 0
finds a shape problem, or if pass 1 finds a defect that will change the whole
approach, since the rest of the review will be rewritten anyway.
