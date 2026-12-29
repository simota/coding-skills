---
name: coding-implement
description: "Load before writing any code: a feature, an endpoint, a screen, business logic, a CLI, an integration, a dependency upgrade, performance work. Load it first, before reading or running anything."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Before starting

- **A defect in code that already ran is `coding-debug`'s**, even when the cause
  looks obvious (`registry/capabilities.yaml`). In code this run is writing, a
  defect whose cause does not fit in one sentence is a stop too. Hand it to
  `coding-debug` with the reproduction: implementing against a guessed cause
  produces a second bug on top of the first

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4, the existing shape over the better shape,
  with its carve-out: a precedent that is unsafe or wrong is not copied

| Situation | How to proceed |
|---|---|
| The code meets something you do not control: network, filesystem, another service, user input | [boundaries](playbooks/boundaries.md) |
| The change draws something a person sees: a screen, a component, a chart, an email | [screens](playbooks/screens.md) |
| The point is speed, memory or throughput, or a measured number will be reported | [performance](playbooks/performance.md) |
| Nothing runs end to end yet, progress feels fast and unverifiable, or a diff is about to be handed off | [traps](playbooks/traps.md) |
| The change would also tidy something nearby | Do not. Behaviour change and cleanup in one diff is unreviewable. Mark it and hand it to `coding-refactor` |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Verify with

Confirm by running it: the test, the build, the request, the program (evidence:
`executed`). Reading the diff back is `inspected` and supports completion only
where nothing can be run, with the reason stated.
