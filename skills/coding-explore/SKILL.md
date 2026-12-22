---
name: coding-explore
description: "Load before reading code to answer a question: where something lives, who calls it, how a path works, what a change touches, blast radius, structure, history, unfamiliar code. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

For code that already exists, this skill answers where, how and what breaks:
it locates a feature, traces a value from entry to storage, maps the blast
radius of a proposed change, and reads history for why something is the way it
is. It produces understanding, never a diff.

## Before starting

- **Write the question down as one sentence before searching.** "How does X
  work" is not a question; "which code decides whether X is retried" is. An
  unbounded exploration returns a tour, and a tour answers nothing
- **Decide what would end the search**: the file path, function name, call
  chain or commit that will constitute the answer
- Here `T0` is one obvious lookup answered in a line; several areas is `T1`:
  settle the brief, then order the passes
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §1 honesty over speed: a claim you did not
  confirm is a guess, and it is reported as one

| Situation | How to proceed |
|---|---|
| You know a name, symbol, or string | Grep for it first. The cheapest search that could work runs first |
| You know only the behaviour | [search](playbooks/search.md): work inward from the entry point the user can see |
| The question is "what breaks if I change this" | [blast-radius](playbooks/blast-radius.md) |
| The question is "why is it like this" | [history](reference/history.md): `-S` and `-G` search different axes, and `..`/`...` invert between `log` and `diff` |
| Three searches returned nothing | The vocabulary is wrong. Find the entry point and read outward instead of guessing more names |
| The answer looks obvious after one file | Read the line and report it. Look further only where something in [search](playbooks/search.md) § What hides from grep applies |
| Framework or generated code dominates the result | Exclude it by path and search again. Vendored code answers questions about the vendor |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: report `file:line`, never a paraphrase of where something is
- Always: distinguish what was read from what was inferred. "Called from three
  places" is a fact; "probably only used by the admin path" is a guess and is
  labelled one
- Always: state which directories were searched, which were not, and what
  a dynamic call or reflection could be hiding. An exploration reported
  without its boundary reads as exhaustive, and the next person builds on a gap
  they cannot see
- Never: edit, format, or "fix while I'm here". This skill is read-only, and
  finding something wrong does not authorise changing it: record it in `open` and hand it back
- Never: transmit code or findings off the machine without the human's go-ahead
  (`refute` included). Read-only is not permission to publish
- Never: report a call graph derived from names alone. A name match is a
  candidate; a read confirmation is a fact

## Verify with

An answer is proved by the reader being able to check it: every claim carries a
`file:line` a reader can open (evidence: `inspected`), and a claim about
runtime behaviour is `executed`: the test, the script, or the program was run.

- This skill holds no `Edit`/`Write`, so residuals go in the handoff's `open`
  with the `file:line` each concerns, never as a write
<!-- deliver:report -->
- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The one-sentence question has an answer anchored to specific lines, the
confidence in it is stated, and the parts of the codebase that were not looked
at are named.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
