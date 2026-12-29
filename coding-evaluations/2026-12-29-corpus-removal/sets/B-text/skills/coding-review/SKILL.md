---
name: coding-review
description: "Load before judging any change, a security question included: review of a diff for defects, correctness, boundaries, security, more code than the problem needs. Report-only. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---

## Before starting

- **Get all of the actual diff, not a description of it.** Every
  command here succeeds on a partial change set and prints no warning, so an
  incomplete review looks exactly like a clean one
  ([diff-scoping](reference/diff-scoping.md)). Reviewing a summary reviews the
  summary

- **Here `T0`** is a three-line diff answered in a line, not a report with headings

- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape: a departure from
  the codebase's idiom is a finding, and a departure from yours is not

| Situation | How to proceed |
|---|---|
| Starting a review of any size | [passes](playbooks/passes.md). The passes are the coverage owed: shape first, then correctness, then the rest |
| Deciding whether a finding is worth reporting | [severity](playbooks/severity.md) |
| An agent wrote the diff, this session included | machine-authored. Fluent code fails at the level of fact: a symbol that does not exist, a value nobody derived |
| The diff looks empty, or smaller than the work described | [diff-scoping](reference/diff-scoping.md). Untracked files appear in no diff, and a repo with no commits has no `HEAD` to diff against |
| The diff is large and structural, or mixes a refactor with a behaviour change | Say that first. Line-level findings are wasted on both sides while the shape is wrong, and a behaviour change is unreviewable inside refactor noise |

## Always / Never

- Never: pad. A list of twelve findings where two matter buries the two

## Verify with

Every finding is checked against the source before it is reported (evidence:
`inspected`), and a finding claiming runtime behaviour is stronger when the case
was actually run (evidence: `executed`).

- This skill holds no `Edit`/`Write`: every residual goes in the handoff's `open`
  with its own class and the `file:line` it concerns, never as a write. A problem outside this change is `OUT-OF-SCOPE`
