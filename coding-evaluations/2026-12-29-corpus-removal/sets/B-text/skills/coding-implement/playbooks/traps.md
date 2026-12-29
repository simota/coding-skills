# Traps — writing code that only looks finished

## Finishing

| Trap | What it looks like | Instead |
|---|---|---|
| The unfinished edge | The last case is left as a comment and the work is reported complete | Finish it. An in-scope gap left behind is a `DEFERRED` residual (`open` entry with its resume condition, nothing in the tree), and the status is `PARTIAL`. Never a comment and `DONE` |
| The note instead of the guard | A comment says "must be sorted" or "workaround for X" | A comment binds nobody and the next agent copies it. Make it a type, a test, or a lint rule; a workaround is fixed or marked as a residual |

## Before calling it done

- The diff passes each **Check:** in `registry/slop.yaml`; a class that fires is fixed first

- Every comment line the diff adds was listed, and each is one `_coding/CONTRACT.md` keeps or is gone
