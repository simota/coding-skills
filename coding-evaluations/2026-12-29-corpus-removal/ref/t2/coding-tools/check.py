#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from sweep import fingerprint  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "coding-tools"
RECORD = ROOT / ".verify"
TAIL = 40
JOBS = max(2, min(6, (os.cpu_count() or 2) // 2))
SLOWEST_FIRST = ("test_sweep", "test_tools", "test_install")
READS = {
    "test_install": ("Makefile", "coding-tools/githooks/pre-commit"),
    "test_session": (".claude/settings.json",),
    "test_tools": ("coding-tools/engine.py", "coding-tools/refute.py", "coding-registry/harness.yaml"),
}
PY = [sys.executable, "-B"]
SKIPPED = re.compile(r"^OK \(skipped=(\d+)\)|^FAILED \(.*skipped=(\d+)", re.M)


def changed_since() -> str:
    named = os.environ.get("CHANGE_BASE")
    for ref in [named] if named else ["origin/main", "main"]:
        found = subprocess.run(["git", "-C", str(ROOT), "merge-base", "HEAD", ref], capture_output=True, text=True)
        if found.returncode == 0:
            return found.stdout.strip()
    return named or "HEAD"


def checks() -> dict[str, list[str]]:
    tools = str(TOOLS)
    found = {
        "lint": [*PY, "-m", "ruff", "check", "--no-cache", "--quiet", tools],
        "change": [*PY, f"{tools}/sweep.py", "--notes-only", "--no-comments", "--base", changed_since()],
    }
    for path in sorted(TOOLS.glob("test_*.py")):
        found[path.stem] = [*PY, "-m", "unittest", "-q", path.stem]
    return {name: found[name] for name in (*(n for n in SLOWEST_FIRST if n in found),
                                          *(n for n in found if n not in SLOWEST_FIRST))}


def reaches(name: str) -> list[str]:
    found = {"lint": sorted(str(p.relative_to(ROOT)) for p in TOOLS.glob("*.py")), "change": []}.get(name)
    if found is None:
        found = [f"coding-tools/{name}.py", f"coding-tools/{name.removeprefix('test_')}.py", *READS.get(name, ())]
    return sorted({path for path in found if (ROOT / path).is_file()})


def tree() -> str:
    return fingerprint(ROOT)


def run(name: str, argv: list[str]) -> dict:
    started = time.monotonic()
    log = RECORD / f"{name}.log"
    try:
        done = subprocess.run(argv, cwd=TOOLS, capture_output=True, text=True, errors="replace")
        output, outcome = done.stdout + done.stderr, "passed" if done.returncode == 0 else "failed"
    except OSError as error:
        output, outcome = str(error), "failed"
    log.write_text(output, encoding="utf-8")
    skipped = SKIPPED.search(output)
    return {"outcome": outcome, "seconds": round(time.monotonic() - started, 1),
            "skipped_tests": int(next(filter(None, skipped.groups()))) if skipped else 0,
            "log": str(log.relative_to(ROOT)), "output": output}


def shown(name: str, result: dict) -> str:
    lines = result["output"].rstrip().splitlines()
    cut = f"  [{len(lines) - TAIL} earlier lines in {result['log']}]\n" if len(lines) > TAIL else ""
    return f"FAILED {name} ({result['log']})\n{cut}" + "\n".join("  " + line for line in lines[-TAIL:])


def main(argv: list[str] | None = None) -> int:
    every = checks()
    ap = argparse.ArgumentParser(
        description="Run the set's checks side by side and record each outcome against the tree it ran on.",
        epilog="Exit 0: every check of the set passed on this tree. Exit 1: a check failed, or the tree moved under the "
               "run. Exit 2: nothing ran. The record is .verify/result.json.")
    ap.add_argument("only", nargs="*", metavar="CHECK", help=f"run only these: {', '.join(every)}")
    args = ap.parse_args(argv)
    unknown = sorted(set(args.only) - set(every))
    if unknown:
        print(f"check: no check named {', '.join(unknown)}; the checks are {', '.join(every)}", file=sys.stderr)
        return 2
    RECORD.mkdir(exist_ok=True)
    (RECORD / "result.json").unlink(missing_ok=True)
    pins = run("deps", [*PY, str(TOOLS / "pins.py")])
    if pins["outcome"] != "passed":
        print(shown("deps", pins) + f"\ncheck: NOT RUN: {len(every)} checks need the pinned packages")
        return 2
    chosen = {name: command for name, command in every.items() if not args.only or name in args.only}
    started, before, results = time.monotonic(), tree(), {}
    with concurrent.futures.ThreadPoolExecutor(JOBS) as pool:
        futures = {pool.submit(run, name, command): name for name, command in chosen.items()}
        for future in concurrent.futures.as_completed(futures):
            name = futures[future]
            results[name] = future.result()
            if results[name]["outcome"] == "failed":
                print(shown(name, results[name]), flush=True)
    after = tree()
    failed = sorted(name for name, result in results.items() if result["outcome"] == "failed")
    unrun = sorted(set(every) - set(chosen))
    status = "failed" if failed else "stale" if before != after else "partial" if unrun else "passed"
    record = {"status": status, "tree": before, "tree_after": after, "not_run": unrun,
              "checks": {name: {key: value for key, value in results[name].items() if key != "output"} | {"reaches": reaches(name)}
                         for name in sorted(results)}}
    (RECORD / "result.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    skipped = sum(result["skipped_tests"] for result in results.values())
    notes = [f"{len(results) - len(failed)}/{len(every)} checks passed"]
    notes += [f"failed: {', '.join(failed)}"] if failed else []
    notes += [f"not run: {', '.join(unrun)}"] if unrun else []
    notes += [f"{skipped} tests skipped"] if skipped else []
    notes += [f"the tree changed during the run ({before} to {after}): run it again"] if before != after else []
    print(f"check: {status.upper()} on tree {before} in {time.monotonic() - started:.0f}s; " + "; ".join(notes))
    return 1 if status in ("failed", "stale") else 0


if __name__ == "__main__":
    sys.exit(main())
