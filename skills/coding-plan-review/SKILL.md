---
name: coding-plan-review
description: "Reviewing an implementation plan (a preflight): visualise every view as a diagram — dependencies, data flow, sequence, failure paths — and hunt each design flaw to zero. Use on a written plan."
allowed-tools: Read, Grep, Glob, Bash, Write
---
<!-- coding:contract -->

## Owns

Making all of a written plan visible and attacking what the drawings show.
Every view the plan implies is drawn from its own words and from the code it
lands in. Then each view, and each seam between two views, is hunted for the
design flaw it exposes, before a line is built. It produces the drawn plan and its flaws in
order of consequence. It does not decide the shape, revise the plan, or implement.

## Before starting

- **There is a written plan, or there is nothing to draw.** One that lives only
  in a conversation is written down first and confirmed; none at all is
  `coding-plan`'s. A drawing of a remembered plan is a drawing of a guess
- **Agree the rules before the first drawing**: what must always hold, in the
  reader's sentences (never charged twice, no row lost on rollback). A flaw is a
  rule broken; a hunt with no rules finds only taste
- **Open the code the plan lands in.** A box that claims to exist carries the
  `file:line` that was read; a box to be built is marked new
- **A sheet is never `T0`.** The one `T0` here is a plan of a single step,
  answered in a line: there is nothing to draw
- Owner unclear? `_coding/ROUTING.md`. A handoff in or out: `_coding/HANDOFF.md`
<!-- deliver:sizing -->
- Size it before the first write. `T0`: one skill owns it, reversible, under three
  files, acceptance in one sentence: act, and report in a sentence or two. Else
  settle the brief first (`T1`), or route it when several skills own parts (`T2`) (`_coding/SIZING.md`)
- Ask first only when reading leaves the deliverable or its acceptance open, or the
  work is expensive to undo: one question, with the default taken if nobody answers
<!-- /deliver:sizing -->

## Decide first

- Here the tie usually goes to `_coding/VALUES.md` §2 mechanism over intent: a plan that means
  to handle a failure and draws no path for it has not handled it

| Situation | How to proceed |
|---|---|
| Starting a preflight of any size | [views](playbooks/views.md): which views this plan owes and the form of each. Every owed view is drawn before any is attacked |
| The views are drawn | [hunt](playbooks/hunt.md): the premise, one attack per view, then the seams no single view shows |
| Writing up what was drawn | [sheet](playbooks/sheet.md): one self-contained page a person can open, with every view as a drawing and the flaws flagged on the drawings and ranked in a register. Counts are counted from the finished page, never carried over from memory |
| The plan does not say what a view needs | Mark it `?` on the drawing and report the gap. Never fill it with what you would build. Two implementers would fill it differently, and that is the flaw |
| Two views disagree about the same thing | The finding is at the seam. Show both sides; do not pick one |
| Two or more things change independently and a rule must hold in every order | Draw the chart from the plan. A plan carrying no exhaustive check of those orders has a flaw by that fact; the check itself is state design, `coding-plan`'s |
| A flaw rests on how existing code behaves | Run the smallest probe, in a scratch directory outside the repo. Not run, it is `Likely` at best |
| The fix is obvious | State the smallest change to the plan that removes the flaw, and stop. The judge is never the author |
| A claim here would be expensive to get wrong | Ask first, then run this skill's [refute](refute.py) (`--help`): it sends the claim and the code it cites to the other engines, asked to break it. Read each verdict |
| Nothing breaks | Say so plainly, with what was drawn and attacked. No flaws is a valid result; a padded list is not |

## Always / Never

- Always: draw every owed view before attacking any. The flaw is usually in
  the view nobody thought was needed
- Always: derive every mark from a plan line or a `file:line` that was opened
- Always: give each flaw of rank 1–3 the rule it breaks and the shortest path to
  the break, numbered on the drawing; a lower rank points at the mark it is about
- Always: label drawings in the reader's words, identifiers in the legend
- Never: edit the plan, or write code. This skill draws and reports
- Never: report a different design that is not broken. Taste is not a flaw
- Never: transmit the plan or its flaws off the machine without the human's
  go-ahead for this run, `refute` included

## Verify with

Every mark on a drawing is anchored to the plan's own line, or to a
`file:line` that was opened (evidence: `inspected`). A flaw that rests on
what existing code does is proved by a probe that was run (evidence:
`executed`) or says it was not.

- This skill holds `Write` but not `Edit`: the sheet is a new file in the plan's
  own directory, named after it (a plan in no file: ask, default
  `docs/plans/<slug>.preflight.html`); a residual inside an existing file goes
  in the handoff's `open`
- **`DONE` here**: every owed view drawn and every view and seam attacked. A view
  left undrawn or unattacked is `PARTIAL`, and is listed as `DEFERRED`
- **State the coverage**: the views drawn, the views not owed and why, the
  rules checked, and what a plan cannot show (load, production data, the
  deployed client)
- **The sheet is a snapshot of one plan, never kept current.** A revised plan is
  redrawn; a built one takes its sheet down with it (`_coding/CONTRACT.md`)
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

Every owed view is drawn from the plan and the code. Every view and every seam
has been attacked, each flaw names the rule it breaks and the shortest path to
the break, the flaws are ordered by consequence, and the report says plainly
what the plan left undrawable.
<!-- deliver:surface -->
- Open with one line: what will be done and what is excluded. Mid-run, say only what the
  reader must act on, a change of course, and each prediction with its outcome
- Close with status and what changed, the sweep line, one line per residual a human must
  decide, and what is next. Link the deliverable, never paste it (`_coding/REPORT.md`)
<!-- /deliver:surface -->
