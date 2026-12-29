# History — Asking Git the Right Question

Verified: 2026-10-09 — every fenced output below was produced by running the command in a fixture
repository, and the `-S`/`-G` and `..`/`...` fences are re-run by `make figures` on every commit,
against the git actually installed: a release that changed one of those behaviours fails the build
instead of quietly making the page wrong. The table rows were confirmed by running each command once
in a fixture repository; no automated check re-runs them.

## `-S` and `-G` are not the same search

`-S<string>` is the **pickaxe**: it matches commits where the *number of
occurrences* of the string changed. `-G<regex>` matches commits whose diff
contains *any line* matching the pattern.

| Question | Use |
|---|---|
| When was this symbol introduced or removed | `-S<symbol>`: it is asking about existence |
| When did this value / call / config change | `-G<regex>`: it is asking about edits |
| When did this exact line last change | `-L<start>,<end>:<file>`: it follows the range |

A commit that changes `b=2` to `b=3` adds one line containing `b` and removes
one line containing `b`. The occurrence count is unchanged, so **`-S` does not
see it**:

`-S` with `--pickaxe-regex` takes a pattern but keeps counting semantics; it
still misses an equal-count edit. Add `--all` when the change may live on a
branch that was never merged into the current one.

## `..` and `...` invert between `log` and `diff`

| Command | Means | Use it for |
|---|---|---|
| `git log A..B` | commits reachable from B but not A | **the branch's own commits** |
| `git log A...B` | symmetric difference: commits on *either* side | comparing two divergent lines |
| `git diff A..B` | endpoint against endpoint | almost never during review |
| `git diff A...B` | merge-base of A and B, against B | **the branch's own changes** |

So reviewing a branch means **`git diff main...feat` with three dots and
`git log main..feat` with two**. Same intent, different spelling. Getting either
one wrong changes what is reported, not whether the command succeeds.

The dot table is stated in both coding-explore's history reference and coding-review's
diff-scoping reference, because a skill cannot read another skill's directory
once installed. `make figures` re-runs both pages' printed counts against git, so the figures
cannot drift apart. The prose around them is not checked, so re-read the other page when editing this one.

## Blame, and the three flags that stop it lying

```
git blame -w -M -C -- <path>
```

- `-C` sees lines moved or copied from other files modified in the same commit
  (`-C -C` also searches unmodified files in the commit that created the file,
  `-C -C -C` searches every commit)

When blame still lands on a bulk commit, walk past it: `git log -L` on the range
shows every revision of those lines in order, which is the question blame was
being asked to answer.

## Finding code that is no longer there

| Goal | Command |
|---|---|
| Which commit deleted this file | `git log --diff-filter=D --name-only -- ':(glob)**/<name>'`. Without `:(glob)`, `**/` misses a file at the top level |
| Grep the whole history | `git rev-list --all`, piped to `xargs git grep -n '<pattern>'`, with no trailing `--`: xargs appends the revisions, and after `--` they are read as paths and nothing matches |

`git log -- <path>` alone stops at a rename unless `--follow` is given, and
`--follow` accepts exactly one path. A search that returns "no history before
2023" is usually a rename, not a rewrite.

## What history cannot tell you

Every claim taken from history is `inspected`, never `executed`, and a claim
about *why* is `asserted` unless the reason is written down somewhere. Report it
at the grade it earned.
