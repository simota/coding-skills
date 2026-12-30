# coding-skills

## Skills

| Skill | Owns | Writes code? |
|---|---|---|
| [`coding-explore`](skills/coding-explore/SKILL.md) | Where things are, how a path works, what a change would touch | No |
| [`coding-plan`](skills/coding-plan/SKILL.md) | The shape before code exists: interfaces, data model, build order | No |
| [`coding-implement`](skills/coding-implement/SKILL.md) | Producing working code | Yes |
| [`coding-debug`](skills/coding-debug/SKILL.md) | Reproducing, proving a cause, fixing minimally | Yes |
| [`coding-test`](skills/coding-test/SKILL.md) | The checks that catch defects; flaky repair | Yes |
| [`coding-review`](skills/coding-review/SKILL.md) | Defects in a change, before it lands | No |
| [`coding-ship`](skills/coding-ship/SKILL.md) | Commits, history shape, PR, release notes | History and release notes only |
| [`coding-setup`](skills/coding-setup/SKILL.md) | The ground a host gives an agent: rules, feature map, verify script and gates, audited, laid and proved | Rules, scripts and CI only |

## Tools

| File | Does |
|---|---|
| [`coding-tools/guard.py`](coding-tools/guard.py) | Before a shell command runs: refuses `--no-verify`, asks before one that discards work or history |
| [`coding-tools/session.py`](coding-tools/session.py) | Records the commit a session starts on; runs the sweep before the session may stop |
| [`coding-tools/sweep.py`](coding-tools/sweep.py) | Fails on what a change adds: notes, hedges, debug calls, silenced tests, conflict markers, credentials, ungrounded comments, files no check reached |
| [`coding-tools/check.py`](coding-tools/check.py) | Runs every check side by side and records each outcome in `.verify/result.json`; what CI runs |
| [`coding-tools/refute.py`](coding-tools/refute.py) | Sends a claim and the code it cites to the engines that did not make it, asked to break it |
| [`coding-tools/toolbox.py`](coding-tools/toolbox.py) | Indexes and checks the helper scripts kept in a project's `.agents/toolbox` |

## Shared pages

| File | What it fixes |
|---|---|
| [`skills/_coding/CONTRACT.md`](skills/_coding/CONTRACT.md) | Evidence grades, status, residual classes, the completion sweep |
| [`skills/_coding/PREDICTION.md`](skills/_coding/PREDICTION.md) | The one line registered before a run; `hit` / `miss` / `void`; the stop rule |
| [`skills/_coding/SIZING.md`](skills/_coding/SIZING.md) | How much ceremony a request is worth; when a dialogue is mandatory; the brief |
| [`skills/_coding/HANDOFF.md`](skills/_coding/HANDOFF.md) | What passes between skills, and the six checks the receiver runs |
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

## Commands

```sh
python3 -m pip install -r coding-tools/requirements.txt
make help
```
