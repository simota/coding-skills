<!-- coding:guidance -->
# Fix — from the two lists to a tree a second pass finds clean

Entered only when the ask covers fixing what a pass finds ("run a garden pass
and fix what it finds"). A pass asked for alone stops at its report, and one
named thing to fix is its owner's, with no pass. The route is `garden-to-zero`
in `registry/routes.yaml`. Garden still edits nothing: it reads, each owner
fixes, and garden reads again.

## Before the first fix

1. Run the pass whole ([sweep](sweep.md)). A pass that stops at the gate is a
   cycle too: its one finding is fixed, and the next pass goes on from there
2. Record what the re-run is judged against: the commit, the files dirty at
   the start, and for each finding its command and the output it gave. The
   commit also fixes the starting count of suppressions, skips, exclusions,
   thresholds and tests
3. Settle the brief. `goal` is an area whose agreed findings are gone, `axes`
   is every finding in the left column below, `max_attempts` is two per
   finding. The ask to fix is the go-ahead for that column and for nothing else

| Fixed without asking again | Held for the human, never fixed on the way |
|---|---|
| Every finding with evidence and a skill that takes it, blocking or only recorded | A Question; a boundary in question; an agent rule and code that disagree with nothing to say which is wrong |
| Dead weight whose name, whole and in parts, a search finds nowhere else: a loader builds names from strings | An export the package's manifest or published docs offer to callers outside the repo |
| A skipped test that passes, or fails for a cause in the code | A test to retire, or one whose expected value would have to move |
| A doc the code's tests contradict: `coding-refactor` corrects it, since no later change is coming | An upgrade or an advisory, a tool the host does not have, anything that leaves the machine |
| A gate that is absent or cannot run: without one nothing here can be judged | Anything else the host never had: a `REVIEW.md`, boundary rules, a suite budget. Absent is not broken |
| | A finding in a file dirty at the start: it is someone's work in progress |

Held ones do not stop the rest. Ask about them once, at the end, with a default each.

## One cycle

1. Load each owner in the route's order, only those with a finding: the gate
   and its checks first (`coding-setup`), then what is red (`coding-debug`),
   then the tests that let a structure change be checked (`coding-test`), then
   structure (`coding-refactor`), and changed behaviour last (`coding-implement`).
   A check switched back on lists what it was hiding: those findings join the list
2. The owner takes a finding with its command and output, and reproduces it
   before editing. One that does not reproduce is dropped, and the report says so
3. After each fix: the finding's command no longer yields it, and the gate is
   no redder than before. A fix that fails either is undone, by its own paths
   only, and tried once more another way. The second failure is `BLOCKED`
4. One local commit per finding, its paths named, in the host's convention, so
   any one can be reverted alone. On the default branch, start a branch first.
   Asked not to commit, leave the edits and say so. Nothing is pushed
5. Run the pass again over the same scope, whole

## What counts as gone

The judge is the re-run, never the owner's word that it is fixed. A finding is
still open when its command went quiet because of any of these since the start:
a suppression, an exclusion, a skip or a raised threshold was added; a test was
deleted or its expected value moved; the command itself was changed to look
elsewhere. Read `git diff <start commit>` over the checks' configuration and
the tests for exactly this.

## When it stops

| State | Result |
|---|---|
| The gate is green, every agreed finding is gone, and one whole pass adds none | `DONE`. Held findings are listed for the human and do not lower it |
| A finding is `BLOCKED`, or came back after being fixed | `PARTIAL`. One that came back is two owners undoing each other: it goes to the human, not round again |
| The cycle limit is reached | `PARTIAL`, each finding left `DEFERRED` with its owner and command |
| The run was cut off | Ask again. The commits hold what was fixed and a new pass finds the rest: nothing else is kept |

## The report

The first line: how many findings were found, fixed, held and left, after how
many cycles, and the branch. Then one line per held finding (the question, its
default) and per one left. The commits are the list of what was fixed.
