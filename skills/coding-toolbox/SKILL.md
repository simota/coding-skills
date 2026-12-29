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
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->
<!-- deliver:predict -->
- Before a check, write what it will show; after it, `hit`, `miss` or `void`. Two
  misses in a row in one area: stop editing and read (`_coding/PREDICTION.md`)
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
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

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
- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
<!-- /deliver:report -->

## Done when

The index matches the tools, every tool touched has been observed doing what its
header says from where it lives, nothing kept fails the gate, and the report
names each script this run wrote and did not keep.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
