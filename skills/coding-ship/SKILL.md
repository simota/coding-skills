---
name: coding-ship
description: "Load before any commit, rebase, squash or PR: commit granularity, history shape, merge order, splitting an oversized pull request, PR text, changelog, release notes. Load it first, before git runs."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The change as others receive it: commits, their messages, merge order, the PR text,
release notes. It moves code between commits; it never fixes code.

## Before starting

- Read the repository's convention: `git log -30`, `CONTRIBUTING`, templates, an
  existing changelog. Follow it
- Read the whole diff, hunk by hunk. Stray files, debug lines and secrets are caught
  here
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
| Dividing the work | One reason to change per commit, its tests with it. A refactor and a behaviour change never share one, so a rename goes first. Where one file spans commits, write the file as it stood at each step |
| The change is too big for one PR, or things must merge in an order | [commits](playbooks/commits.md) |
| A commit does not pass its tests alone | Reorder or squash until each does |
| Writing a PR or release notes | Every line traces to the diff or a commit; a PR says why, how it was checked, and what a reviewer cannot see. More: [pr](playbooks/pr.md) |
| Rewriting history | Put a branch on the old tip first, build the new commits from the base, and compare the two trees at the end. Ask first if it was pushed. Never `git add -A` over a curated index |
| State is lost, or a command would discard uncommitted work | [recovery](reference/recovery.md). Set work aside with `git stash -u` and restore it with `git stash pop --index` (a plain `pop` drops the staging of tracked edits) |
| Something unintended is in the diff | Take it out, and say so |
| A generated file, or a lockfile | A generated file gets its own commit; a lockfile goes with its manifest |
| The base moved | Rebase or merge by convention, then run the tests again |
| A claim is expensive to get wrong, and the human lets the code it cites leave the machine | [refute](refute.py) (`--help`) asks the other engines to break it |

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
<!-- deliver:report -->
- Files written: end the last test command with `; python3 <this skill's directory>/sweep.py
  --base <starting commit> --not-mine <paths dirty at the start> --evidenced <paths the
  tests reached>`, and fix what it lists
- It is done when every criterion was seen to hold and, where code changed, the full suite
  or the required CI check is green. Else say what is missing (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

Every commit stands alone, the text says what a reviewer cannot see in the diff, and
nothing left the machine without permission.
<!-- deliver:surface -->
- Report in the reader's language and words: the result, what was checked, what they must
  decide. Grades, tiers, status words, the sweep and skill names stay out (`_coding/REPORT.md`)
<!-- /deliver:surface -->
