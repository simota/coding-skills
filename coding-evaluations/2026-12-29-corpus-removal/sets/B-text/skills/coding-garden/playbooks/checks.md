# Checks — what can find each kind of finding without a reading

A finding a command produced can be reproduced by its owner; a finding a
reading produced can only be agreed with. So each category is checked on the
highest rung the host has, and the report says which rung that was.

1. **Structure.** The language cannot express the mistake: a package-private
   directory, an `exports` map, crate visibility, a type that has no invalid
   state. Nothing to run, and nothing to report but a hole in it

3. **A reading.** What is left. `inspected` at best

The tools below are kinds, named by example. Only what the host already has is
run; a missing one is reported, never installed.

## Architecture

| Rung | What checks it | What it cannot see |
|---|---|---|
| Declared rule | dependency-cruiser, eslint-plugin-boundaries, Nx module boundaries (JS/TS); import-linter layers and forbidden contracts (Python); ArchUnit, Konsist (JVM); depguard, go-arch-lint (Go) | A rule nobody declared. No contract is a finding, not a licence to guess one |

## What has grown

| Kind | What checks it | What it cannot see |
|---|---|---|
| Complexity over a budget | ESLint `complexity`, `max-lines`, `max-params`; xenon (Python); gocognit (Go); lizard (many languages) | Whether the budget is right. A host with none has no finding here, only a missing check |
| Comments the contract does not keep | ruff `ERA` (commented-out code) and `TD`/`FIX` (TODO notes, `#TODO(agent):` included); ESLint `no-warning-comments`, `no-inline-comments`; an ast-grep or semgrep rule, or a grep over docs, for the host's own phrasings and hedges ("workaround", "temporary", "just in case", "probably", "for now", "fix later", 「暫定」, 「とりあえず」, 「一旦」, 「後で」); a comment count by file (cloc, tokei, scc) for the rest | Whether a comment left standing cites a constraint that is real |
| More code than the problem needed | Symptoms only: an interface with one implementation, an abstraction with one caller, a parameter always passed the same value. An ast-grep rule lists candidates | The judgement itself. Candidates go to the human as Questions |

## Drift between code and docs

| Kind | What checks it | What it cannot see |
|---|---|---|
| Paths, links and commands | Path existence; lychee `--offline` for links, or online on the go-ahead; each read-only command in the agent rules run as written | Whether the command still does what the sentence says |
| `REVIEW.md` against the tree | Each path it names exists; its not-reported checks against the verify script's `==` names; its Important paths against CODEOWNERS' guarded paths and the migrations, manifests and auth paths present; its always-checked rules against the Discipline heading of `AGENTS.md` | Whether a rule still matters to the team |
| Meaning | Nothing mechanical. A reading, as a Question for the human | |

## Checks that have gone quiet

| Kind | What checks it |
|---|---|
| A check that covers less than it claims | The files it read, from a mode that lists and writes nothing (`tsc --listFilesOnly`; a linter whose config fixes runs with `--no-fix`), against the files in scope. No such mode: unchecked |
| Suppressions | The count in scope now and a month of history back: more now is a finding |
| Thresholds | A threshold at the tool's maximum, or raised in the history without a reason in the message |

## What the suite costs

| Kind | What checks it | What it cannot see |
|---|---|---|
| The default run over its budget | `.verify/over-budget` where a default run left one; the slow checks in `.verify/timings` from the gate's `--full` run or CI's kept `.verify/` | The right budget. No `VERIFY_BUDGET` set is a finding for `coding-setup` |
| A slow test in the default run | The default run on a one-file change, in a `cp -R` copy: each `==` check it runs that holds none of the feature map's tests for that file | A test reached only at runtime |
| A test that buys nothing alone | Mutants killed per test (mutmut, Stryker, PIT, cargo-mutants), else coverage per test (coverage.py `--cov-context=test`), run in a `cp -R` copy over the slowest tests only | A defect no mutation operator makes. Coverage alone, or a test that never failed, sends a Question, never a retirement |

## Dependencies

The package manager's report of outdated packages or an installed equivalent
(`npm outdated`, `pip list --outdated`, `cargo outdated`, `go list -m -u all`),
and the host's advisory audit if it has one. Both ask a registry, so the
go-ahead comes first. An outdated package is recorded; an advisory is recorded
with its severity, and the human says whether it blocks.
