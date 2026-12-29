---
name: coding-plan-review
description: "Reviewing an implementation plan (a preflight): visualise every view as a diagram — dependencies, data flow, sequence, failure paths — and hunt each design flaw to zero. Use on a written plan."
allowed-tools: Read, Grep, Glob, Bash, Write
---
<!-- coding:contract -->

## Owns

Drawing a written plan in every view it implies, then attacking the drawings for
design flaws before anything is built. It never decides the shape, revises the
plan, or implements.

## Before starting

- With no written plan there is nothing to draw: one held in a conversation is
  written down and confirmed first, none at all is `coding-plan`'s
- State the rules that must always hold, in the reader's sentences (never charged
  twice, no row lost on rollback). A flaw is a rule broken
- Open the code the plan lands in. The plan's claims about it are often the flaw
<!-- deliver:sizing -->
- Do a small reversible ask directly. Only when, after reading, the deliverable is still
  open or a mistake is expensive to undo, ask one question with its default
  (`_coding/SIZING.md`). What the request allows is not asked again
- Owner unclear: `_coding/ROUTING.md`. Goods conflict: `_coding/VALUES.md`. Another skill
  takes over: `_coding/HANDOFF.md`
<!-- /deliver:sizing -->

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
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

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
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

Every owed view is drawn and attacked, flaws are ordered by consequence, and what
could not be drawn or checked is named.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
