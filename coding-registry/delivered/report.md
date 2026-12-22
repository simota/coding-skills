- Finish with this skill's sweep: `sweep.py --base <commit the run started on>
  --evidenced <files a check that ran reached>` lists each note, hedge and unevidenced
  file the run left. Fix each or report it as a residual, and report its last line
- `DONE` needs every criterion met, the sweep at exit 0, the full suite green or delegated
  to a required CI check where code changed, and no `UNVERIFIED`, `BLOCKED` or `DEFERRED`
  residual; else `PARTIAL` or `BLOCKED`. A residual is reported, never noted in the tree,
  and no page is written to say what the code says (`_coding/CONTRACT.md`)
