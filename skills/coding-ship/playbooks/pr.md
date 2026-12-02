<!-- coding:guidance -->
# PR and release notes — writing for the reader

Both answer the same question for different readers: what do I need to know
that I cannot see for myself? A PR body that restates the diff has told a
reviewer nothing they did not already have.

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

Drop any section with nothing to say. An empty heading is worse than a missing
one: it teaches the reader the headings are decorative.

## What belongs in it that the diff cannot show

- The order of operations: this must deploy before that; this needs the
  migration applied first
- The manual step: a flag to set, a cache to clear, a job to run once
- What was deliberately not done, and why. This prevents the review finding
  it as a gap
- The rollback story: can this be reverted after it has run? Anything that
  writes data usually cannot, and the reviewer needs to know before approving
- Where to start reading. For anything past a few files, naming the first
  file changes the quality of the review you get

## Verification, stated honestly

"Tested locally" is not verification. Name what was run and what it showed:

```
- `pytest tests/billing` — 214 passed, includes 3 new cases for the proration boundary
- Ran the migration against a copy of staging: 1.2M rows, 40s, with a 2s lock timeout.
  Contention under live traffic not tested (the copy was idle)
- Not covered: the legacy import path (no fixtures exist); `DEFERRED` in `open`, resumes when legacy fixtures exist
```

**The uncovered line is the important one.** A PR that lists only successes
reads as complete, and the gap is discovered in production instead of in review.

## Before opening

- The body says something the diff does not
- The risk and rollback are stated, especially for anything touching data
- Verification names commands and results, including what was not covered
- The diff holds no `TODO`, `FIXME` or `#TODO(agent):` note; every residual in `open` is named
- No session URLs, agent metadata, or tool attribution anywhere in it
- Permission to open it was given. A PR is a publish

## Release notes and changelogs

Different reader, different rules. A user does not care that a function was
extracted. The notes are published where the reader looks (the release page,
the tag), drawn from the commits; no changelog file is written into the tree,
because it says a second time what the history says. Release tooling that
reads one generates it from the commits.

- Group by what changed for the user: added, changed, fixed, removed
- Write the effect, not the mechanism. "Exports no longer time out on
  accounts with more than 50k rows", not "increased worker timeout"
- The version follows the change: a breaking change is a major bump (a minor
  one while the major is 0); a deprecation is a minor bump that names the
  release removing it
- Breaking changes first, with the exact migration step required. Anything a
  reader must act on goes above anything they may merely enjoy
- Omit internal changes entirely unless they change behaviour, performance,
  or a security posture the reader can observe
- Follow the repo's existing format exactly. Its parser or its release tooling
  depends on it
