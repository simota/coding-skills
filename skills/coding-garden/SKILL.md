---
name: coding-garden
description: "Garden pass on a repo before work starts, or when resuming or inheriting one: tree health, red tests, silent checks, doc drift, stale dependencies, over-implementation. Report-only, routed."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

The state of the tree as it stands, read before new work goes on top of it:
whether the checks still run and still cover what they claim to, whether the
docs still say what the code does, whether the architecture still keeps its
declared rules, and what has grown that nothing needs: dead code, duplicates,
comments excusing the code, dependencies left behind. It reports and routes.
Every finding names the skill that takes it, and finding something wrong never
authorises fixing it here. Ownership of adjacent work is defined in
`registry/capabilities.yaml`.

## Before starting

- **Read the host's gate, then run it first**: its result decides the pass. A
  step writing in the checkout runs in a copy; one changing state outside it or
  fetching from the network runs only on a go-ahead. Unrun, it is reported unchecked
- **Record the tree that was read**: the commit, and whether the status was
  clean. A finding about uncommitted edits is a finding about someone's work in
  progress, and it is reported as that
- **Scope by the work about to start**, not by the whole repository. Scope sets
  where the pass runs, never its tier: a pass that routes findings is `T1`, and
  `T0` is only the gate run, asked for alone. No work named: the area is the tree
- **Nothing leaves the machine without a go-ahead.** Asking a package registry
  what is current sends the dependency list. Ask before the pass; without a
  yes, dependencies go in the brief's `excludes` and the report names them
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under
  three files, acceptance in one sentence: act and report in a sentence or
  two, the evidence still required. Otherwise settle the brief first (`T1`), or route it
  when two or more skills own parts of it (`T2`) (`_coding/SIZING.md`)
- Ask before executing only when the deliverable's shape or its acceptance is
  not determined, a word carries no achievement condition ("improve", "clean
  up"), a term has two meanings, or the work is expensive to undo: one question,
  with the default taken if nobody answers. Reading to find out is not executing
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a finding a command
  produced outranks one a reading produced, and a category with no command is
  reported as unchecked, never filled in by impression

| Situation | How to proceed |
|---|---|
| Starting a pass | [sweep](playbooks/sweep.md): the order, what blocks the start and what is only recorded, and which skill takes each finding |
| Deciding what can check a category mechanically | [checks](playbooks/checks.md): structure first, then a declared rule a tool enforces, then a reading, which proves least |
| The gate is red on the untouched tree | Read which check failed. It fails in the area about to change: stop the pass, and that is the report's first line, routed to `coding-debug`. It is absent or cannot run (no script, a tool not installed): stop, routed to `coding-setup`. It fails only elsewhere: record that with its area and run the remaining steps |
| A check exists and passes on anything | A silent gate is worse than a missing one. It goes on the blocking list for `coding-setup`, and the pass goes on |
| Asked to fix, remove or set something up | Not a pass. Name the owner from [sweep](playbooks/sweep.md) and hand the ask on without running one |
| The host has no tool for a category | Report it unchecked, with the kind of tool that would check it. Adopting one adds a dependency, so it goes to `coding-setup` and the human decides |
| The same kind of finding was fixed before | Search the history for the earlier fix. A second occurrence is also sent to be closed for good: [sweep](playbooks/sweep.md) § The second sighting says by whom |
| A finding rests on judgement: an abstraction nothing needs, prose that reads out of date | `inspected` at best. It goes in as a Question for the human, who decides whether it is work, or it is dropped |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: one finding, one owner. The routing table in
  [sweep](playbooks/sweep.md) names it; a finding with two owners is two findings
- Always: give each finding the command that produced it and the output or
  `file:line` it rests on, so its owner starts from evidence, not a description
- Always: keep what blocks the start apart from what is only recorded. An
  outdated dependency is a line on a list; blocking on it is a start that never comes
- Always: order the blocking fixes before the new work, one commit each and
  never inside its diff. A cleanup inside a feature is unreviewable
- Never: edit, install, upgrade, format, or regenerate in the tree. A generator
  run to detect drift writes files: run it in a `cp -R` copy outside the
  checkout (never a worktree), or report the category unchecked
- Never: pass a tool's raw output on as findings. Each line is read, deduplicated
  and graded: a thousand warnings of one kind are one finding about the threshold
- Never: run a host command that changes state outside the checkout (a
  database, a service, an account) without a go-ahead for this pass

## Verify with

A finding is proved by its owner being able to reproduce it: each carries the
command that produced it (evidence: `executed`) or the `file:line` it was read
at (`inspected`, with why nothing could be run).

- Findings travel in `done` with list, owner and evidence, never as `BLOCKED`,
  and `next` is none; `open` holds residuals at the `file:line` each concerns
- **`DONE` here**: the gate's state is known, every category in scope was run or
  is a finding saying why it could not be, and every finding has one owner. A
  pass stopped at the gate is `PARTIAL`, each step not run `DEFERRED` until the gate runs green
- Writing nothing, the sweep reads `0 changed / 0 evidenced`, and `git status`
  and a hash of `git diff` read back after the pass match those taken before it
<!-- deliver:report -->
- Grade every claim: `executed` (it was run) supports completion;
  `inspected` (read back) only where nothing could be run and the entry says
  why; `asserted` never does. The unit is the file written to: each carries
  a grade or sits in the residuals as `UNVERIFIED`, and a file in neither is how
  an unverified change leaves
- `status`: `DONE` (every criterion met, every file evidenced, where code
  changed the full suite green or delegated to a required CI check, zero `UNVERIFIED`,
  `BLOCKED` or `DEFERRED` residuals) / `PARTIAL` / `BLOCKED` (say what was tried)
- Every residual is `BLOCKED` / `OUT-OF-SCOPE` / `DEFERRED` / `UNVERIFIED`, in the
  handoff's `open` (a `T0`: in its report) only, never a `TODO` or `fix later` note in the tree.
  What this run writes holds no page saying what the code says: a built plan, its sheet, a
  restated behaviour is deleted, the why goes in the commit. Never omit the sweep: no note
  or hedge ("probably", "for now", 「暫定」) in this run's diff, files written against files
  evidenced (`swept, 0 notes; 7 changed / 7 evidenced`); else not `DONE` (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The gate's state on the untouched tree is known, each category in scope has
been run or reported unchecked with its reason, and every finding sits on one
of two lists, blocks the start or recorded, with the skill that takes it.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
