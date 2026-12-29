# Commits — dividing the work

## Splitting an oversized change

- **Split within a file** by writing the diff out and editing it:
  `git add -N <new files>` so they appear, `git diff --binary > /tmp/w.patch`,
  delete the hunks that belong to later commits, then `git apply --cached /tmp/w.patch`
  and `git reset -q -- <new files left for later>`. An intent-to-add entry the
  patch did not stage makes `git stash` refuse ("not uptodate. Cannot merge");
  unstaged, it is untracked and `--include-untracked` sets it aside

- Set the rest aside with `git stash push --keep-index --include-untracked`.
  `--keep-index` is what leaves the staged change in place, and without
  `--include-untracked` a later commit's new files stay in the tree. A bare
  `git stash` takes the index too

## Order of merge

- An additive migration (a new column, table, or index) merges and deploys
  before the code that reads it, provided the running code's writes still
  succeed: the column is nullable or defaulted, and no new `NOT NULL`, `UNIQUE`,
  `CHECK` or foreign key rejects them. Run DDL with a short lock timeout and
  retry (a queued `ALTER` blocks every query behind it), and build indexes
  without blocking writes (`CREATE INDEX CONCURRENTLY`, or an online schema tool). A destructive one is the reverse:
  deploying a `DROP` ahead of the code that stopped using the column takes the
  running version down. Anything destructive follows the expand/contract order
  `coding-plan` sequences, never a single ordering rule
