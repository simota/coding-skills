---
name: coding-plan
description: "Load before code exists to decide its shape or weigh up designs: interfaces and signatures, the data model, error and state design, build order, the trade-off between options. Load it first."
allowed-tools: Read, Grep, Glob, Bash, Write
---

## Before starting

- **A plan is only worth writing when the shape is not uniquely determined.**
  If one obvious approach exists and the acceptance fits in a sentence, this
  skill is overhead: hand straight to `coding-implement`

- **Open the dialogue on what reading leaves undetermined**: the shape, the
  acceptance, a fixed constraint (`_coding/SIZING.md`). With none, plan without asking

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §3 subtraction over addition: the option
  that removes something beats the one that adds a flag to guard it

| Situation | How to proceed |
|---|---|
| The design centres on an interface others will call | [interfaces](playbooks/interfaces.md) |
| The design moves between states and the order of steps matters (a flow, a protocol, a lease) | [states](playbooks/states.md): model it, check every reachable state against its rules, chart the shortest path to each break |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Never: write implementation code. A signature or a schema sketch is the plan;
  a working function is `coding-implement`'s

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

- **The plan is scaffolding and says so**: each step names what is deleted from
  it once built, and the file is deleted when the last step lands. The decision
  and its reason move into the commit that builds it; the shape is the code's,
  because the codebase is the only documentation (`_coding/CONTRACT.md`)
