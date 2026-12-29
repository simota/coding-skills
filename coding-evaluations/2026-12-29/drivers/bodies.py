import pathlib,re,sys
REF="| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |"
B={}
B["explore"]=f"""## Owns

Answering where, how, why and what breaks, for code that already exists. It
produces understanding, never a diff.

## Before starting

- Write the question as one sentence, and what would settle it: a path, a call
  chain, a commit. A question with no end returns a tour

## Decide first

| Situation | How to proceed |
|---|---|
| You know a name or string | Grep it. Three empty searches mean the vocabulary is wrong: start from the entry point and read inward ([search](playbooks/search.md)) |
| "What breaks if I change or delete this", "is it still used" | **A name's grep hits are never the whole list**: a caller can build the name at run time. Search its pieces (the stem without prefix or suffix, the module path), open whatever does `getattr`, `import_module`, a registry or a config lookup, and check scripts, cron, CI and docs. Data, wire formats or other deployables involved: [blast-radius](playbooks/blast-radius.md) |
| "Why is it like this" | [history](reference/history.md): `-S` and `-G` search different axes, and `..`/`...` invert between `log` and `diff` |
{REF}

## Always / Never

- Always: give `file:line` for every claim, and mark what was inferred
- Always: say what was not searched and what could still hide a caller. Without
  it the answer reads as exhaustive
- Never: edit, format or "fix while here". What looks wrong is reported
- Never: call a name match a caller before reading the line

## Verify with

Each claim carries a `file:line` that was opened (evidence: `inspected`); a claim
about runtime behaviour was run (evidence: `executed`).

## Done when

The question is answered at specific lines, with what was not looked at named.
"""
B["plan"]=f"""## Owns

Choosing the shape before code exists: interfaces, the model for state and data,
which failures are represented, the build order, and which of several options to
take. It produces a decision with its reasons, never an implementation.

## Before starting

- One obvious approach needs no plan: say so and hand it to `coding-implement`
- Read how this codebase already models something similar. Its shape wins over a
  better one, and a fact that can be looked up is never planned around
- Name what is fixed: existing data, deployed clients, a deadline, a dependency

## Decide first

| Situation | How to proceed |
|---|---|
| Two or more approaches are viable | [options](playbooks/options.md): price each in files touched, reversibility and what it forecloses, then recommend one |
| Others will call the interface | [interfaces](playbooks/interfaces.md) |
| The order of steps matters: a flow, a protocol, a lease | [states](playbooks/states.md): check every reachable state against the rules |
| Persisted data or a public format changes | Plan the migration and the rollback before the feature |
| The work is large or its middle is unclear | [sequencing](playbooks/sequencing.md): a thin end-to-end path first |
| Tempted to design for a future caller | Design for the one there is. The option that removes something beats the one that adds a flag |
{REF}

## Always / Never

- Always: recommend. State what is excluded, and the one assumption that would
  sink the plan with a cheap way to check it
- Never: write implementation code. A signature or a schema is the plan
- Never: repeat what the code says; cite it by `file:line`

## Verify with

Every claim about existing behaviour is anchored to a `file:line` that was opened
(evidence: `inspected`); an assumption the plan rests on was run, or is declared
unproved.

- The plan goes where the repo keeps design docs, else `docs/plans/<slug>.md`. It
  is scaffolding: the step that builds the last of it deletes it, and the reason
  moves into that commit

## Done when

One approach is chosen with its cost, the rejected ones and why, the exclusions,
and a first step small enough to start now.
"""
B["plan-review"]=f"""## Owns

Drawing a written plan in every view it implies, then attacking the drawings for
design flaws before anything is built. It never decides the shape, revises the
plan, or implements.

## Before starting

- With no written plan there is nothing to draw: one held in a conversation is
  written down and confirmed first, none at all is `coding-plan`'s
- State the rules that must always hold, in the reader's sentences (never charged
  twice, no row lost on rollback). A flaw is a rule broken
- Open the code the plan lands in. The plan's claims about it are often the flaw

## Decide first

| Situation | How to proceed |
|---|---|
| Starting | [views](playbooks/views.md): which views this plan owes. Draw every owed view before attacking any |
| The views are drawn | [hunt](playbooks/hunt.md): the premise, one attack per view, then the seams between views |
| Writing it up | [sheet](playbooks/sheet.md): one self-contained page with the flaws flagged on the drawings and ranked |
| The plan does not say what a view needs | Mark it `?` and report the gap. Two implementers would fill it differently |
| Two views disagree | The finding is the seam. Show both sides |
| Things change independently and a rule must hold in every order | Chart the orders from the plan. No exhaustive check of them in the plan is a flaw |
| A flaw rests on how existing code behaves | Probe it in a scratch directory. Not run, it is `Likely` at best |
{REF}

## Always / Never

- Always: derive each mark from a plan line or an opened `file:line`
- Always: give a flaw the rule it breaks, the shortest path to the break, and the
  smallest change to the plan that removes it
- Never: edit the plan or write product code
- Never: report a design that is merely different, or pad the list. No flaws is a
  valid result

## Verify with

Every mark is anchored to a plan line or an opened `file:line` (evidence:
`inspected`); a flaw resting on existing code was probed (evidence: `executed`) or
says it was not.

- The sheet is a new file beside the plan (`<plan>.preflight.html`), and it goes
  when the plan does

## Done when

Every owed view is drawn and attacked, flaws are ordered by consequence, and what
could not be drawn or checked is named.
"""
B["implement"]=f"""## Owns

Turning a settled shape into code that runs: new or changed behaviour, its wiring,
and the checks that prove it.

## Before starting

- Find where the codebase already does this and follow its shape, whatever you
  would have chosen. **An unsafe precedent (an injection, a missing authorisation
  check, a swallowed error, a race) is not copied**: fix the flaw in the copy and
  report the original
- A defect in code that already ran is `coding-debug`'s

## Decide first

| Situation | How to proceed |
|---|---|
| No precedent, or nothing runs end to end yet | The thinnest end-to-end path first, then widen ([traps](playbooks/traps.md)) |
| The code meets a network, a filesystem, another service or user input | [boundaries](playbooks/boundaries.md): what happens on each failure is decided, then written |
| A person will see it: a screen, a chart, an email | [screens](playbooks/screens.md) |
| Tempted to add a dependency | The standard library and current dependencies first |
| A test fails and changing the test is the quick fix | Establish which is wrong. Bending the test deletes the evidence |
| Something nearby wants tidying | Leave it, and say so. Behaviour change and cleanup never share a diff |
| About to run it | Predict the observable: a status code, a value, a line. Where none can be written, the spec has a hole |
{REF}

## Always / Never

- Always: get permission for what is irreversible, leaves the machine, or touches
  secrets
- Always: the host's written rules (its lint, its docs check, CONTRIBUTING) win
  over this page
- Never: guard against states that cannot occur. Validate where data arrives from
  outside, once
- Never: swallow an error, silence a warning, widen a type to `any`, or pass
  `--no-verify`
- Never: leave a debug print, commented-out code, a `TODO`, or a comment, except a
  cited outside constraint, a directive a tool reads, a licence or provenance
  header, or a test's oracle identifier. A name, a type or a test says it instead

## Verify with

Run it: the test, the request, the program, with the failure paths too (evidence:
`executed`). Reading the diff back is `inspected`, and only where nothing can run.

## Done when

Every criterion the request and the host's rules state was seen to hold.
"""
B["debug"]=f"""## Owns

From a symptom to a proved cause, then the smallest fix that removes it, with the
failing case that proves the diagnosis.

## Before starting

- Reproduce it before fixing ([reproduce](playbooks/reproduce.md)), with the exact
  input, and check it fails without the change under suspicion

## Decide first

| Situation | How to proceed |
|---|---|
| It will not reproduce | [reproduce](playbooks/reproduce.md): vary data, version, config, order, time. Defer the fix, not the investigation |
| It worked before | [bisect](playbooks/bisect.md): find the commit, then read it |
| It fails only sometimes | Do not rerun until it passes. Find what differs between runs: order, time, concurrency, leftover state |
| You have a hypothesis | Predict what would disprove it and run that, one variable at a time |
| The trace points into a library | Read your call site first |
| The same failure was chased twice | Stop. Say what is known, what is ruled out and what would settle it |
| The cause is proved | **Search for the same mistake elsewhere**, by its shape and not its name. A copy with the same cause is fixed with it; a merely similar one is reported |
{REF}

## Always / Never

- Always: state the mechanism from input to wrong output in one sentence before
  fixing. A change that hides the failure without it has moved the bug
- Never: change a test to match broken behaviour, or add a retry or a longer
  timeout
- Never: leave instrumentation in the diff, a comment about the fix, or a nearby
  improvement

## Verify with

The reproduction failed before the fix and passes after it (evidence:
`executed`), and stays in the suite as the regression test.

## Done when

The cause is stated in a sentence, its other occurrences are fixed or named, and
any data already written wrongly is named too.
"""
B["refactor"]=f"""## Owns

Changing how code is organised with behaviour identical: extract, rename,
deduplicate, delete the unused, move, or one mechanical substitution.

## Before starting

- Name the difficulty this removes. "Cleaner" is churn
- Run the tests that cover the code, and see what they do not reach
- **List what others reach by the current location**: grep for importers of each
  name, `module.NAME = `, `patch(`, dotted strings, logger and pickled names. Every
  one still works after the move, from the old path, including a value others
  replace at run time

## Decide first

| Situation | How to proceed |
|---|---|
| No test reaches what will move | Pin current behaviour first, edge cases and error messages included. Hard to call at all: [safety-net](playbooks/safety-net.md) |
| Choosing the move | The smallest that removes the difficulty. A rename of stored names, or a restructuring in steps: [moves](playbooks/moves.md) |
| Code moves to another module | Re-export every public name from the old one. A constant others assign to stays where they assign it and is read from there at call time: a re-exported copy ignores the patch |
| Behaviour should change too, or a defect turns up | Not in this diff. Report it, or do it after |
| It keeps growing | Stop at a green point where no caller is half-moved |
| Blocks look alike | Merge them only if they change for the same reason |
| Code looks unused | Prove it: grep, dynamic lookups, history. Then delete it |
{REF}

## Always / Never

- Always: one move at a time, tests after each
- Always: leave no comment in the code a move touches, and add none: it becomes a
  name or a test. A cited outside constraint, like all `_coding/CONTRACT.md` never
  trims, is left alone
- Never: change a return value or its type, an exception, a message, a log name or
  an order

## Verify with

The same checks pass before and after in one session, and the prediction is that no
output moves (evidence: `executed`). For numeric or formatted output, compare old
and new over many generated inputs.

## Done when

The difficulty is gone, every old entry point still works, and nothing a caller can
observe changed.
"""
B["test"]=f"""## Owns

The checks that catch a defect: choosing cases, writing them so they fail for the
right reason, and repairing tests that lie or flake.

## Before starting

- Name what would break unnoticed. That is the test worth writing; a coverage
  number is not
- Read the existing tests for the house style, and run them: a failure found later
  looks like yours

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
{REF}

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

## Done when

The cases are green after being red, nothing was weakened, and the behaviour still
unguarded is named.
"""
B["review"]=f"""## Owns

Judging a change that exists: correct, complete at its boundaries, no larger than
the problem, readable later. It reports and never edits.

## Before starting

- **Get the whole change**: committed, staged, unstaged and untracked. An untracked
  file is in no diff, and every command succeeds on a partial one
- Know what it is meant to do, and read its callers and neighbours. Half of what
  matters is outside the hunk

## Decide first

| Situation | How to proceed |
|---|---|
| The diff looks empty or smaller than the work, or the range is unclear | [diff-scoping](reference/diff-scoping.md) |
| The change is more than a few files | [passes](playbooks/passes.md): shape, correctness, then the rest |
| Whether a finding is worth reporting | [severity](playbooks/severity.md). Style the codebase does not enforce is dropped; a departure from its own idiom is not |
| An agent wrote it, this session included | [machine-authored](reference/machine-authored.md): symbols that do not exist, values nobody derived |
| It is large, or mixes refactor and behaviour | Say that first |
| A finding spans places or an order | [visualise](playbooks/visualise.md) |
| You are not sure | Say so, with the input that worries you |
{REF}

## Always / Never

- Always: per finding, `file:line`, the input that fails, and what happens. No
  failure to show means it is a question
- Always: check each finding against the surrounding code before reporting it, and
  put the worst first
- Never: pad. Say plainly when there is nothing
- Never: send the diff off the machine without a go-ahead

## Verify with

Each finding was read in the source (evidence: `inspected`); one about runtime
behaviour is stronger run (evidence: `executed`), in a scratch copy.

## Done when

The whole change was read, findings are ordered by consequence, and what a diff
cannot show is named.
"""
B["ship"]=f"""## Owns

The change as others receive it: commits, their messages, merge order, the PR text,
release notes. It moves code between commits; it never fixes code.

## Before starting

- Read the repository's convention: `git log -30`, `CONTRIBUTING`, templates, an
  existing changelog. Follow it
- Read the whole diff, hunk by hunk. Stray files, debug lines and secrets are caught
  here

## Decide first

| Situation | How to proceed |
|---|---|
| Dividing the work | One reason to change per commit, its tests with it. A refactor and a behaviour change never share one, so a rename goes first. Where one file spans commits, write the file as it stood at each step |
| The change is too big for one PR, or things must merge in an order | [commits](playbooks/commits.md) |
| A commit does not pass its tests alone | Reorder or squash until each does |
| Writing a PR or release notes | Every line traces to the diff or a commit; a PR says why, how it was checked, and what a reviewer cannot see. More: [pr](playbooks/pr.md) |
| Rewriting history | Put a branch on the old tip first, build the new commits from the base, and compare the two trees at the end. Ask first if it was pushed. Never `git add -A` over a curated index |
| State is lost, or a command would discard uncommitted work | [recovery](reference/recovery.md). Set work aside with `git stash -u` and restore it with `git stash pop --index` (a plain `pop` drops the staging of tracked edits) |
| Something unintended is in the diff | Take it out, and say so |
| A generated file, or a lockfile | A generated file gets its own commit; a lockfile goes with its manifest |
| The base moved | Rebase or merge by convention, then run the tests again |
{REF}

## Always / Never

- Always: get permission before anything leaves the machine: push, PR, tag,
  publish. "Finish it" is not permission
- Always: say why in the message; the diff says what
- Never: `--no-verify`, a skipped hook, or skipped CI
- Never: describe what the diff does not contain, or add session URLs or tool
  attribution
- A secret that was pushed is rotated, not removed

## Verify with

Each commit was checked out and passed (evidence: `executed`), and the final tree
equals the one you started from, less what was taken out on purpose.

## Done when

Every commit stands alone, the text says what a reviewer cannot see in the diff, and
nothing left the machine without permission.
"""
B["toolbox"]=f"""## Owns

Helper scripts kept for the next agent in the host's `.agents/toolbox/`: one
executable per tool, with a header saying when to use it. Find before writing, keep
what was costly to derive, tend what is kept.

## Before starting

- Read `.agents/toolbox/INDEX.md`, and look where the repo already keeps scripts. A
  near fit is repaired in place, never forked
- The first lines of a tool are its header, in comments, and `Proves` is the
  prediction for the run that proves it. The index is built from them:

```sh
# Purpose: <the job, in a requester's words>
# Use when: <the situation that sends an agent here>
# Run: <exact command from the repo root>
# Proves: <what a good run shows>
# Side effects: <read-only, scratch or mutates> — <what it changes>
# Verified: <YYYY-MM-DD> by <what was run, against what>
```

## Decide first

| Situation | How to proceed |
|---|---|
| About to write a script | Use the one that fits. Its `Run:` line says how |
| Asked to keep a script, or one would have to be derived again | Move it to `.agents/toolbox/tools/`, executable, with pinned paths turned into arguments. The first keep adds a line to `AGENTS.md`: read the index before writing a script. A request that allows that edit is the go-ahead; otherwise ask |
| Nobody asked, and it is unclear whether a script earns its place | [keep](playbooks/keep.md) § The gate |
| Tools have gone stale | [tend](playbooks/tend.md): run each, then fix, merge or delete |
| Anything there changed | From the repo root, this skill's [toolbox](toolbox.py): `python3 <skill>/toolbox.py index && python3 <skill>/toolbox.py check`. It names what is wrong, and needs no reading first |
| It only serves this change | Do not keep it; say so |
| It checks the product's behaviour | It is a test, and lives in the suite |
| It deletes or overwrites state | `Side effects:` starts with `mutates` and says what. Prove it on a scratch target; the real one needs a go-ahead |
{REF}

## Always / Never

- Never: edit product code here. A tool that failed because the app moved is fixed;
  one that failed because the app is broken is reported
- Never: keep a secret or a person's data in a tool
- Never: edit `.agents/toolbox/INDEX.md` by hand

## Verify with

Each tool touched was run from `.agents/toolbox/tools/` and showed what `Proves:`
says (evidence: `executed`), and `toolbox.py check` exits zero. One not run is
`inspected`, and the report says why.

## Done when

The index matches the tools, each touched tool was seen working from where it lives,
and the rules point at the index.
"""
B["setup"]=f"""## Owns

The ground a host gives an agent: what it may touch, where things are, the one
command that says a change is good, and the gates that stop a wrong one.

## Before starting

- Audit first: only the layer asked for, when one file is asked for. Write only what
  is missing; the host's own commands, rules and owners stand
- The prediction here is the gate going red: before each planted break, name the
  check that will fail

## Decide first

| Situation | How to proceed |
|---|---|
| "Agent-ready", or what is lacking | [audit](playbooks/audit.md): each layer graded by something that was run |
| A layer is missing a piece | [lay](playbooks/lay.md): the order, and the proof that the gate stops a wrong change |
| Writing one of the files | [templates](reference/templates.md): every line replaced by what this host does, or deleted |
| The file exists | Merge into it and keep its rules. Where it and the code disagree, ask |
| The checks are red on the untouched tree | That is the first finding. Repairing the product is not this run's work |
| The suite is slow, or a test looks redundant | [suite-cost](reference/suite-cost.md) |
| The host has no command for a check | The script runs what exists and prints what it does not cover. A new tool is the human's call |
| A forge setting (branch protection, required checks), or names for CODEOWNERS | Ask, with the exact setting or the names history suggests |
{REF}

## Always / Never

- Always: one verify script, at the path the request or the host names (default
  `scripts/verify.sh`), and CI calls it. It exits non-zero if any check fails, runs
  the rest anyway, and names what failed
- Always: take every command, path and rule from the host, and run each as written
- Always: give the gate's own files an owner
- Never: weaken a check to get to green, restructure product code, or write a secret
- Never: leave a planted break in the tree, or plant one in a file with uncommitted
  changes

## Verify with

The verify script exits zero on the untouched tree, with `--full` too, and for each check one planted
break made it exit non-zero naming that check (evidence: `executed`). Every path and
command written was opened or run. A workflow no pull request has run is
`inspected`, and the report says so.

## Done when

The files asked for exist, the gate was seen both green and red, nothing existing was
overwritten, and what waits on the human is named.
"""
B["garden"]=f"""## Owns

The state of the tree before work starts: do the checks run and still catch
anything, do the docs match the code, what has rotted. It reports and names an owner
for each finding; it fixes nothing.

## Before starting

- Run the host's gate first, in a copy when it writes to the checkout. Not run, it is
  reported unchecked
- Scope by the work about to start; with none named, the whole tree. Record the
  commit and whether it was clean
- Asking a registry what is current sends the dependency list out: ask, or leave it
  out and say so

## Decide first

| Situation | How to proceed |
|---|---|
| Starting | [sweep](playbooks/sweep.md): the order, what blocks the start, and who takes each finding |
| What can check a category | [checks](playbooks/checks.md): a command before a reading |
| A gate exists | Read what it runs, and see it fail on a planted break in a copy. **A check that passes on anything is worse than none**: empty globs, `|| true`, skipped tests, assertions on nothing |
| The gate is red | In the area about to change: stop and lead with it. Elsewhere: record it and go on |
| Docs and config | Try each command, path, option and default they state against the code |
| Asked to fix something | Not a pass. Name the skill that owns it |
| It rests on judgement | It is a question for the human, or it is dropped |
{REF}

## Always / Never

- Always: per finding, one owner and the command or `file:line` it rests on
- Always: keep what blocks the start apart from what is only recorded
- Never: edit, install, upgrade or regenerate in the tree
- Never: pass on raw tool output, or run what changes state outside the checkout

## Verify with

Each finding carries the command that showed it (evidence: `executed`) or the
`file:line` it was read at (`inspected`), and `git status` is the same after as
before.

## Done when

The gate's real state is known, each category was run or is reported unchecked, and
every finding is on one of two lists: blocks the start, or recorded.
"""
def main(root):
    for k,b in B.items():
        p=pathlib.Path(root)/f"skills/coding-{k}/SKILL.md"; s=p.read_text(); head=s[:s.index("<!-- coding:contract -->")]
        p.write_text(head+"<!-- coding:contract -->\n\n"+b)
main(sys.argv[1])
