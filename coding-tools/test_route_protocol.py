#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import random
import statistics
import sys
import tempfile
import time
from unittest import mock


def event(kind, **values):
    return json.dumps({"type": kind, **values})


REQUEST = event("assistant", message={"content": [
    {"type": "tool_use", "id": "use-1", "name": "Skill", "input": {"skill": "coding-debug"}}]})
TEXT = event("assistant", message={"content": [{"type": "text", "text": "hello"}]})
SUCCESS = event("result", subtype="success", is_error=False)
CAP = event("result", subtype="error_max_turns", is_error=True)
TOOL_OK = event("user", message={"content": [
    {"type": "tool_result", "tool_use_id": "use-1", "content": "returned text", "is_error": False}]})
TOOL_BAD = event("user", message={"content": [
    {"type": "tool_result", "tool_use_id": "use-1", "content": "denied", "is_error": True}]})

STREAM_CASES = {
    "success_skill": ([REQUEST, SUCCESS], 0, "coding-debug"),
    "success_none": ([TEXT, SUCCESS], 0, "none"),
    "bounded": ([REQUEST, CAP], 1, "coding-debug"),
    "execution_error": ([REQUEST, event("result", subtype="error_during_execution", is_error=True)], 23, None),
    "unexpected_exit": ([REQUEST, SUCCESS], 23, None),
    "missing_terminal": ([REQUEST], 0, None),
    "invalid_terminal": ([REQUEST, event("result")], 0, None),
    "duplicate_terminal": ([REQUEST, SUCCESS, SUCCESS], 0, None),
    "malformed_json": (["{", REQUEST, SUCCESS], 0, None),
    "nonobject_event": (["[]", REQUEST, SUCCESS], 0, None),
    "assistant_error": ([event("assistant", error="authentication_failed", message={"content": []}), REQUEST, SUCCESS], 0, None),
    "tool_error": ([REQUEST, TOOL_BAD, SUCCESS], 0, None),
    "load_evidence": ([REQUEST, TOOL_OK, SUCCESS], 0, "coding-debug"),
    "error_cap": ([REQUEST, CAP], 23, None),
    "cost_usage": ([REQUEST, SUCCESS], 0, "coding-debug"),
}


def module_at(root):
    spec = importlib.util.spec_from_file_location("protocol_subject", root / "coding-tools" / "route.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def stub_at(root, stdout, code=0, extra=""):
    bindir = root / "bin"
    bindir.mkdir(exist_ok=True)
    stub = bindir / "claude"
    stub.write_text(f"#!{sys.executable}\nimport os, pathlib, sys\n" + extra
                    + f"sys.stdout.write({stdout!r})\nsys.stdout.flush()\nsys.exit({code!r})\n")
    stub.chmod(0o755)
    return mock.patch.dict(os.environ, {"PATH": str(bindir) + os.pathsep + os.environ.get("PATH", "")})


def source_at(root):
    skills = root / "source" / "skills"
    skill = skills / "coding-debug"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: coding-debug\ndescription: Debug an observed failure.\n---\nReproduce the failure.\n")
    fixtures = root / "fixtures.yaml"
    fixtures.write_text('- ask: "Debug the observed retry failure"\n  expect: coding-debug\n')
    return skills, fixtures


def main_call(subject, root, options=()):
    skills, fixtures = source_at(root)
    out = root / "result.json"
    stream = io.StringIO()
    with contextlib.redirect_stdout(stream), contextlib.redirect_stderr(stream):
        try:
            code = subject.main(["--skills", str(skills), "--fixtures", str(fixtures),
                                 "--out", str(out), "--jobs", "1", *options])
        except SystemExit as error:
            code = error.code
    report = json.loads(out.read_text()) if out.exists() else None
    return {"returncode": code, "report": report, "console": stream.getvalue()}


def run_case(subject, case, root):
    if case in STREAM_CASES:
        lines, code, wanted = STREAM_CASES[case]
        raw = "\n".join(lines) + "\n"
        with stub_at(root, raw, code):
            observed = subject.ask(root, "Debug the observed retry failure", None, 3)
        passed = observed["pick"] == wanted if wanted is not None else observed["pick"].startswith("error:")
        if case == "load_evidence":
            passed &= observed.get("exposure", {}).get("skill_results") == [
                {"skill": "coding-debug", "tool_succeeded": True, "returned_text_bytes": 13}]
            passed &= observed.get("exposure", {}).get("skill_body_bytes", "missing") is None
        elif case == "cost_usage":
            passed &= observed.get("cost_usd", "missing") is None and observed.get("usage", "missing") is None
        return passed, {"engine_stdout": raw, "engine_returncode": code, "observed": observed}
    if case == "first_tool":
        first = event("assistant", message={"content": [
            {"type": "tool_use", "name": "Read", "input": {"file_path": "app.py"}}]})
        observed = subject.choice([first, REQUEST])
        return observed == "tool:Read", {"observed": observed}
    if case == "timeout":
        bindir = root / "bin"
        bindir.mkdir()
        stub = bindir / "claude"
        stub.write_text("#!/bin/sh\nprintf 'partial\\n'\nprintf 'diagnostic\\n' >&2\nsleep 0.2\n")
        stub.chmod(0o755)
        with mock.patch.dict(os.environ, {"PATH": str(bindir) + os.pathsep + os.environ.get("PATH", "")}):
            observed = subject.ask(root, "task", None, 0.05)
        return (observed["pick"].startswith("error:") and observed.get("timed_out") is True
                and observed.get("stdout") == "partial\n" and observed.get("stderr") == "diagnostic\n"), observed
    if case == "missing_engine":
        with mock.patch.dict(os.environ, {"PATH": str(root)}):
            observed = subject.ask(root, "task", None, 1)
        return observed["pick"].startswith("error:") and observed.get("returncode", "missing") is None, observed
    if case == "numeric_parameters":
        results = []
        for option in ("--trials", "--jobs", "--timeout"):
            with mock.patch.object(subject, "ask") as ask, contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
                try:
                    code = subject.main([option, "0"])
                except SystemExit as error:
                    code = error.code
                results.append({"option": option, "returncode": code, "launched": ask.called})
        return all(r["returncode"] == 2 and not r["launched"] for r in results), {"observed": results}
    if case == "bad_fixtures":
        fixture = root / "invalid.yaml"
        fixture.write_text("- ask: []\n  expect: none\n")
        with mock.patch.object(subject, "ask") as ask, contextlib.redirect_stderr(io.StringIO()):
            code = subject.main(["--fixtures", str(fixture)])
        return code == 2 and not ask.called, {"returncode": code, "launched": ask.called}
    if case == "snapshot":
        skills, _ = source_at(root)
        project = root / "project"
        project.mkdir()
        subject.lay(project, skills)
        installed = project / ".claude" / "skills" / "coding-debug"
        resolved = (installed / "SKILL.md").resolve()
        (skills / "coding-debug" / "SKILL.md").write_text("changed outside the trial\n")
        observed = (installed / "SKILL.md").read_text()
        return (resolved.is_relative_to(project) and observed != "changed outside the trial\n"), {
            "resolved_inside_trial": resolved.is_relative_to(project), "installed_text_after_source_edit": observed}
    if case in ("trial_state", "seeded_order", "invalid_majority"):
        visits = root / "visits.jsonl"
        extra = (f"visits = pathlib.Path({str(visits)!r})\n"
                 "prior = visits.read_text().splitlines() if visits.exists() else []\n"
                 "marker = pathlib.Path('state-from-run')\n"
                 "with visits.open('a') as f: f.write(str(pathlib.Path.cwd()) + '\\t' + str(marker.exists()) + '\\n')\n"
                 "marker.write_text('state')\n")
        if case == "invalid_majority":
            extra += f"if not prior:\n sys.stdout.write({(REQUEST + chr(10) + SUCCESS + chr(10))!r})\n sys.exit(23)\n"
        with stub_at(root, REQUEST + "\n" + SUCCESS + "\n", extra=extra):
            observed = main_call(subject, root)
        report = observed["report"] or {}
        lines = visits.read_text().splitlines() if visits.exists() else []
        observed["visits"] = lines
        if case == "invalid_majority":
            return observed["returncode"] != 0 and report.get("invalid_trials") == 1, observed
        if case == "seeded_order":
            expected = [{"fixture_index": 0, "trial_index": i} for i in range(3)]
            random.Random(20261206).shuffle(expected)
            return report.get("seed") == 20261206 and report.get("order") == expected, observed
        runs = [r for f in report.get("fixtures", []) for r in f.get("runs", [])]
        logs = {r["trial_id"]: {"stdout": pathlib.Path(r["stdout_path"]).read_text(),
                               "stderr": pathlib.Path(r["stderr_path"]).read_text()} for r in runs}
        observed["persisted_logs"] = logs
        return (len(lines) == 3 and len(set(line.split("\t")[0] for line in lines)) == 3
                and all(line.endswith("\tFalse") for line in lines)
                and len(logs) == 3 and all("returncode" in r for r in runs)), observed
    raise ValueError(f"unregistered case {case}")


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline", type=pathlib.Path, required=True)
    parser.add_argument("--candidate", type=pathlib.Path, required=True)
    parser.add_argument("--out", type=pathlib.Path, required=True)
    args = parser.parse_args(argv)
    plan = args.candidate / "coding-evaluations" / "2026-12-06" / "route-development-cases.json"
    cases = [c["id"] for c in json.loads(plan.read_text())["cases"]]
    order = [(case, arm, repetition) for case in cases for arm in ("A", "B") for repetition in range(3)]
    random.Random(20261206).shuffle(order)
    subjects = {"A": module_at(args.baseline), "B": module_at(args.candidate)}
    records = []
    for position, (case, arm, repetition) in enumerate(order):
        started = time.monotonic()
        with tempfile.TemporaryDirectory(prefix="route-protocol-") as directory:
            try:
                passed, observed = run_case(subjects[arm], case, pathlib.Path(directory))
            except Exception as error:
                passed, observed = False, {"exception": type(error).__name__, "message": str(error)}
        records.append({"case": case, "arm": arm, "repetition": repetition, "dispatch_position": position,
                        "score": 100 if passed else 0, "elapsed_seconds": time.monotonic() - started,
                        "observed": observed})
    summary = {arm: {case: {"median": statistics.median([r["score"] for r in records if r["arm"] == arm and r["case"] == case]),
                             "scores": [r["score"] for r in records if r["arm"] == arm and r["case"] == case],
                             "seconds": [r["elapsed_seconds"] for r in records if r["arm"] == arm and r["case"] == case]}
                     for case in cases} for arm in ("A", "B")}
    result = {"kind": "deterministic protocol conformance; not a model benchmark", "seed": 20261206,
              "trials": 3, "case_manifest_sha256": hashlib.sha256(plan.read_bytes()).hexdigest(),
              "sources": {arm: hashlib.sha256((path / "coding-tools" / "route.py").read_bytes()).hexdigest()
                          for arm, path in (("A", args.baseline), ("B", args.candidate))},
              "summary": summary, "runs": records}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    for arm in ("A", "B"):
        print(arm, sum(v["median"] for v in summary[arm].values()) / len(cases),
              "failed", [case for case, values in summary[arm].items() if values["median"] < 100])
    return 0 if all(v["median"] == 100 for v in summary["B"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
