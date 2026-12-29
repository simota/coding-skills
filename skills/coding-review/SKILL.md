---
name: coding-review
description: "Load before judging any change, a security question included: review of a diff for defects, correctness, boundaries, security, more code than the problem needs. Report-only. Load it first."
allowed-tools: Read, Grep, Glob, Bash
---
<!-- coding:contract -->

## Owns

Judging a change that already exists: whether it is correct, handles what it
meets, is more than the problem needed, and would make sense to a reader six
months from now. This skill reports; it does not edit, and finding something
wrong does not change that.

## Before starting

- **Get all of the actual diff, not a description of it.** Every
  command here succeeds on a partial change set and prints no warning, so an
  incomplete review looks exactly like a clean one
  ([diff-scoping](reference/diff-scoping.md)). Reviewing a summary reviews the
  summary
- **Understand what the change is trying to do** before judging how. A review
  that misreads the intent produces findings that are confident and wrong, and
  costs the author more than no review
- **Read enough of the surrounding code** to know whether this fits. Half of
  what matters in a diff is invisible inside the diff (the caller it breaks, the
  copy of this pattern elsewhere, the convention it departs from)
- **Here `T0`** is a three-line diff answered in a line, not a report with headings
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §4 the existing shape: a departure from
  the codebase's idiom is a finding, and a departure from yours is not

| Situation | How to proceed |
|---|---|
| Starting a review of any size | [passes](playbooks/passes.md). The passes are the coverage owed: shape first, then correctness, then the rest |
| Deciding whether a finding is worth reporting | [severity](playbooks/severity.md) |
| A finding spans places, an order, a disagreement, or a region | [visualise](playbooks/visualise.md), ASCII by default. The drawing carries the finding's certainty label (Confirmed / Likely / Question), never a better one. A reader who has to reassemble a finding will skim it |
| It is style the codebase does not enforce, or just not how you would have written it | Drop it. Only a difference that is a defect, a risk, or a real cost is a finding. Taste presented as a defect is how reviews get ignored. A comment that restates the line under it is not taste. It is the code failing to say what it does, and it costs every later reader. Nor is a workaround, excuse, or caution left as a comment: the next agent to open the file copies it. The finding names the type, test, or lint rule that should carry it |
| An agent wrote the diff, this session included | [machine-authored](reference/machine-authored.md). Fluent code fails at the level of fact: a symbol that does not exist, a value nobody derived |
| The diff looks empty, or smaller than the work described | [diff-scoping](reference/diff-scoping.md). Untracked files appear in no diff, and a repo with no commits has no `HEAD` to diff against |
| Something looks wrong but you are not sure | Say so, with the specific input that worries you. An honest uncertainty beats a confident guess in both directions. If it would be expensive to get wrong and the human agrees to the finding and its code leaving the machine, [refute](refute.py) puts it to the engines that did not make it, asked to break it. See its `--help`; read each verdict |
| The diff is large and structural, or mixes a refactor with a behaviour change | Say that first. Line-level findings are wasted on both sides while the shape is wrong, and a behaviour change is unreviewable inside refactor noise |
| A finding is worth guarding permanently | Say what the test would assert. That is `coding-test`'s work, not a suggestion to write it here |

## Always / Never

- Always: anchor to `file:line`
- Always: put the most severe finding first, order the rest by consequence,
  and say plainly when there are none
- Always: verify each finding against the code before reporting it. Re-read the
  surrounding lines; most false findings come from reading a hunk in isolation
- Never: pad. A list of twelve findings where two matter buries the two
- Never: report a defect you cannot show failing. Without a failure scenario
  it ships as a `Question` or a clarity note ([severity](playbooks/severity.md)),
  never wearing a defect's label
- Never: transmit the diff or the findings off the machine without the human's
  go-ahead for this run (`refute` included)

## Verify with

Every finding is checked against the source before it is reported (evidence:
`inspected`), and a finding claiming runtime behaviour is stronger when the case
was actually run (evidence: `executed`).

- This skill holds no `Edit`/`Write`: every residual goes in the handoff's `open`
  with its own class and the `file:line` it concerns, never as a write. A problem outside this change is `OUT-OF-SCOPE`
- **`DONE` here**: every pass ran over the whole diff. Stopped early under
  [passes](playbooks/passes.md) § Order and stopping, it is `PARTIAL`, passes not run `DEFERRED`
- **State the coverage**: which files were read, which passes ran, and what a
  diff cannot show (production data, the deployed client, the unwritten rule)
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

Every pass has run over the whole diff, each surviving finding carries a
concrete failure and a location, the findings are ordered by consequence, and
the review says plainly what it could not check.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
