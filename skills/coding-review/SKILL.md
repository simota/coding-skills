---
name: coding-review
description: "Load before judging any change, a security question included: review of a diff for defects, correctness, boundaries, security, more code than the problem needs. Report-only. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

Judging a change that exists: correct, complete at its boundaries, no larger than
the problem, readable later. It reports and never edits.

## Before starting

- **Get the whole change**: committed, staged, unstaged and untracked. An untracked
  file is in no diff, and every command succeeds on a partial one
- Know what it is meant to do, and read its callers and neighbours. Half of what
  matters is outside the hunk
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
| The diff looks empty or smaller than the work, or the range is unclear | [diff-scoping](reference/diff-scoping.md) |
| The change is more than a few files | [passes](playbooks/passes.md): shape, correctness, then the rest |
| Whether a finding is worth reporting | [severity](playbooks/severity.md). Style the codebase does not enforce is dropped; a departure from its own idiom is not |
| An agent wrote it, this session included | [machine-authored](reference/machine-authored.md): symbols that do not exist, values nobody derived |
| It is large, or mixes refactor and behaviour | Say that first |
| A finding spans places or an order | [visualise](playbooks/visualise.md) |
| You are not sure | Say so, with the input that worries you |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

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
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The whole change was read, findings are ordered by consequence, and what a diff
cannot show is named.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
