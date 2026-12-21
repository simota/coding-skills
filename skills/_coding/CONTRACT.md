<!-- coding:contract -->
# CONTRACT — what counts as done

Binding on every `coding-*` skill. A skill that reports completion without
satisfying this has reported a wish.

## Evidence grades

Every claim about a change carries one of three grades. `executed` supports
completion; `inspected` does only where nothing can be run; `asserted` never does.

| Grade | Means | Supports `DONE`? |
|---|---|---|
| `executed` | The thing was run and its output observed: test, build, script, request, the program itself | Yes |
| `inspected` | The change was read back, diffed, or type-checked but never run | Only where nothing can be run, and the entry says why |
| `asserted` | The claim stands alone | Never |

**`inspected` without a stated reason is `asserted` wearing a better name.**
"It's a small change", "it obviously works", and "the types line up" are not
reasons. They are the absence of one.

## The unit of evidence is the file written to

Code, config, and prose alike. Each file touched either carries a grade or
appears in the residuals as `UNVERIFIED`. **A file in neither is how an
unverified change leaves.**

## Status

| Status | Condition |
|---|---|
| `DONE` | Every acceptance criterion met, every file evidenced by the checks that reach it, where code changed the full suite green or delegated to a required CI check that runs it on the pull request (named in the report, `regression: delegated to CI (<check>)`, and not a residual), and zero `UNVERIFIED`, `BLOCKED` or `DEFERRED` residuals |
| `PARTIAL` | Everything else that produced work. A single `UNVERIFIED`, `BLOCKED` or `DEFERRED` residual lands here |
| `BLOCKED` | Could not proceed. Say what was tried and what stopped it |

Reporting `DONE` on a run with an unevidenced file is the failure this
document exists to prevent. Falling short is reported as falling short.

## Residuals

Anything left behind is classified, and every residual is recorded in the
handoff's `open` list (a `T0`, with no handoff, names it in its report) with
its class and the `file:line` it concerns, one per residual, not per file.

**The tree carries no note about a residual**: no `TODO`, `FIXME`, `XXX`, `HACK`,
`#TODO(agent):` or "fix later", in code or a document. A note in the tree is
copied by the next agent, outlives its reason, and reads as a decision nobody
made. The residual lives in `open` and the report only.

| Class | Means |
|---|---|
| `BLOCKED` | Wanted, attempted, prevented |
| `OUT-OF-SCOPE` | Found during the work, outside what was agreed. Recorded, not fixed |
| `DEFERRED` | In scope, deliberately postponed, with the condition to resume named |
| `UNVERIFIED` | Changed but never run |

Absorbing an `OUT-OF-SCOPE` problem is how a two-file change becomes a twenty-file one.

## The completion sweep — never omitted

Before reporting, run both halves and state both results:

1. Noise introduced by this run. Scan what changed since it began:
   `git diff <the commit it started on>` (across a rebase or merge onto a moved base: up to the move, then from the commit the move made, plus what resolving its conflicts wrote) and the untracked files, less what was
   dirty at the start. Never the whole tree: what the base brought is not this run's. Every
   residual note (§ Residuals) and every hedge (§ Comments and documents) there is removed
   before the report; its content, if it was a residual, goes in `open`
2. Coverage: diff the files actually written against the files carrying
   evidence

Report it in one line: `swept, 0 notes; 7 changed / 7 evidenced`. **While the diff
holds a note or a hedge, or the two file sets differ, the status is not `DONE`**:
a file written with no evidence is an unverified change leaving.

## Comments and documents — the codebase is the only documentation

An agent copies what sits around the file it opened, and believes a page about
the code before the code. One workaround left as a comment spreads; one page
restating behaviour is still read after the code moved. So prose about code is
deleted by default, and what it carried moves into structure: a what into a
name; a caution (must be sorted, never null) into a type that cannot hold the
bad value, a test that fails when it is ignored, or a lint rule. A workaround is
fixed, or it is a residual in `open` and the tree says nothing about it.

**What stays is stated, never hedged**: no "probably", "maybe", "should work", "for now", "fix
later", "temporary", "just in case", 「たぶん」, 「おそらく」, 「とりあえず」, 「一旦」, 「暫定」, 「後で」, 「様子見」, 「念のため」. A
sentence that needs one is a claim nobody checked: check it and state the result, or delete it and
record it in `open` as `UNVERIFIED`. A stated possibility or an open-ended list is not one.

**The codebase is the only documentation.** Names, types, tests, the commands
that run them and the commit history say what the system does and why; no page
says it a second time. A document that describes behaviour, a design, a usage
example or a decision is deleted, and what it carried moves into the code: a
behaviour into a test named for it, a decision into the commit that made it, an
outside constraint into a comment citing its identifier (ticket, spec, upstream
issue) at the line it binds. What remains outside the code is an index and
nothing else: a path, a symbol or a command to run, with no sentence a reader
could act on without opening the code it points to. A plan is deleted once the
code says what it said. Never trimmed: a cited outside constraint, a directive a tool reads, a
licence or provenance header, a test's oracle identifier; nor documentation the host publishes to
its users, or a changelog it already keeps: those are updated. A reading pass over the files this
run wrote binds those alone; a nearby workaround is not copied.

## Boundary cases

- A test that was written but not run is `inspected`, not `executed`.
  Writing a test proves nothing until it fails for the right reason and then passes
- A build passing evidences compilation, not behaviour. It is `executed`
  evidence for "it compiles" and no evidence at all for "it works"
- Reverting is not completing. A change backed out to make a check pass is
  a `BLOCKED` residual, not a green run
- Someone else's failing test encountered mid-run is `OUT-OF-SCOPE` unless
  the change caused it. Establish which by checking the baseline, not by assuming
- A skipped or quarantined test is `UNVERIFIED` for whatever it covered.
  Silencing a check never upgrades a grade
