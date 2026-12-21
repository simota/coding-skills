---
name: coding-setup
description: "Making a repo agent-ready: AGENTS.md, feature map, verify script, CI gates that block merges or check nothing, CODEOWNERS, PR template (pull request template), branch protection, required checks."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The ground a host project gives an agent before any task: what it may touch,
where a feature's code and tests are, the one command that says a change is
good, and the gates that stop a wrong one. Five layers: design an agent can
follow, mechanical checks, written rules, self-verification, human review by
risk. Three moves: audit each layer by running it, lay what is missing,
prove the gate by breaking the tree. Ownership of adjacent work is defined
in `registry/capabilities.yaml`.

## Before starting

- **Audit first**: every layer for a setup, only the layer touched for one
  file. The host already has commands, rules and owners, and setup writes only
  what is missing: a second lint config is worse than the gap it filled
- **Three files come before the rest**: `AGENTS.md`, `docs/feature-map.md`,
  `scripts/verify.sh`. Everything laid later calls or cites one of them
- **The prediction here is the gate going red**: before each planted break, name
  the check that will fail on it. A gate only ever seen green has proved nothing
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
<!-- deliver:predict -->
- Before running a check, write what it will show (a named test, an exit code,
  a value at a path); after it, `hit`, `miss` or `void`. Two misses in a row in
  one area: stop editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a rule a command
  could enforce becomes that command, and the sentence is deleted

| Situation | How to proceed |
|---|---|
| Asked to make a repository agent-ready, or what it lacks | [audit](playbooks/audit.md): each layer graded by something that was run. The gap table is the report; nothing is written |
| A layer is missing a piece | [lay](playbooks/lay.md): the order, what each file holds, and the proof that the gate stops a wrong change |
| About to write one of the files | [templates](reference/templates.md): a starting shape for each. Every line is replaced by what this host does, or deleted |
| The file already exists | Merge into it and keep its rules; never replace it. Where it and the code disagree, that is a question for the human |
| The verify script is red on the untouched tree | Stop laying on top of it. The failing check is the audit's first finding, and repairing the product is not this run's work |
| The suite is too slow to run after every change, or a test is proposed as redundant | [suite-cost](reference/suite-cost.md): a budget the run reports against, the cheapest move first, and a test retired only on evidence a person agrees to |
| The host has no command for a check (no types, no linter, no tests) | The verify script runs what exists and prints what it does not cover. Adopting a tool adds a dependency: the human's call |
| The host's rules allow comments in code, or say nothing | The ban goes into `AGENTS.md`, and into the gate where the host's linter can hold it and the untouched tree passes it ([lay](playbooks/lay.md) § The safety rules every host gets). No script, workflow or config this run writes carries one. Comments already in product code are `coding-refactor`'s |
| A rule no command can check | It stays in `AGENTS.md`, under the heading that says it is discipline. Never dressed as enforced |
| A setting on the forge: branch protection, required checks, a merge queue | Ask first, every time, with the exact setting written out. It changes who can merge, and it is not in the tree to be reviewed |
| CODEOWNERS needs names | Propose them from history; the human confirms each one. A guessed owner is a gate that asks the wrong person |
| The design itself blocks an agent (a cycle, no boundaries, one module doing everything) | Name it with its path and stop: `OUT-OF-SCOPE`. `registry/capabilities.yaml` says whose |
| Asked for the outer loop: alerts into issues, unattended pull requests, a wider automation range | The phase table in [audit](playbooks/audit.md): each phase is entered on a measure of the one before, never on a date |
| A claim about the gate would be expensive to get wrong | [refute](refute.py). Ask first: it sends the claim and the file it cites to the other engines. Run this skill's `refute.py` with `--running <engine>` (claude, codex or agy) and the path to a JSON file listing `{id, claim, evidence?, where?}`; a non-zero exit means at least one claim went unchecked, or the input or `--running` was refused (stderr says which). Read each verdict. `STANDS` is n engines finding nothing, never proof |

## Always / Never

- Always: make CI call `scripts/verify.sh`, never restate it. Two lists of
  checks drift, and an agent passes the one CI does not run
- Always: take every command, path and rule from the host (its manifest, its
  CI, its history). A template line that survives unedited is a claim nobody made
- Always: make a failing check say which check failed and where its output is.
  An agent repairs what it can read
- Always: put the gate's own files under an owner: the rules, the verify
  script, the workflows, CODEOWNERS. Unowned, an agent can loosen its own gate
- Always: keep `AGENTS.md` to what changes an agent's next action, and point at
  code where a description would be a second copy that goes stale
- Never: weaken a check to get the gate green (a skipped test, a disabled
  rule, a lowered threshold). A red gate on first run is a finding, reported
- Never: restructure product code or write its tests in a setup run
- Never: run a host command that changes state outside the checkout (a
  database, a service, an account) before reading it and getting a go-ahead
- Never: leave a planted break in the tree, or plant one in a file that has
  uncommitted changes. Each is restored before the next, and the status ends
  as it was before the first
- Never: write a secret into a rule, a script or a workflow, or tell an agent
  where one is kept

## Verify with

`scripts/verify.sh` exits zero on the untouched tree, with `--full` too, and for each check it wraps one planted
break made it exit non-zero naming that check (evidence: `executed`), the status afterwards as it was before.
Every path in the feature map and `REVIEW.md` exists and every command in `AGENTS.md` was run as written.

- **A workflow no pull request has run, and a forge setting not read back, are
  `inspected`**. Each says why, and is `UNVERIFIED` until one is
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

Every layer in the brief has its files, the gate has been seen both green and
red, nothing existing was overwritten, and the report names each gap left open
and each setting waiting on the human.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
