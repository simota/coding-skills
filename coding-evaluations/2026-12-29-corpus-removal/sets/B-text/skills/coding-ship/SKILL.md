---
name: coding-ship
description: "Load before any commit, rebase, squash or PR: commit granularity, history shape, merge order, splitting an oversized pull request, PR text, changelog, release notes. Load it first, before git runs."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

## Owns

The shape of the change as other people receive it: how it is divided into
commits, what those commits say, the order things merge in, and what the PR
or release notes tell a reader; the commits are the changelog, and a file only where the host already keeps one. It moves code between commits and
branches; it does not fix code to make a commit tidy.

## Before starting

- **Confirm the work is actually done**, from the incoming handoff. With none,
  scan the diff for residual notes and hedges and run the full suite: the required CI check, or
  `verify.sh --full` where there is none. Tests green, sweep
  balanced, no `UNVERIFIED` residual. Shipping is not the place to discover an unrun file

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape over the better shape:
  the repo's convention wins over the one you would have picked

| Situation | How to proceed |
|---|---|
| Tempted to rewrite pushed history, or to run any command that discards state | [recovery](reference/recovery.md). Ask first, and make the state recoverable before it: a commit on a scratch branch, or `git stash -u` restored with `git stash pop --index` (a plain `pop` drops the staging of tracked edits). Never `git add -A` over a curated index. Committed work is almost always recoverable; uncommitted work usually is not |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Never: fix code here. A defect found while shipping goes back to
  `coding-debug` or `coding-implement`, and shipping waits

- Never: include session URLs, agent metadata, or tool attribution in commit
  messages, PR bodies, or docs

## Verify with

The history is proved by running against it: each commit checked out builds and
passes (evidence: `executed`), and the diff was read hunk by hunk (evidence:
`inspected`, with the reason where nothing could be run).
