# coding-skills

## Skills

| Skill | Owns | Writes code? |
|---|---|---|
| [`coding-explore`](skills/coding-explore/SKILL.md) | Where things are, how a path works, what a change would touch | No |
| [`coding-plan`](skills/coding-plan/SKILL.md) | The shape before code exists: interfaces, data model, build order | No |
| [`coding-plan-review`](skills/coding-plan-review/SKILL.md) | A written plan drawn in every view, and its design flaws hunted before it is built | No |
| [`coding-implement`](skills/coding-implement/SKILL.md) | Producing working code | Yes |
| [`coding-debug`](skills/coding-debug/SKILL.md) | Reproducing, proving a cause, fixing minimally | Yes |
| [`coding-refactor`](skills/coding-refactor/SKILL.md) | Structure changed, behaviour identical | Yes |
| [`coding-test`](skills/coding-test/SKILL.md) | The checks that catch defects; flaky repair | Yes |
| [`coding-review`](skills/coding-review/SKILL.md) | Defects in a change, before it lands | No |
| [`coding-ship`](skills/coding-ship/SKILL.md) | Commits, history shape, PR, release notes | History and release notes only |
| [`coding-toolbox`](skills/coding-toolbox/SKILL.md) | The scripts a run wrote, kept in the host project where the next agent finds them | Helper scripts only |
| [`coding-setup`](skills/coding-setup/SKILL.md) | The ground a host gives an agent: rules, feature map, verify script and gates, audited, laid and proved | Rules, scripts and CI only |
| [`coding-garden`](skills/coding-garden/SKILL.md) | The tree's state before work starts: gate, checks, tests, docs, architecture, dead weight, dependencies, each finding routed | No |

## Shared pages

| File | What it fixes |
|---|---|
| [`skills/_coding/CONTRACT.md`](skills/_coding/CONTRACT.md) | Evidence grades, status, residual classes, the completion sweep |
| [`skills/_coding/PREDICTION.md`](skills/_coding/PREDICTION.md) | The one line registered before a run; `hit` / `miss` / `void`; the stop rule |
| [`skills/_coding/SIZING.md`](skills/_coding/SIZING.md) | How much ceremony a request is worth; when a dialogue is mandatory; the brief |
| [`skills/_coding/HANDOFF.md`](skills/_coding/HANDOFF.md) | What passes between skills, and the seven checks the receiver runs |
| [`skills/_coding/VALUES.md`](skills/_coding/VALUES.md) | The order that decides when two goods conflict, and the escape hatch |
| [`skills/_coding/ROUTING.md`](skills/_coding/ROUTING.md) | **Guidance, not binding.** Read when the owner is unclear or the work spans several |
| [`skills/_coding/REPORT.md`](skills/_coding/REPORT.md) | What a person reads: the moments a run speaks, the order at the end, proportion by tier, and why the handoff is the record |

## Registry

| File | Holds |
|---|---|
| [`coding-registry/harness.yaml`](coding-registry/harness.yaml) | Every budget and every piece of fixed vocabulary |
| [`coding-registry/capabilities.yaml`](coding-registry/capabilities.yaml) | Per skill: permission class, what it does, `not:`, and its signals |
| [`coding-registry/routes.yaml`](coding-registry/routes.yaml) | The chains that recur, with their control structure |
| [`coding-registry/fixtures.yaml`](coding-registry/fixtures.yaml) | The asks `make route` puts to a real run, and the skill each must load first, or `none` |
| [`coding-registry/slop.yaml`](coding-registry/slop.yaml) | The classes of slop, each with the check that decides it; rendered into review, read by implement |
| [`coding-registry/delivered/`](coding-registry/delivered) | The blocks copied verbatim into each `SKILL.md` that owes them |

## Reference pages

| Reference | Answers |
|---|---|
| [`coding-explore/reference/history.md`](skills/coding-explore/reference/history.md) | `-S` vs `-G`, the `..`/`...` inversion between `log` and `diff`, blame that stops lying, finding deleted code |
| [`coding-review/reference/diff-scoping.md`](skills/coding-review/reference/diff-scoping.md) | Getting the whole change set, and the commands that silently return a subset |
| [`coding-review/reference/diagram-forms.md`](skills/coding-review/reference/diagram-forms.md) | The copy-paste ASCII form for each finding a reader would otherwise reassemble |
| [`coding-review/reference/machine-authored.md`](skills/coding-review/reference/machine-authored.md) | The defect classes that concentrate in generated code, each with a runnable check |
| [`coding-ship/reference/recovery.md`](skills/coding-ship/reference/recovery.md) | What git can undo, what nothing can, and the one command that makes the difference |
| [`coding-setup/reference/templates.md`](skills/coding-setup/reference/templates.md) | A starting shape for the agent rules, the feature map, the verify script, the CI workflow, the pull request template and CODEOWNERS |
| [`coding-test/reference/oracles.md`](skills/coding-test/reference/oracles.md) | Where an expected value may come from, and the shapes that assert nothing |

## Commands

```sh
python3 -m pip install -r coding-tools/requirements.txt
make check
make drift
make route
make render
make hooks
make link
make link CLAUDE_DIR=/path/to/project/.claude/skills
make unlink
make status
```
