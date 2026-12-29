---
name: coding-toolbox
description: "Load before writing or looking for a helper script: check the project toolbox, keep a throwaway script for reuse between runs, prune stale tools. Load it first, before searching or writing one."
allowed-tools: Read, Grep, Glob, Bash, Write, Edit
---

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

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §3 subtraction over addition: every agent
  that looks reads the whole index, so each tool kept is paid for by all of them

| Situation | How to proceed |
|---|---|
| About to write a script for this run | Read the index. A fit is run as its `Run:` line says; a near fit is fixed in place and proved again |
| A script from this run would have to be derived again | [keep](playbooks/keep.md): the gate, the header, the proof from where it will live |
| Asked whether the tools still work, or the index has grown long | [tend](playbooks/tend.md): every tool run once, then fixed, merged or deleted |
| Anything under `.agents/toolbox/` changed | [toolbox](toolbox.py): run this skill's `toolbox.py index`, then `toolbox.py check`, each followed by the toolbox path when it is not `.agents/toolbox`. A non-zero exit names each tool and what it failed on (stderr). A clean check is the headers and the index agreeing; it runs no tool and proves none |
| A tool changes state outside a scratch directory | Its `Side effects:` starts with `mutates` and says what. It is run only with the human's go-ahead, at keep and at every tend |
| The toolbox is at its cap | Merge or delete before adding. The cap is `toolbox.py`'s, and raising it is the human's call |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |

## Always / Never

- Always: get the human's go-ahead before the first write to the host's
  `AGENTS.md` or `CLAUDE.md`. It changes what every later agent is told

- Never: edit product code in a toolbox run. A tool failing because the app
  moved is drift, fixed here; one failing because the app is broken is reported

## Verify with

Every tool kept or changed was run from `.agents/toolbox/tools/` and showed what
its `Proves:` line says (evidence: `executed`), and `toolbox.py check` exits
zero. A tool that could not be run (it `mutates` and no go-ahead was given, or
its prerequisite is absent) is `inspected`, says why, and is `UNVERIFIED`.

- A tend ends one of three ways, and says which: nothing worth changing;
  corrections, each proved by a run; or stopped, with what stopped it

## Done when

The index matches the tools, every tool touched has been observed doing what its
header says from where it lives, nothing kept fails the gate, and the report
names each script this run wrote and did not keep.
