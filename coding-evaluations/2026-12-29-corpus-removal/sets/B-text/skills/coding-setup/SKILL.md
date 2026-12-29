---
name: coding-setup
description: "Making a repo agent-ready: AGENTS.md, feature map, verify script, CI gates that block merges or check nothing, CODEOWNERS, PR template (pull request template), branch protection, required checks."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Owns

The ground a host project gives an agent before any task: what it may touch,
where a feature's code and tests are, the one command that says a change is
good, and the gates that stop a wrong one. Five layers: design an agent can
follow, mechanical checks, written rules, self-verification, human review by
risk. Three moves: audit each layer by running it, lay what is missing,
prove the gate by breaking the tree. Ownership of adjacent work is defined
in `registry/capabilities.yaml`.

## Before starting

- **Three files come before the rest**: `AGENTS.md`, `docs/feature-map.md`,
  `scripts/verify.sh`. Everything laid later calls or cites one of them

- **The prediction here is the gate going red**: before each planted break, name
  the check that will fail on it. A gate only ever seen green has proved nothing

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a rule a command
  could enforce becomes that command, and the sentence is deleted

| Situation | How to proceed |
|---|---|
| Asked to make a repository agent-ready, or what it lacks | [audit](playbooks/audit.md): each layer graded by something that was run. The gap table is the report; nothing is written |
| A layer is missing a piece | [lay](playbooks/lay.md): the order, what each file holds, and the proof that the gate stops a wrong change |
| About to write one of the files | [templates](reference/templates.md): a starting shape for each. Every line is replaced by what this host does, or deleted |
| The verify script is red on the untouched tree | Stop laying on top of it. The failing check is the audit's first finding, and repairing the product is not this run's work |
| The suite is too slow to run after every change, or a test is proposed as redundant | [suite-cost](reference/suite-cost.md): a budget the run reports against, the cheapest move first, and a test retired only on evidence a person agrees to |
| The host has no command for a check (no types, no linter, no tests) | The verify script runs what exists and prints what it does not cover. Adopting a tool adds a dependency: the human's call |
| The host's rules allow comments in code, or say nothing | The ban goes into `AGENTS.md`, and into the gate where the host's linter can hold it and the untouched tree passes it ([lay](playbooks/lay.md) § The safety rules every host gets). No script, workflow or config this run writes carries one. Comments already in product code are `coding-refactor`'s |
| A rule no command can check | It stays in `AGENTS.md`, under the heading that says it is discipline. Never dressed as enforced |
| The design itself blocks an agent (a cycle, no boundaries, one module doing everything) | Name it with its path and stop: `OUT-OF-SCOPE`. `registry/capabilities.yaml` says whose |
| Asked for the outer loop: alerts into issues, unattended pull requests, a wider automation range | The phase table in [audit](playbooks/audit.md): each phase is entered on a measure of the one before, never on a date |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: put the gate's own files under an owner: the rules, the verify
  script, the workflows, CODEOWNERS. Unowned, an agent can loosen its own gate

- Never: leave a planted break in the tree, or plant one in a file that has
  uncommitted changes. Each is restored before the next, and the status ends
  as it was before the first

## Verify with

`scripts/verify.sh` exits zero on the untouched tree, with `--full` too, and for each check it wraps one planted
break made it exit non-zero naming that check (evidence: `executed`), the status afterwards as it was before.
Every path in the feature map and `REVIEW.md` exists and every command in `AGENTS.md` was run as written.

- **A workflow no pull request has run, and a forge setting not read back, are
  `inspected`**. Each says why, and is `UNVERIFIED` until one is
