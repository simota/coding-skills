# ROUTING — which coding skill owns this

A request with an obvious owner calls that skill directly. This is the fallback and the ordering guide, not a gate.

## Ownership

Who may write a test: `registry/capabilities.yaml` assigns checks of the
current change to its writing skill, including retained regression cases and
characterisation nets. Keeping a check does not create a second owner.
`coding-test` owns standalone test work, broader coverage, and suite repair.
Read-only skills may run checks, but their findings do not authorise edits.

Not owned by this set: documentation and comments belong to whichever skill changes the code they
describe, which deletes a copy rather than updating it; one a garden or setup run finds standing is
`coding-refactor`'s. Anything else is said plainly, not absorbed by the nearest.

## Disambiguation

| Both plausible | Decided by |
|---|---|
| plan vs preflight | Is the plan written and decided? Not yet → plan. Written, about to be built → preflight, which never revises what it judges |
| debug vs test | A red suite is debug's until the cause is known, test's after. Diagnosing why it fails is debug; repairing tests that lie, are flaky, or assert the wrong thing is test |
| test vs toolbox | Does it assert the product's behaviour? Yes → a test, in the suite. It only gets an agent to where it can look (start, seed, reproduce, read logs) → toolbox |
| toolbox vs setup | Who is it for? One agent getting to where it can look → toolbox. Every agent and CI deciding a change is good → setup |
| garden vs setup or review | What is being judged? Whether a gate exists, laid and proved → setup. A diff before it lands → review. The tree as it stands before work starts → garden, which sends a missing gate to setup and a judgement call to the human as a Question |
| implement vs ship | Ship starts once the code is correct. Ship never fixes code to make a commit tidy |

## Chains

The chains in `registry/routes.yaml` are templates, not mandatory lifecycles.
Use only stages needed for the agreed deliverable; a skill's own reading and
checks are not extra stages. Stop when that scope is evidenced. Shipping is
included only when requested, with its permission boundary unchanged.

A chain of names expresses linear work only. Where a stage repeats until a
condition holds (`review-to-zero` and `plan-to-zero` do), the entry must carry
the stopping condition, the judge, and a hard cycle limit. **The judge is never
the skill that made the change.** Without those three, "until it is good" has no
stopping rule and the loop ends when someone gets tired.

## Rules for running a chain

- Settle the brief before the first stage. Every stage receives it whole and it does not change mid-run (`_coding/SIZING.md`)

- A stage's output is a handoff (`_coding/HANDOFF.md`), and the next stage runs the six receiver checks before starting
