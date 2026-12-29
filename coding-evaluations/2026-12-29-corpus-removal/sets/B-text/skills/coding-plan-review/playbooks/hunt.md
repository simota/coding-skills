# Hunt — attacking the drawn plan

## Before the first attack

- Write down which views you expect to break, after reading the plan and
  the code and before the first attack. A hunt that finds exactly what its author
  expected was checking the author; an expected flaw that is not there is
  worth a line in the report

## One attack per view

- Failure: every empty cell and every `?` is a finding. "Noticed by:
  nobody" ranks first. A way back that can itself fail, and leaves worse

## The seams

Each of these is one name looked up in two views. A missing counterpart is a
finding, and it is drawn as two columns. A seam is checked only when both its
views are owed: a job with states and no screen has no screen to look them up
on. One left out is listed as not checked, with the reason its view is not owed.

- Every box in the structure appears in the sequence, or it does nothing

- Every arrow in the sequence has a row in the failure grid

- Every value stored in the data flow has a lane in the data lifetime

- Every step in the build order builds a box in the structure, and every `[new]`
  box is built by a step

- Every failure in the grid has a signal in operations

- Every arrow in the sequence is a link the network view allows

- Every rule has a check in the proof view that can run before release

- Every state has a screen that shows it, reachable in the screen flow

- Every part in the screen spec has a column or a source, every column a writer

- Every table is in the ER diagram, and every stored value is a column

- Every rule names something at least one view can show. A rule no view can
  show is unchecked, and the report says so

## What counts as a flaw

**Ranks 1–3 name the rule and the shortest path that breaks it**: the input,
the state, or the order of steps, one numbered mark per step. Without a path
it is a question, with the case that worries you, or it is dropped. Ranks 4–6
break no rule yet: they point at the mark (the `?`, the step, the box).
Not flaws: a different design that is not broken, a future requirement with no
number, a principle with no instance on the sheet.

| Rank | Kind | Test |
|---|---|---|
| 1 | A rule can be broken | A reachable order of steps ends in a state the rules forbid, and nothing reports it |
| 2 | No way back | Once the row is written or the message sent, no drawn step undoes it |
| 3 | A failure nobody owns | A step fails and no view shows who notices or what recovers |
| 4 | A gap | A `?` two implementers would fill differently |
| 5 | An unverifiable step | Nothing that can be run shows the step worked |
| 6 | More than the goal needs | A part that can be removed with every rule still holding |

## How sure

- Confirmed: a probe was run and showed it (`executed`), or every step of
  the path was opened in the plan and the code (`inspected`; say which)

- Likely: the path is named and reads as broken; nothing was run

- Question: the answer depends on an intent the plan does not state. It
  takes the rank of its bad answer, and at rank 1–3 it blocks until answered

A flaw about what existing code does is proved by the smallest probe that shows
it (a script or a test in a scratch directory outside the repo), and reported
as the command, what it printed, and what the rule requires. Nothing is left in
the tree.

## Stopping

- **After the plan changes, redraw the views the change touches, then re-run
  every seam.** A fix in one view is how a flaw moves to the next

- **Zero is one full pass over every view and seam that adds no flaw of rank
  1–3.** Ranks 4–6 are reported, and the human decides which the plan carries

- **The same flaw back twice goes to the human.** It points at the rules or the
  premise, not at the plan's wording

## In the report

- Per flaw: rank, how sure, the rule in the reader's sentence with the numbered
  path on its drawing (ranks 1–3) or the mark it points at (ranks 4–6), and the
  smallest change to the plan that removes it (stated, never applied)

- The views drawn, the views not owed, the rules no view could show

- The expected flaws that were not found
