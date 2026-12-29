# Recovery — What Git Can Undo, and What Nothing Can

Verified: 2026-10-09 — every row except `git checkout <sha>` and `rm -rf` was produced by performing
the operation in a fixture repository and attempting the recovery. `make figures` re-runs, on every
commit and against the git actually installed: `reset --hard` and the reflog, `gc --prune=now`
leaving fresh reflog entries alone, `restore .`, the staged blob found by `fsck`, `stash` leaving untracked
files, `checkout -f` with and without a target branch, `switch --discard-changes` stopping at an
untracked file, and `branch -D` taking its own reflog. A
release that changed one of those fails the build; the other rows have no automated check.

## The matrix

| Operation | What it discards | Recoverable? | How |
|---|---|---|---|
| `git branch -D <name>` | the branch pointer **and its own reflog** | **yes** | the sha `branch -D` prints ("was <sha>"), or HEAD's reflog if the branch was ever checked out; otherwise `git fsck --lost-found`. The commits were never removed |
| `git stash drop` / `stash clear` | the stash commit | **yes, until GC** | `git fsck --lost-found`, then `git show` each dangling commit |
| `git checkout -f` / `git switch --discard-changes <branch>` | uncommitted edits to **tracked** files; with `-f` and a target branch, also untracked files that branch tracks | **no** for unstaged edits and overwritten untracked files; staged content survives as a dangling blob | plain `checkout <branch>` refuses when a local edit or an untracked file would be overwritten (it carries non-conflicting edits across); `-f` removes the refusal. `--discard-changes` removes it for tracked edits only: an untracked file in the way still stops the switch, and the edits stay. Other untracked files survive |

```
reset --hard HEAD~1     -> reflog still lists the commit; reset back restores it
commit --amend          -> the pre-amend commit is still a valid object
branch -D doomed        -> "Deleted branch doomed (was e4e9b31)"; git branch restored e4e9b31
rebase gone wrong       -> ORIG_HEAD holds the pre-rebase tip; reset --hard ORIG_HEAD
stash drop              -> fsck --lost-found lists it as a dangling commit
edit f.txt; restore .   -> content gone; neither the reflog nor `fsck --lost-found` holds it
clean -fd               -> the untracked file is destroyed, git has no record
```

**Two commands, two different halves.** `checkout -f` discards tracked edits and
leaves untracked files where they are — except, when switching branch, an
untracked file at a path the target branch tracks, which it overwrites with no
record. `clean -fd` removes untracked files and does not touch tracked edits.
So "I ran checkout -f, my new file must be gone" is usually wrong. Look before
concluding.

## `git add` is the cheapest insurance there is

1. `git add -A`, only when nothing in the index is curated: content survives in
   the object store, findable via `fsck`

2. `git stash -u`: **`-u` is required**, because plain `git stash` leaves untracked
   files in the worktree, where the next `clean -fd` takes them. Restore it with
   `git stash pop --index`: a plain `pop` brings staged edits to tracked files back unstaged

## Reading the reflog

Reflog entries expire (reachable ones after 90 days, unreachable ones after 30
by default), and `git reflog expire --expire=now --all` empties them at once.
`git gc --prune=now` does not shorten the reflog beyond those limits: every
`gc` expires entries past 90/30 days, and `--prune=now` changes nothing there. It
deletes dangling objects no reflog entry holds (a dropped stash, a staged-then-wiped blob), which `gc`
otherwise keeps for `gc.pruneExpire`, two weeks by default. Recovery is a
question with a deadline, so it is attempted before anything else, not after
finishing the task that motivated the reset.
