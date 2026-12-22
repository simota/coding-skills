---
name: coding-plan
description: "Load before code exists to decide its shape or weigh up designs: interfaces and signatures, the data model, error and state design, build order, the trade-off between options. Load it first."
allowed-tools: Read, Grep, Glob, Bash, Write
---
<!-- coding:contract -->

## Owns

Choosing what shape the code takes before any is written: the interfaces
and their contracts, the model for state and data, which failures are
represented and which are not, what gets built in what order, and which of
several viable approaches to take and why. It produces a decision with its
reasoning, and at most a written plan. It does not implement.

## Before starting

- **A plan is only worth writing when the shape is not uniquely determined.**
  If one obvious approach exists and the acceptance fits in a sentence, this
  skill is overhead: hand straight to `coding-implement`
- **Read the neighbours first.** How this codebase already models similar things
  outranks how it should be modelled. Planning without reading produces a design
  the codebase rejects
- **Name the constraints that are actually fixed**: existing data, a deployed
  client, a deadline, a dependency that cannot change. A plan that ignores one
  of these is fiction
- **Open the dialogue on what reading leaves undetermined**: the shape, the
  acceptance, a fixed constraint (`_coding/SIZING.md`). With none, plan without asking
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §3 subtraction over addition: the option
  that removes something beats the one that adds a flag to guard it

| Situation | How to proceed |
|---|---|
| The codebase already solves something similar | Follow that shape. A second idiom costs every future reader, forever |
| Two or more approaches are viable | [options](playbooks/options.md): name them, price them, recommend one |
| The design centres on an interface others will call | [interfaces](playbooks/interfaces.md) |
| The design moves between states and the order of steps matters (a flow, a protocol, a lease) | [states](playbooks/states.md): model it, check every reachable state against its rules, chart the shortest path to each break |
| It touches persisted data or a public format | Plan the migration and the rollback before the feature. Data outlives code |
| The work is large or has an unclear middle | [sequencing](playbooks/sequencing.md): get a thin end-to-end path first |
| A requirement is ambiguous | Ask. One question now is cheaper than a plan built on a guess |
| You are tempted to design for a future caller | There is one caller. Design for it; add the seam when the second arrives |
| The plan is growing past a page | It is two pieces of work. Split it and say where the seam is |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: state what the plan excludes as explicitly as what it includes
- Always: give each option a cost in the terms that matter here: files touched,
  reversibility, who has to know about it, what it forecloses
- Always: name the one assumption that, if wrong, invalidates the plan, and say
  how to check it cheaply before building
- Always: make a recommendation. A survey of options with no recommendation
  hands the work back rather than doing it
- Never: write implementation code. A signature or a schema sketch is the plan;
  a working function is `coding-implement`'s
- Never: plan around a fact that could have been looked up. Read the file
- Never: copy into the plan what the code already says. Cite it by `file:line`;
  the plan holds only what no code says yet: the decision, its reason, the
  options rejected

## Verify with

A plan is checked against the code it will live in, not against itself: every
claim about existing behaviour is anchored to `file:line` (evidence:
`inspected`), and any load-bearing assumption is proved by running something
(evidence: `executed`) or is declared unproved.

- This skill holds `Write` but not `Edit`, so a residual inside an existing file
  goes in the handoff's `open` only, never as an in-place edit or a note in the plan
- **The report carries what is next at every tier, not only `T2`**: the first
  buildable step. The plan goes where the repo keeps design docs; with none,
  ask (default `docs/plans/<slug>.md`)
- **The plan names its own falsification.** "This is wrong if X" is what makes
  a plan checkable rather than persuasive
- **The plan is scaffolding and says so**: each step names what is deleted from
  it once built, and the file is deleted when the last step lands. The decision
  and its reason move into the commit that builds it; the shape is the code's,
  because the codebase is the only documentation (`_coding/CONTRACT.md`)
<!-- deliver:report -->
- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

One approach is chosen, its cost and what it forecloses are stated, the
rejected options and the reason are recorded, the exclusions are explicit, and
the first buildable step is small enough to start immediately.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
