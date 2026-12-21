---
name: coding-toolbox
description: "Load before writing or looking for a helper script: check the project toolbox, keep a throwaway script for reuse between runs, prune stale tools. Load it first, before searching or writing one."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---
<!-- coding:contract -->

## Owns

The scripts a run writes to get its work done (a reproduction, a launcher, a
seeder, a probe, a log reader), kept where the next agent finds them: the host
project's `.agents/toolbox/`, one executable per tool, each with a header saying
when to reach for it and what a good run shows. Three moves: find before
writing, keep what was costly to derive, tend what is kept. Ownership of
adjacent work is defined in `registry/capabilities.yaml`.

## Before starting

- Read `.agents/toolbox/INDEX.md` first, whatever the move. A tool that
  nearly fits is fixed in place and proved again, never forked: two tools for
  one job is the state this skill exists to prevent
- No toolbox yet is a normal start. The first keep creates it and adds one
  line to the host's `AGENTS.md` or `CLAUDE.md`: read the index before writing
  a script. Without that line no agent outside this skill ever finds it
- The header's `Proves:` line is the prediction, written before the tool
  runs from its new place and graded after
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under
  three files, acceptance in one sentence: act and report in a sentence or
  two, the evidence still required. Otherwise settle the brief first (`T1`), or route it
  when two or more skills own parts of it (`T2`) (`_coding/SIZING.md`)
- Ask before executing only when the deliverable's shape or its acceptance is
  not determined, a word carries no achievement condition ("improve", "clean
  up"), a term has two meanings, or the work is expensive to undo: one question,
  with the default taken if nobody answers. Reading to find out is not executing
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Before running a check, write what it will show (a named test, an exit code,
  a value at a path); after it, `hit`, `miss` or `void`. Two misses in a row in
  one area: stop editing and read (`_coding/PREDICTION.md`)
<!-- /deliver:predict -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §3 subtraction over addition: every agent
  that looks reads the whole index, so each tool kept is paid for by all of them

| Situation | How to proceed |
|---|---|
| About to write a script for this run | Read the index. A fit is run as its `Run:` line says; a near fit is fixed in place and proved again |
| A script from this run would have to be derived again | [keep](playbooks/keep.md): the gate, the header, the proof from where it will live |
| Asked whether the tools still work, or the index has grown long | [tend](playbooks/tend.md): every tool run once, then fixed, merged or deleted |
| Anything under `.agents/toolbox/` changed | [toolbox](toolbox.py): run this skill's `toolbox.py index`, then `toolbox.py check`, each followed by the toolbox path when it is not `.agents/toolbox`. A non-zero exit names each tool and what it failed on (stderr). A clean check is the headers and the index agreeing; it runs no tool and proves none |
| A one-liner, or useful only to this change | Do not keep it. Name it in the report and let it go |
| The script exercises the product's own behaviour as a check | It is a test and lives in the suite. `registry/capabilities.yaml` says whose |
| A tool changes state outside a scratch directory | Its `Side effects:` starts with `mutates` and says what. It is run only with the human's go-ahead, at keep and at every tend |
| The toolbox is at its cap | Merge or delete before adding. The cap is `toolbox.py`'s, and raising it is the human's call |
| A claim about a tool would be expensive to get wrong | [refute](refute.py). Ask first: it sends the claim and the script it cites to the other engines. Run this skill's `refute.py` with `--running <engine>` (claude, codex or agy) and the path to a JSON file listing `{id, claim, evidence?, where?}`; a non-zero exit means at least one claim went unchecked, or the input or `--running` was refused (stderr says which). Read each verdict. `STANDS` is n engines finding nothing, never proof |

## Always / Never

- Always: run a tool from where it will live before recording it. A script that
  worked in a scratch directory says nothing about the copy
- Always: turn what was pinned into an argument: a path, a port, a commit, an
  account. A convention travels; a pinned value does not
- Always: write the header for an agent that has never seen the app and is
  mid-task. A tool the reader has to reverse-engineer is not a tool
- Always: get the human's go-ahead before the first write to the host's
  `AGENTS.md` or `CLAUDE.md`. It changes what every later agent is told
- Never: edit product code in a toolbox run. A tool failing because the app
  moved is drift, fixed here; one failing because the app is broken is reported
- Never: put a secret, a token or a person's data in a tool. It reads them from
  the environment, and the header names the variable
- Never: edit `.agents/toolbox/INDEX.md` by hand. It is generated from the headers

## Verify with

Every tool kept or changed was run from `.agents/toolbox/tools/` and showed what
its `Proves:` line says (evidence: `executed`), and `toolbox.py check` exits
zero. A tool that could not be run (it `mutates` and no go-ahead was given, or
its prerequisite is absent) is `inspected`, says why, and is `UNVERIFIED`.

- A tend ends one of three ways, and says which: nothing worth changing;
  corrections, each proved by a run; or stopped, with what stopped it
<!-- deliver:report -->
- Grade every claim: `executed` (it was run) supports completion;
  `inspected` (read back) only where nothing could be run and the entry says
  why; `asserted` never does. The unit is the file written to: each carries
  a grade or sits in the residuals as `UNVERIFIED`, and a file in neither is how
  an unverified change leaves
- `status`: `DONE` (every criterion met, every file evidenced, where code
  changed the full suite green or delegated to a required CI check, zero `UNVERIFIED`,
  `BLOCKED` or `DEFERRED` residuals) / `PARTIAL` / `BLOCKED` (say what was tried)
- Every residual is `BLOCKED` / `OUT-OF-SCOPE` / `DEFERRED` / `UNVERIFIED`, in the
  handoff's `open` (a `T0`: in its report) only, never a `TODO` or `fix later` note in the tree.
  What this run writes holds no page saying what the code says: a built plan, its sheet, a
  restated behaviour is deleted, the why goes in the commit. Never omit the sweep: no note
  or hedge ("probably", "for now", 「暫定」) in this run's diff, files written against files
  evidenced (`swept, 0 notes; 7 changed / 7 evidenced`); else not `DONE` (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The index matches the tools, every tool touched has been observed doing what its
header says from where it lives, nothing kept fails the gate, and the report
names each script this run wrote and did not keep.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
