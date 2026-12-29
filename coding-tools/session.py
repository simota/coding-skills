#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys

TOOLS = pathlib.Path(__file__).resolve().parent
EVENTS = {"PreToolUse": ("guard.py", ""), "SessionStart": ("session.py", " start"), "Stop": ("session.py", " stop")}
SETTINGS = ".claude/settings.local.json"


def git(root: str, *args: str) -> str | None:
    done = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True, errors="replace")
    return done.stdout if done.returncode == 0 else None


def dirty(root: str, base: str) -> list[str]:
    found = []
    for args in (("diff", "--name-only", "-z", "--no-renames", base), ("ls-files", "-z", "--others", "--exclude-standard")):
        found += [name for name in (git(root, *args) or "").split("\0") if name]
    return sorted(found)


def record(event: dict) -> tuple[str, pathlib.Path] | None:
    root = git(event.get("cwd") or ".", "rev-parse", "--show-toplevel")
    if root is None:
        return None
    root = root.rstrip("\n")
    kept = git(root, "rev-parse", "--path-format=absolute", "--git-path", "coding-session").rstrip("\n")
    return root, pathlib.Path(kept) / (re.sub(r"\W", "_", str(event.get("session_id"))) + ".json")


def start(event: dict) -> int:
    where = record(event)
    if where is None:
        return 0
    root, path = where
    if path.exists():
        return 0
    base = (git(root, "rev-parse", "--verify", "HEAD") or git(root, "hash-object", "-t", "tree", "/dev/null")).strip()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"base": base, "dirty": dirty(root, base)}), encoding="utf-8")
    return 0


def stop(event: dict) -> int:
    where = record(event)
    if where is None or event.get("stop_hook_active") or not where[1].exists():
        return 0
    root, path = where
    began = json.loads(path.read_text(encoding="utf-8"))
    done = subprocess.run([sys.executable, "-B", str(TOOLS / "sweep.py"), "--notes-only", "--base", began["base"],
                           "--not-mine", *began["dirty"]], cwd=root, capture_output=True, text=True, errors="replace")
    if done.returncode:
        print(json.dumps({"decision": "block", "reason": "sweep.py on what this session added:\n" + done.stdout + done.stderr}))
    return 0


def install(project: pathlib.Path) -> int:
    if not (project / ".git").exists():
        print(f"{project} is not the root of a git checkout", file=sys.stderr)
        return 1
    path = project / SETTINGS
    settings = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    hooks = settings.setdefault("hooks", {})
    for event, (tool, argument) in EVENTS.items():
        entry = {"hooks": [{"type": "command", "command": f'python3 "{TOOLS / tool}"{argument}'}]}
        entry |= {"matcher": "Bash"} if event == "PreToolUse" else {}
        if entry not in hooks.setdefault(event, []):
            hooks[event].append(entry)
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(settings, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"guard and sweep hooks are in {path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Hold a Claude Code session to the sweep: the commit and the dirty files are "
                                             "recorded at its start, and what it added since is swept when it stops.")
    ap.add_argument("command", choices=("start", "stop", "install"))
    ap.add_argument("project", nargs="?", type=pathlib.Path, help="install: the checkout whose sessions get the hooks")
    args = ap.parse_args(argv)
    if args.command == "install":
        if args.project is None:
            ap.error("install needs the project's path")
        return install(args.project.resolve())
    try:
        event = json.load(sys.stdin)
    except ValueError as error:
        print(f"session: unreadable hook event: {error}", file=sys.stderr)
        return 1
    return start(event) if args.command == "start" else stop(event)


if __name__ == "__main__":
    sys.exit(main())
