# Proofs — When a Check Must Hold for Every Input

## Built to fail

| Rule | Because |
|---|---|
| Write the specification first and apart from the proof; beside each theorem, `requires` and `ensures`, quote the requirement clause it encodes | The specification is the only part the checker cannot judge, so it is the part a reader audits |
| No escape hatch in what is delivered: `sorry`, `admit`, `Admitted`, `axiom`, `assume`, `#[verifier::external_body]`. In Lean, `#print axioms` on each theorem lists nothing beyond `propext`, `Classical.choice` and `Quot.sound` | Each closes the goal without showing it, and the checker still passes |

## Kept in step with the code

A model or a hand-written specification keeps passing after the code it
describes has changed, and that pass reads as a proof. Beside each check, record
the files and functions it covers and the commit at which it was last confirmed
to describe them.

| Covered code changed since that commit | Do |
|---|---|
| Nothing the check describes | Say so from the diff, not from the commit message, and move the commit forward |
| Its shape: a step split in two, a branch added, a new writer of the guarded state | Update the model from the code before re-running, never from the result. Then break the new code and see the check fail |
| The check now fails | Replay the counterexample against the real code, step by step. A step the code cannot take is a wrong model; if every step can happen, it is a bug, and the property stays |

## Evidence

The checker's run is `executed` for "the proof meets the specification". "The
specification meets the requirement" is `inspected` at best, and the report says
so, with the clauses quoted. Code outside what was proved, a model's
implementation or a hand port of extracted code, is `UNVERIFIED` until a test reaches it.
