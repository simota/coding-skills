#!/usr/bin/env python3
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import pathlib
import random
import statistics
import subprocess
import sys
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
REGISTERED = ROOT / "coding-evaluations/2026-12-06/verify-development-cases.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def worker(template, case):
    import test_setup_templates
    import test_verify_scope

    test_setup_templates.TEMPLATES = template.read_text(encoding="utf-8")
    trial = test_verify_scope.ScopeCases("test_" + case)
    result = unittest.TestResult()
    start = time.perf_counter()
    trial.run(result)
    print(json.dumps({"case": case, "score": 100 if result.wasSuccessful() else 0,
                      "elapsed_seconds": time.perf_counter() - start,
                      "failures": [error for _, error in result.failures],
                      "errors": [error for _, error in result.errors],
                      "observations": getattr(trial, "observations", [])}, ensure_ascii=False))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Replay the registered verify asset cases; no model calls.")
    parser.add_argument("--baseline", type=pathlib.Path)
    parser.add_argument("--candidate", type=pathlib.Path)
    parser.add_argument("--out", type=pathlib.Path)
    parser.add_argument("--cases", type=pathlib.Path, default=REGISTERED)
    parser.add_argument("--worker", type=pathlib.Path)
    parser.add_argument("--case")
    args = parser.parse_args(argv)
    if args.worker:
        if not args.case:
            parser.error("--worker requires --case")
        return worker(args.worker, args.case)
    if not args.baseline or not args.candidate or not args.out:
        parser.error("--baseline, --candidate and --out are required")
    sources = {"A": args.baseline.resolve(strict=True), "B": args.candidate.resolve(strict=True)}
    plan = json.loads(args.cases.read_text())
    schedule = [{"case": c["id"], "condition": k, "repeat": n + 1}
                for c in plan["cases"] for k in sources for n in range(plan["repeats"])]
    random.Random(plan["seed"]).shuffle(schedule)
    args.out.mkdir(parents=True, exist_ok=False)
    frozen = {}
    for i, (condition, source) in enumerate(sources.items()):
        frozen[condition] = args.out / f"input-{i + 1}.txt"
        frozen[condition].write_bytes(source.read_bytes())
    provenance = {"kind": "deterministic_asset_comparison_not_agent_evaluation",
                  "created_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  "python": sys.version, "seed": plan["seed"], "trials_per_case": plan["repeats"],
                  "inputs": {k: {"path": str(v), "sha256": digest(v)} for k, v in frozen.items()},
                  "probe_sha256": digest(ROOT / "coding-tools/test_verify_scope.py"),
                  "fixture_sha256": digest(ROOT / "coding-tools/test_setup_templates.py"),
                  "runner_sha256": digest(pathlib.Path(__file__)),
                  "registration_sha256": digest(args.cases), "schedule": schedule}
    (args.out / "schedule.json").write_text(json.dumps(provenance, indent=2) + "\n")
    records = []
    for index, item in enumerate(schedule):
        argv = [sys.executable, str(pathlib.Path(__file__).resolve()), "--worker",
                str(frozen[item["condition"]].resolve()), "--case", item["case"]]
        start = time.perf_counter()
        try:
            run = subprocess.run(argv, capture_output=True, text=True, timeout=30)
            result = json.loads(run.stdout) if run.returncode == 0 else {
                "score": 0, "error": "worker failed", "returncode": run.returncode}
            result["worker_stderr"] = run.stderr
        except (subprocess.TimeoutExpired, json.JSONDecodeError) as error:
            result = {"score": 0, "error": str(error)}
        records.append({"sequence": index + 1, **item, **result,
                        "worker_elapsed_seconds": time.perf_counter() - start})
        (args.out / "trials.json").write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n")
    summary = {}
    for condition in sources:
        case_scores = []
        cases = {}
        for case in [c["id"] for c in plan["cases"]]:
            rows = [r for r in records if r["condition"] == condition and r["case"] == case]
            scores = [r["score"] for r in rows]
            elapsed = [r["elapsed_seconds"] for r in rows if "elapsed_seconds" in r]
            median = statistics.median(scores)
            case_scores.append(median)
            cases[case] = {"scores": scores, "median": median, "min": min(scores), "max": max(scores),
                           "elapsed_median": statistics.median(elapsed) if elapsed else None,
                           "elapsed_min": min(elapsed) if elapsed else None,
                           "elapsed_max": max(elapsed) if elapsed else None}
        summary[condition] = {"mean_case_median": statistics.mean(case_scores), "cases": cases}
    summary["cost_gate"] = all(
        summary["B"]["cases"][case]["elapsed_median"] is not None and
        summary["A"]["cases"][case]["elapsed_median"] is not None and
        summary["B"]["cases"][case]["elapsed_median"] <=
        summary["A"]["cases"][case]["elapsed_median"] * 3 + .250
        for case in summary["A"]["cases"])
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps({"A": summary["A"]["mean_case_median"],
                      "B": summary["B"]["mean_case_median"], "trials": len(records),
                      "cost_gate": summary["cost_gate"]}))
    return 0 if summary["B"]["mean_case_median"] == 100 and summary["cost_gate"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
