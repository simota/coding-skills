# Oracles — Where the Expected Value Comes From

Verified: 2026-11-18 — catalogue of oracle kinds and their failure modes; the examples are illustrative, the disqualifying question is the operative rule. Both halves of the git recipe are re-run by `make figures` on every commit — the stash with a newly created fix file, and the revert with staged and unstaged test edits; the catalogue has no automated check.

## 3. Property — a relation that holds for every generated input

| Rule | Because |
|---|---|
| Generate hostile, not uniform: the boundaries in cases, keys like `__proto__`, escapes, combining Unicode, small domains (`-3..3`) | Uniform draws rarely land where the code branches, and only a small domain makes values collide |
| Count accepted and rejected inputs, and assert a floor for each | A generator whose every input is refused at the first guard passes vacuously |
| Seed and run count from the environment, a default cheap enough for every run, the library pinned, the seed in the failure message | A failure nobody can replay is a flake report |
| Shrink, then pin: the smallest failing input, in the code's terms, becomes a plain regression case | It keeps guarding after the generator changes. Without a shrinker, swap one part at a time for a plain value while the same failure remains |

## The regression-test rule

- **Uncommitted**: `git stash push -u -- <fix paths>`, run, `git stash pop --index`.
  Never the test file, and never `restore`, which keeps no copy. `-u` because
  without it a newly created fix file is refused and the test runs with the fix
  still in place. `--index` restores the fix's staging state as well as its
  contents. Keep edits outside `<fix paths>` committed or unstaged: otherwise
  restoring the saved index can conflict with those already-staged edits. On
  failure the stash is kept; do not drop it before recovering the fix

- **Committed**: `git revert --no-commit <sha>`, run, `git revert --abort`, with
  the test edits committed or left unstaged, because `--abort` resets the index, so a
  staged test edit is discarded with it. When `<sha>` also holds the test, as a
  fix and its test committed together do, the revert removes it too: put it back
  with `git checkout HEAD -- <test paths>` before running, or the red run is a
  missing test, not the bug
