# CONTRACT — what counts as done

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

## Residuals

Anything left behind is classified, and every residual is recorded in the
handoff's `open` list (a `T0`, with no handoff, names it in its report) with
its class and the `file:line` it concerns, one per residual, not per file.

| Class | Means |
|---|---|
| `BLOCKED` | Wanted, attempted, prevented |
| `OUT-OF-SCOPE` | Found during the work, outside what was agreed. Recorded, not fixed |
| `DEFERRED` | In scope, deliberately postponed, with the condition to resume named |
| `UNVERIFIED` | Changed but never run |

## Comments and documents — the codebase is the only documentation

An agent copies what sits around the file it opened, and believes a page about
the code before the code. One workaround left as a comment spreads; one page
restating behaviour is still read after the code moved. So prose about code is
deleted by default, and what it carried moves into structure: a what into a
name; a caution (must be sorted, never null) into a type that cannot hold the
bad value, a test that fails when it is ignored, or a lint rule. A workaround is
fixed, or it is a residual in `open` and the tree says nothing about it.

**What stays is stated, never hedged.** A sentence that needs a "probably" or a "for now" is a
claim nobody checked: check it and state the result, or delete it and record it in `open` as
`UNVERIFIED`. A stated possibility or an open-ended list is not one.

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

- Reverting is not completing. A change backed out to make a check pass is
  a `BLOCKED` residual, not a green run

- A skipped or quarantined test is `UNVERIFIED` for whatever it covered.
  Silencing a check never upgrades a grade
