# PR and release notes — writing for the reader

## The PR body

```
## What
<one or two sentences: the change, in the reader's terms>

## Why
<the problem. Link the issue, but do not make the link the explanation>

## How
<only the non-obvious decisions, and only where a reviewer would otherwise
 have to reconstruct them>

## Risk
<what could break, what is irreversible, what happens on rollback>

## Verification
<what was run and what it showed. Named, not "tested locally">

## Notes for the reviewer
<migration order, required flag, follow-on PR, the file to read first>
```

## Verification, stated honestly

```
- `pytest tests/billing` — 214 passed, includes 3 new cases for the proration boundary
- Ran the migration against a copy of staging: 1.2M rows, 40s, with a 2s lock timeout.
  Contention under live traffic not tested (the copy was idle)
- Not covered: the legacy import path (no fixtures exist); `DEFERRED` in `open`, resumes when legacy fixtures exist
```

## Release notes and changelogs

Different reader, different rules. A user does not care that a function was
extracted. The notes are published where the reader looks (the release page,
the tag), drawn from the commits; no changelog file is started,
because it says a second time what the history says. A host that already keeps
one gets its entry, in its format.

- The version follows the change: a breaking change is a major bump (a minor
  one while the major is 0); a deprecation is a minor bump that names the
  release removing it
