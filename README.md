# coding-skills

Checks and hooks that hold a coding agent's session to rules a machine can decide.

| File | Does |
|---|---|
| [`coding-tools/guard.py`](coding-tools/guard.py) | Before a shell command runs: refuses `--no-verify`, asks before one that discards work or history |
| [`coding-tools/session.py`](coding-tools/session.py) | Records the commit a session starts on; runs the sweep before the session may stop |
| [`coding-tools/sweep.py`](coding-tools/sweep.py) | Fails on what a change adds: notes, hedges, debug calls, silenced tests, conflict markers, credentials, ungrounded comments, files no check reached |
| [`coding-tools/check.py`](coding-tools/check.py) | Runs every check side by side and records each outcome in `.verify/result.json`; what CI runs |
| [`coding-tools/refute.py`](coding-tools/refute.py) | Sends a claim and the code it cites to the engines that did not make it, asked to break it |
| [`coding-tools/toolbox.py`](coding-tools/toolbox.py) | Indexes and checks the helper scripts kept in a project's `.agents/toolbox` |

[`coding-registry/harness.yaml`](coding-registry/harness.yaml) holds the engines `refute.py` may ask, and what it tells them.

```sh
python3 -m pip install -r coding-tools/requirements.txt
make help
```

The twelve `coding-*` skills this repository held are at commit `7755da3`.
Links that `make link` made to them are removed with `make unlink`, run on that commit.
