# PREDICTION — what was expected, written before it was known

Binding on the skills `registry/harness.yaml` names in `signature.required_of`,
the ones that edit code and run it. The completion contract grades a claim
*after* the fact; this one fixes it *before*. Both are needed: an ungraded claim
is a wish, and an unregistered expectation is unfalsifiable.

## The failure this prevents

**The prediction is the only part of a run that cannot be revised in hindsight.**
Registering it is what makes `executed` mean "the model of this code was right"
rather than "something ran and was narrated".

## The form

One line, written before the edit or the command:

```
predict: <what will be run> -> <what observable result changes>
```

## The three outcomes

Report exactly one after the run, in the same words every time.

| Outcome | Means | What follows |
|---|---|---|
| `hit` | The observation matched what was registered | The claim rests on `executed` evidence *and* on a model that predicted it |
| `miss` | It ran, and the observation differed | Say what happened instead, in one line. The change is not defended; the model is corrected |
| `void` | The prediction turned out unobservable: the command could not run, or it named something the run cannot see | Re-register one that can be observed, or record why none can |

## The stop rule

Two consecutive misses in the same area mean the model of that area is wrong,
not that the last edit was unlucky. Stop editing and go back to reading. A
third attempt made without new information is the same attempt.

Predicting a `miss` on purpose is not a `miss`: designing an observation that
would *disprove* a hypothesis, and seeing it disprove it, is the hypothesis
being tested working exactly as intended. Register which one it is.

## What a run without a prediction may claim

An `executed` grade earned with nothing registered beforehand still supports
"this ran and produced that output". It never supports "it works because
X", and never supports a cause. A causal claim with no prediction behind it
is `asserted` wearing the output of a command.

## Boundary cases

- A prediction the run makes true by construction, such as asserting on a value
  the edit just wrote, is `void`, not `hit`. It observes the edit, not its effect

- Mid-run correction is allowed and is recorded: superseding a prediction is
  written down with what prompted it. A silently replaced prediction is a `miss`
  that was renamed

- A `T0` run predicts too. Dropping the paperwork never drops the evidence,
  and one line is not paperwork
