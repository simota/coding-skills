#!/usr/bin/env python3
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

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
        if event.get("type") != "assistant":
            continue
        for part in event.get("message", {}).get("content", []):
            if part.get("type") != "tool_use":
                continue
            if part.get("name") == "Skill":
                return str(part.get("input", {}).get("skill", "")).split(":")[-1]
            return "tool:" + str(part.get("name"))
    return "none"


def verdict(expect: str, picks: list[str]) -> bool:
    return picks.count(expect) * 2 > len(picks)


def lay(project: pathlib.Path, skills: pathlib.Path) -> None:
    for name, text in PROJECT.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    installed = project / ".claude" / "skills"
    installed.mkdir(parents=True)
    for skill in sorted(skills.glob("coding-*/SKILL.md")):
        (installed / skill.parent.name).symlink_to(skill.parent.resolve())
    for argv in (["init", "-q"], ["add", "-A"],
                 ["-c", "user.name=route", "-c", "user.email=route@example.invalid",
                  "commit", "-qm", "base"]):
        subprocess.run(["git", "-C", str(project), *argv], check=True, capture_output=True)


def ask(project: pathlib.Path, text: str, model: str | None, timeout: int) -> dict:
    argv = ["claude", "-p", text, "--setting-sources", "project", "--output-format", "stream-json",
            "--verbose", "--max-turns", "1", "--no-session-persistence",
            "--allowedTools", "Skill,Read,Grep,Glob"]
    if model:
        argv += ["--model", model]
    try:
        run = subprocess.run(argv, cwd=project, stdin=subprocess.DEVNULL, capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        return {"pick": "error:timeout", "sha256": "", "cost_usd": 0.0, "model": ""}
    lines = run.stdout.splitlines()
    cost, model = 0.0, ""
    for line in lines:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "result":
            cost = float(event.get("total_cost_usd") or 0.0)
        if event.get("type") == "system" and event.get("subtype") == "init":
            model = str(event.get("model") or "")
    pick = choice(lines)
    if pick == "none" and not any('"type":"assistant"' in line.replace(" ", "") for line in lines):
        pick = "error:" + (run.stderr.strip().splitlines() or ["no output"])[-1][:120]
    return {"pick": pick, "sha256": hashlib.sha256(run.stdout.encode("utf-8")).hexdigest(),
            "cost_usd": cost, "model": model}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Put every routing fixture to a real Claude Code run that has only this set "
                    "installed, and report the skill each one picks first.")
    parser.add_argument("--trials", type=int, default=3)
    parser.add_argument("--jobs", type=int, default=6)
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--only", help="run only the fixtures whose ask contains this text")
    parser.add_argument("--expect", action="append", help="run only the fixtures expecting this skill")
    parser.add_argument("--skills", type=pathlib.Path, default=SKILLS)
    parser.add_argument("--fixtures", type=pathlib.Path, default=FIXTURES)
    parser.add_argument("--laid", action="store_true",
                        help="lay the routing rule of coding-setup's AGENTS.md template in the project")
    parser.add_argument("--out", type=pathlib.Path)
    args = parser.parse_args(argv)
    fixtures = [f for f in yaml.safe_load(args.fixtures.read_text(encoding="utf-8"))
                if (not args.only or args.only in f["ask"])
                and (not args.expect or f["expect"] in args.expect)]
    if not fixtures:
        print("route: no fixture matches", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(prefix="coding-route-") as tmp:
        project = pathlib.Path(tmp)
        lay(project, args.skills)
        if args.laid:
            (project / "AGENTS.md").write_text("# Rules\n\n## Coding\n" + routing_rule() + "\n", encoding="utf-8")
        jobs = [(i, t) for i in range(len(fixtures)) for t in range(args.trials)]
        runs: dict[int, list[dict]] = {i: [] for i in range(len(fixtures))}
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
            futures = {pool.submit(ask, project, fixtures[i]["ask"], args.model, args.timeout): i
                       for i, _ in jobs}
            for future in concurrent.futures.as_completed(futures):
                runs[futures[future]].append(future.result())
    report, misses, cost = [], 0, 0.0
    models = sorted({r["model"] for done in runs.values() for r in done if r["model"]})
    for i, fixture in enumerate(fixtures):
        picks = sorted(r["pick"] for r in runs[i])
        ok = verdict(fixture["expect"], picks)
        misses += not ok
        cost += sum(r["cost_usd"] for r in runs[i])
        report.append({"ask": fixture["ask"], "expect": fixture["expect"], "picks": picks,
                       "routed": ok, "transcripts": sorted(r["sha256"] for r in runs[i])})
        print(f"{'ok  ' if ok else 'MISS'} {fixture['expect']:<20} {', '.join(picks):<60} {fixture['ask']}")
    print(f"route: {len(fixtures) - misses}/{len(fixtures)} fixtures routed, "
          f"{args.trials} trials each, ${cost:.2f}, {', '.join(models) or 'model not reported'}")
    if args.out:
        args.out.write_text(json.dumps({"trials": args.trials, "models": models,
                                        "fixtures": report}, indent=2) + "\n", encoding="utf-8")
    return 0 if misses == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
