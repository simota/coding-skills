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
- Size it before the first write. `T0`: one skill owns it, reversible, under
  three files, acceptance in one sentence: act and report in a sentence or
  two, the evidence still required. Otherwise settle the brief first (`T1`), or route it
  when two or more skills own parts of it (`T2`) (`_coding/SIZING.md`)
- Ask before executing only when the deliverable's shape or its acceptance is
  not determined, a word carries no achievement condition ("improve", "clean
  up"), a term has two meanings, or the work is expensive to undo: one question,
  with the default taken if nobody answers. Reading to find out is not executing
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
- Always: verify each commit stands alone: it builds, passes, and makes sense read
  by itself in six months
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

- **`DONE` here**: history shaped, each commit green, description written,
  nothing pushed without permission
- A `TODO`, `FIXME`, `#TODO(agent):` or hedge in the diff stops the ship: it goes
  back to the skill that wrote it, and the residual it carried goes in `open`.
  Ship writes no note into the diff it ships: its residuals go in `open` and the PR
- **State what a reviewer needs to know that the diff does not show**: the
  migration ordering, the flag that must be set, the deploy that must go first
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

Every commit stands alone and is green, the messages say why, the description
tells a reviewer what they cannot see in the diff, nothing left the machine
without permission, and the residuals are visible to whoever picks this up next.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
