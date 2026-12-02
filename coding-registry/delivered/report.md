- Grade every claim: `executed` (it was run) supports completion;
  `inspected` (read back) only where nothing could be run and the entry says
  why; `asserted` never does. The unit is the file written to: each carries
  a grade or sits in the residuals as `UNVERIFIED`, and a file in neither is how
  an unverified change leaves
- `status`: `DONE` (every criterion met, every file evidenced, zero
  `UNVERIFIED`, `BLOCKED` or `DEFERRED` residuals) / `PARTIAL` / `BLOCKED` (say what was tried)
- Every residual is `BLOCKED` / `OUT-OF-SCOPE` / `DEFERRED` / `UNVERIFIED`
  and appears in the handoff's `open` (a `T0`: in its line), and only there:
  no `TODO`, `FIXME`, `#TODO(agent):` or "later" note is written into code or a document
- Never omit the sweep: no residual note and no hedge ("probably", "for now",
  「暫定」, 「とりあえず」) in this run's diff, files written against files evidenced
  (`swept, 0 notes; 7 changed / 7 evidenced`). While either fails the status
  is not `DONE` (`_coding/CONTRACT.md`)
