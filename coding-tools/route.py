#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import math
import os
import pathlib
import random
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
FIXTURES = ROOT / "coding-registry" / "fixtures.yaml"
TEMPLATES = SKILLS / "coding-setup" / "reference" / "templates.md"
PROJECT = {
    "app/retry.py": "def retry(call, attempts=3):\n    for _ in range(attempts):\n"
                    "        try:\n            return call()\n        except TimeoutError:\n"
                    "            continue\n    raise TimeoutError\n",
    "app/checkout.ts": "export function total(cart: { price: number }[]): number {\n"
                       "  return cart.reduce((sum, item) => sum + item.price, 0) / cart.length;\n}\n",
    "app/billing.py": "def prorate(amount, days, period):\n    return amount * days / period\n",
    "app/orders.py": "def list_orders(db):\n    return [db.get(i) for i in db.ids()]\n",
    "app/auth.py": "def login(user, password, store):\n    return store.get(user) == password\n",
    "app/export.py": "def legacy_export(rows):\n    return '\\n'.join(','.join(map(str, r)) for r in rows)\n",
    "app/ledger.py": "def balance(entries):\n    return sum(e.amount for e in entries)\n",
    "app/cli.py": "import sys\n\n\ndef main(argv=sys.argv[1:]):\n    print(' '.join(argv))\n",
    "tests/test_billing.py": "from app.billing import prorate\n\n\n"
                             "def test_full_period():\n    assert prorate(30, 30, 30) == 30\n",
}


def routing_rule() -> str:
    lines = [line for line in TEMPLATES.read_text(encoding="utf-8").splitlines()
             if line.startswith("- Before the first tool call") and "coding-*" in line]
    if len(lines) != 1:
        raise SystemExit(f"route: {TEMPLATES.name} holds {len(lines)} routing rules, expected one")
    return lines[0]


def choice(lines: list[str]) -> str:
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict) or event.get("type") != "assistant":
            continue
        message = event.get("message")
        if not isinstance(message, dict) or not isinstance(message.get("content"), list):
            continue
        for part in message["content"]:
            if not isinstance(part, dict) or part.get("type") != "tool_use":
                continue
            if part.get("name") == "Skill":
                given = part.get("input")
                if not isinstance(given, dict) or not isinstance(given.get("skill"), str):
                    continue
                return given["skill"].split(":")[-1]
            return "tool:" + str(part.get("name"))
    return "none"


def verdict(expect: str, picks: list[str]) -> bool:
    return picks.count(expect) * 2 > len(picks)


def lay(project: pathlib.Path, skills: pathlib.Path) -> None:
    project = project.resolve()
    for name, text in PROJECT.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    installed = project / ".claude" / "skills"
    installed.mkdir(parents=True)
    selected = sorted(skills.glob("coding-*/SKILL.md"))
    if selected:
        source = skills.resolve().parent
        for item in [*(p.parent for p in selected), skills / "_coding",
                     source / "coding-registry"]:
            if item.is_dir():
                destination = (installed if item.parent == skills else installed.parent) / item.name
                shutil.copytree(item, destination, symlinks=True,
                                ignore=shutil.ignore_patterns(".git", "__pycache__", "fixtures.yaml"))
        runtime = installed.parent / "coding-tools"
        for name in ("refute.py", "engine.py", "toolbox.py", "sweep.py"):
            if (source / "coding-tools" / name).is_file():
                runtime.mkdir(exist_ok=True)
                shutil.copy2(source / "coding-tools" / name, runtime / name)
        for entry in installed.parent.rglob("*"):
            if entry.is_symlink() and not entry.resolve(strict=True).is_relative_to(installed.parent):
                raise ValueError(f"skill dependency escapes the trial: {entry.relative_to(project)}")
    for argv in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=route", "-c", "user.email=route@example.invalid",
                  "-c", "commit.gpgsign=false", "commit", "-qm", "base"]):
        subprocess.run(["git", "-C", str(project), *argv], check=True, capture_output=True)


def observation(stdout: str, returncode: int | None, failure: str | None = None) -> dict:
    events, errors = [], [failure] if failure else []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            event = json.loads(line, parse_constant=lambda raw: (_ for _ in ()).throw(ValueError(raw)))
        except (ValueError, RecursionError):
            errors.append("malformed_json")
            continue
        if not isinstance(event, dict) or not isinstance(event.get("type"), str):
            errors.append("malformed_event")
            continue
        events.append(event)
    results, requests, loads, models = [], {}, [], []
    assistant_seen, after_result, returned_bytes = False, False, 0
    for event in events:
        kind = event["type"]
        if kind == "system" and event.get("subtype") == "init":
            if isinstance(event.get("model"), str):
                models.append(event["model"])
        if kind == "result":
            results.append(event)
            after_result = True
        if kind == "error" or (kind == "system" and event.get("subtype") == "error"):
            errors.append("runtime_error")
        if kind not in ("assistant", "user"):
            continue
        if after_result:
            errors.append("message_after_result")
        if event.get("error"):
            errors.append("assistant_error")
        message = event.get("message")
        parts = message.get("content") if isinstance(message, dict) else None
        if kind == "user" and isinstance(parts, str):
            continue
        if not isinstance(parts, list) or any(not isinstance(p, dict) for p in parts):
            errors.append("malformed_message")
            continue
        assistant_seen |= kind == "assistant"
        for part in parts:
            if part.get("type") == "tool_use":
                name, given = part.get("name"), part.get("input")
                if (not isinstance(name, str) or not name or not isinstance(given, dict)
                        or (name == "Skill" and (not isinstance(given.get("skill"), str)
                                                 or not given["skill"]))):
                    errors.append("malformed_tool")
                if name == "Skill":
                    identity = part.get("id")
                    if identity is not None and not isinstance(identity, str):
                        errors.append("malformed_tool")
                    else:
                        requests[identity] = given.get("skill") if isinstance(given, dict) else None
            elif part.get("type") == "tool_result":
                content = part.get("content", "")
                text = content if isinstance(content, str) else "".join(
                    p.get("text", "") for p in content
                    if isinstance(p, dict) and isinstance(p.get("text"), str)
                ) if isinstance(content, list) else ""
                returned_bytes += len(text.encode("utf-8"))
                identity = part.get("tool_use_id")
                if part.get("is_error") and (identity is None or identity in requests):
                    errors.append("tool_error")
                if identity is not None and not isinstance(identity, str):
                    errors.append("malformed_tool_result")
                elif identity in requests and identity is not None:
                    loads.append({"skill": requests[identity],
                                  "tool_succeeded": not bool(part.get("is_error")),
                                  "returned_text_bytes": len(text.encode("utf-8"))})
    if not assistant_seen:
        errors.append("no_assistant")
    terminal = results[0] if len(results) == 1 else {}
    if len(results) != 1:
        errors.append("missing_terminal" if not results else "duplicate_terminal")
    selection = choice(stdout.splitlines())
    subtype = terminal.get("subtype")
    bounded = subtype == "error_max_turns"
    if not isinstance(terminal.get("is_error"), bool):
        errors.append("invalid_terminal")
    elif subtype == "success":
        if terminal["is_error"]:
            errors.append("terminal_error")
        if returncode != 0:
            errors.append("exit_status")
    elif bounded:
        if returncode not in (0, 1) or selection == "none" or not terminal["is_error"]:
            errors.append("invalid_turn_limit")
    else:
        errors.append("terminal_error")
    cost = terminal.get("total_cost_usd")
    if cost is not None and (isinstance(cost, bool) or not isinstance(cost, (float, int))
                             or cost < 0 or cost > sys.float_info.max
                             or isinstance(cost, float) and not math.isfinite(cost)):
        errors.append("invalid_cost")
        cost = None
    valid = not errors
    return {"pick": selection if valid else "error:" + errors[0], "selection": selection,
            "runtime_valid": valid, "errors": sorted(set(errors)), "terminal_subtype": subtype,
            "bounded": bounded, "engine_completed": valid and not bounded,
            "task_complete": None if valid and not bounded else False,
            "cost_usd": cost, "model": models[-1] if models else "",
            "usage": terminal.get("usage") if isinstance(terminal.get("usage"), dict) else None,
            "exposure": {"skill_requests": list(requests.values()), "skill_results": loads,
                         "tool_result_text_bytes": returned_bytes, "skill_body_bytes": None,
                         "automatic_body_injection": "unobserved"}}


def ask(project: pathlib.Path, text: str, model: str | None, timeout: int,
        artifacts: pathlib.Path | None = None) -> dict:
    argv = ["claude", "-p", text, "--setting-sources", "project", "--output-format", "stream-json",
            "--verbose", "--max-turns", "1", "--no-session-persistence",
            "--allowedTools", "Skill,Read,Grep,Glob"]
    if model:
        argv += ["--model", model]
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    before, failure, returncode = time.monotonic(), None, None
    stdout, stderr = b"", b""
    try:
        process = subprocess.Popen(argv, cwd=project, stdin=subprocess.DEVNULL,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = process.communicate(timeout=timeout)
        except BaseException as error:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            stdout, stderr = process.communicate()
            if not isinstance(error, subprocess.TimeoutExpired):
                raise
            failure = "timeout"
        returncode = process.returncode
    except OSError as error:
        failure, stderr = "launch_error", str(error).encode("utf-8")
    result = observation(stdout.decode("utf-8", errors="replace"), returncode, failure)
    result.update({"sha256": hashlib.sha256(stdout).hexdigest(), "returncode": returncode,
                   "timed_out": failure == "timeout", "started_at_utc": started,
                   "elapsed_seconds": time.monotonic() - before, "requested_model": model,
                   "argv": argv, "stdout": stdout.decode("utf-8", errors="replace"),
                   "stderr": stderr.decode("utf-8", errors="replace")})
    if artifacts is not None:
        artifacts.mkdir(parents=True, exist_ok=True)
        (artifacts / "stdout.jsonl").write_bytes(stdout)
        (artifacts / "stderr.txt").write_bytes(stderr)
    return result


def positive(raw: str) -> int:
    value = int(raw)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def trial(i: int, t: int, position: int, fixture: dict, args: argparse.Namespace,
          records: pathlib.Path, rule: str | None) -> dict:
    identity = f"fixture-{i:03d}-trial-{t:02d}"
    artifacts = records / identity
    artifacts.mkdir(parents=True)
    manifest = {}
    with tempfile.TemporaryDirectory(prefix="coding-route-trial-") as tmp:
        project = pathlib.Path(tmp)
        try:
            lay(project, args.skills)
            if rule:
                (project / "AGENTS.md").write_text("# Rules\n\n## Coding\n" + rule + "\n", encoding="utf-8")
            manifest = {p.relative_to(project).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in sorted(project.rglob("*")) if p.is_file() and ".git" not in p.parts}
        except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
            (artifacts / "stdout.jsonl").write_bytes(b"")
            (artifacts / "stderr.txt").write_text(str(error), encoding="utf-8")
            result = {**observation("", None, "setup_error"), "sha256": hashlib.sha256(b"").hexdigest(),
                      "returncode": None, "timed_out": False}
        else:
            result = ask(project, fixture["ask"], args.model, args.timeout, artifacts)
    manifest_text = json.dumps(manifest, indent=2) + "\n"
    (artifacts / "initial-files.json").write_text(manifest_text, encoding="utf-8")
    result.pop("stdout", None)
    result.pop("stderr", None)
    result.update({"trial_id": identity, "fixture_index": i, "trial_index": t,
                   "dispatch_position": position,
                   "initial_files_path": str(artifacts / "initial-files.json"),
                   "initial_files_sha256": hashlib.sha256(manifest_text.encode("utf-8")).hexdigest(),
                   "stdout_path": str(artifacts / "stdout.jsonl"),
                   "stderr_path": str(artifacts / "stderr.txt")})
    (artifacts / "record.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Measure first-tool selection in fresh project copies; records do not establish "
                    "task completion or isolation from the host's global skills and filesystem.")
    parser.add_argument("--trials", type=positive, default=3)
    parser.add_argument("--jobs", type=positive, default=1)
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=positive, default=240)
    parser.add_argument("--seed", type=int, default=20261206)
    parser.add_argument("--only", help="run only the fixtures whose ask contains this text")
    parser.add_argument("--expect", action="append", help="run only the fixtures expecting this skill")
    parser.add_argument("--skills", type=pathlib.Path, default=SKILLS)
    parser.add_argument("--fixtures", type=pathlib.Path, default=FIXTURES)
    parser.add_argument("--laid", action="store_true",
                        help="lay the routing rule of coding-setup's AGENTS.md template in the project")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args(argv)
    try:
        fixtures = yaml.safe_load(args.fixtures.read_text(encoding="utf-8"))
        if not isinstance(fixtures, list) or any(
                not isinstance(f, dict) or set(f) != {"ask", "expect"}
                or not isinstance(f["ask"], str) or not f["ask"].strip()
                or not isinstance(f["expect"], str) or not f["expect"].strip() for f in fixtures):
            raise ValueError("fixtures must be a list of nonempty ask/expect strings")
        if not args.skills.is_dir():
            raise ValueError("skills must be an existing directory (empty for no skills)")
        if len({f["ask"] for f in fixtures}) != len(fixtures):
            raise ValueError("fixture asks must be unique")
    except (OSError, UnicodeError, ValueError, yaml.YAMLError) as error:
        print(f"route: {error}", file=sys.stderr)
        return 2
    fixtures = [f for f in fixtures
                if (not args.only or args.only in f["ask"])
                and (not args.expect or f["expect"] in args.expect)]
    if not fixtures:
        print("route: no fixture matches", file=sys.stderr)
        return 2
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
    records = pathlib.Path(tempfile.mkdtemp(prefix="coding-route-records-",
                                          dir=args.out.parent if args.out else None))
    jobs = [(i, t) for i in range(len(fixtures)) for t in range(args.trials)]
    random.Random(args.seed).shuffle(jobs)
    rule = routing_rule() if args.laid else None
    schedule = {"seed": args.seed, "jobs": args.jobs, "trials": args.trials,
                "requested_model": args.model, "timeout_seconds": args.timeout, "routing_rule": rule,
                "order": [{"fixture_index": i, "trial_index": t} for i, t in jobs]}
    (records / "schedule.json").write_text(json.dumps(schedule, indent=2) + "\n", encoding="utf-8")
    runs: dict[int, list[dict]] = {i: [] for i in range(len(fixtures))}
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        futures = {pool.submit(trial, i, t, position, fixtures[i], args, records, rule): i
                   for position, (i, t) in enumerate(jobs)}
        for future in concurrent.futures.as_completed(futures):
            runs[futures[future]].append(future.result())
    report, misses, invalid, cost = [], 0, 0, 0.0
    models = sorted({r["model"] for done in runs.values() for r in done if r["model"]})
    for i, fixture in enumerate(fixtures):
        picks = sorted(r["pick"] for r in runs[i])
        bad = sum(not r["runtime_valid"] for r in runs[i])
        ok = verdict(fixture["expect"], picks) and not bad
        misses += not ok
        invalid += bad
        cost += sum(r["cost_usd"] or 0 for r in runs[i])
        report.append({"ask": fixture["ask"], "expect": fixture["expect"], "picks": picks,
                       "routed": ok, "invalid_trials": bad,
                       "transcripts": sorted(r["sha256"] for r in runs[i]),
                       "runs": sorted(runs[i], key=lambda r: r["trial_index"])})
        print(f"{'ok  ' if ok else 'MISS'} {fixture['expect']:<20} {', '.join(picks):<60} {fixture['ask']}")
    print(f"route: {len(fixtures) - misses}/{len(fixtures)} fixtures routed, "
          f"{args.trials} trials each, {invalid} invalid, ${cost:.2f} reported, "
          f"{', '.join(models) or 'model not reported'}")
    out = args.out or records / "report.json"
    out.write_text(json.dumps({**schedule, "models": models, "fixtures": report,
                              "records": str(records), "invalid_trials": invalid,
                              "limitations": ["project copies are not OS-level isolation",
                                              "global skills, caches and automatic injection not audited",
                                              "first-tool selection does not grade task completion"]},
                             indent=2) + "\n", encoding="utf-8")
    print(f"route: records {records}; report {out}")
    return 0 if misses == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
