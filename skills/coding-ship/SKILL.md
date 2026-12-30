---
name: coding-ship
description: "Load before any commit, rebase, squash or PR: commit granularity, history shape, merge order, splitting an oversized pull request, PR text, changelog, release notes. Load it first, before git runs."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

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
- **Read the repository's existing convention**: `git log --oneline -30`, the
  most recent merged PRs, `CONTRIBUTING`, and any commit template. Follow it,
  including where you would have chosen differently
- **Read the whole diff yourself**, hunk by hunk, before writing anything about
  it. Almost every stray debug line and unintended file is caught here
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape over the better shape:
  the repo's convention wins over the one you would have picked

| Situation | How to proceed |
|---|---|
| Deciding how to divide the work | [commits](playbooks/commits.md): one reason to change per commit |
| The change is large or mixed | [commits](playbooks/commits.md) § Splitting an oversized change. A refactor and a behaviour change never share a commit |
| Writing the PR or the release notes | [pr](playbooks/pr.md) |
| A commit does not build or test green on its own | It is not a commit. Reorder or squash until each one stands alone |
| The diff contains something you did not intend | Remove it before anything else. Do not explain it in the description |
| Tempted to rewrite pushed history, or to run any command that discards state | [recovery](reference/recovery.md). Ask first, and make the state recoverable before it: a commit on a scratch branch, or `git stash -u` restored with `git stash pop --index` (a plain `pop` drops the staging of tracked edits). Never `git add -A` over a curated index. Committed work is almost always recoverable; uncommitted work usually is not |
| A generated file is in the diff | Separate commit, and say why it changed |
| A lockfile is in the diff | Same commit as the manifest change that caused it. Split apart, neither commit installs cleanly, and "every commit builds" is already broken |
| The branch conflicts with the base | Rebase or merge per the repo's convention, then re-run the tests. A clean merge is not a passing build |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: get permission before anything that leaves the machine (push,
  force-push, opening or merging a PR, tagging, publishing, deploying). Being
  asked to "finish the work" is not permission to push it
- Always: state in the message why, not what. The diff already says what
- Always: check the diff for secrets, credentials, tokens, `.env` files, internal
  hostnames, and personal data before any push. **A secret pushed is a secret
  rotated**, not a secret removed
- Never: `--no-verify`, or disable a hook, or skip CI to get something landed.
  The hook is the mechanism; bypassing it is deciding it does not apply
- Never: fix code here. A defect found while shipping goes back to
  `coding-debug` or `coding-implement`, and shipping waits
- Never: write a message describing intent the diff does not contain
- Never: include session URLs, agent metadata, or tool attribution in commit
  messages, PR bodies, or docs

## Verify with

The history is proved by running against it: each commit checked out builds and
passes (evidence: `executed`), and the diff was read hunk by hunk (evidence:
`inspected`, with the reason where nothing could be run).

- **State what a reviewer needs to know that the diff does not show**: the
  migration ordering, the flag that must be set, the deploy that must go first
<!-- deliver:report -->
- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

Every commit stands alone and is green, the messages say why, the description
tells a reviewer what they cannot see in the diff, nothing left the machine
without permission, and the residuals are visible to whoever picks this up next.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
