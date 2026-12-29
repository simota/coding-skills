# Diff Scoping — Reviewing All of the Change

## Before judging, establish two things

Both belong in the report. A finding is `inspected` evidence; a finding
demonstrated by running the case is `executed` and worth far more. When neither
is possible, the finding is `asserted` and goes in only as a `Question`, never
with a defect's label.

## What each command actually shows

**A repository with no commits has no `HEAD` to diff against.** `git diff HEAD`
fails outright, and a review that reports "no changes" there has reviewed
nothing. Read staged files with `git diff --staged` (it compares against the
empty tree) and untracked ones from `git status --porcelain`. Check
`git rev-parse HEAD` before trusting an empty diff.

## Branch review: the dot count changes per command

| Intent | Command |
|---|---|
| The branch's own changes | `git diff <base>...HEAD`, **three** dots |

Three-dot `diff` means *merge-base against HEAD*. Two-dot `diff` compares the
two tips, so everything the base branch gained since the fork appears as the
branch deleting it. On a fixture where `main` advanced after the fork:

```
$ git diff --stat main..feat    -> 2 insertions(+), 3 deletions(-)   # wrong
$ git diff --stat main...feat   -> 1 insertion(+)                    # the change
```

For `log` the inversion runs the other way: `log A...B` is the symmetric
difference and includes the base's commits too. Fix the base explicitly with
`git merge-base main HEAD` when the branch has been merged into repeatedly.

The dot table is stated in both coding-explore's history reference and coding-review's
diff-scoping reference, because a skill cannot read another skill's directory
once installed. `make figures` re-runs both pages' printed counts against git, so the figures
cannot drift apart; the prose around them is not checked. Re-read the other page when editing this one.

## Scope decisions worth making deliberately

| Situation | What to do |
|---|---|
| A lockfile or generated file is present | Confirm it matches its source of truth. Do not read it line by line. Do check that no `resolved` URL or integrity hash changed for a version that did not: that is where lockfile injection hides |
