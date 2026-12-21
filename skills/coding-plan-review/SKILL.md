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
- Size it before the first write. `T0`: one skill owns it, reversible, under
  three files, acceptance in one sentence: act and report in a sentence or
  two, the evidence still required. Otherwise settle the brief first (`T1`), or route it
  when two or more skills own parts of it (`T2`) (`_coding/SIZING.md`)
- Ask before executing only when the deliverable's shape or its acceptance is
  not determined, a word carries no achievement condition ("improve", "clean
  up"), a term has two meanings, or the work is expensive to undo: one question,
  with the default taken if nobody answers. Reading to find out is not executing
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
| A flaw would be expensive to get wrong | [refute](refute.py). Ask first: it sends the claim, its `where` and its `evidence` to the other engines, so quote the plan lines the flaw rests on in `evidence`. Run this skill's `refute.py` with `--running <engine>` (claude, codex or agy) and the path to a JSON file listing `{id, claim, evidence?, where?}`; a non-zero exit means at least one claim went unchecked, or the input or `--running` was refused (stderr says which). Read each verdict. `STANDS` is n engines finding nothing, never proof |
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

Every owed view is drawn from the plan and the code. Every view and every seam
has been attacked, each flaw names the rule it breaks and the shortest path to
the break, the flaws are ordered by consequence, and the report says plainly
what the plan left undrawable.
<!-- deliver:surface -->
- Start with one line: what will be done and what is excluded. Mid-run, say what
  the reader must act on, what changed the course, and each prediction with its
  outcome. A question names the decision it unblocks and the default if unanswered
- The first line of the end is the status and what changed; then the sweep line,
  one line per residual a human must decide, and what is next. Link the
  deliverable, never paste it; go deeper into the one thing asked, never wider,
  unless something would break or rests on a false premise (`_coding/REPORT.md`)
<!-- /deliver:surface -->
