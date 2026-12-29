#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import shlex
import sys

SEPARATORS = re.compile(r"^[;&|()\n]+$")
WRAPPERS = {"sudo", "env", "command", "exec", "nohup", "time", "xargs", "coproc",
            "if", "then", "elif", "else", "while", "until", "do", "!", "{"}
VALUED = {"-C", "-c", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--config-env"}
HOOKED = {"commit", "push", "merge", "rebase", "cherry-pick", "am", "pull"}


def commands(line: str) -> list[list[str]]:
    lexer = shlex.shlex(re.sub(r"\\\n", " ", line).replace("\n", " ; "), posix=True, punctuation_chars=";&|()")
    lexer.whitespace_split = True
    lexer.commenters = ""
    found: list[list[str]] = [[]]
    for word in lexer:
        if SEPARATORS.match(word):
            found.append([])
        else:
            found[-1].append(word)
    return [words for words in found if words]


def git_call(words: list[str]) -> list[str]:
    i = 0
    while i < len(words) and (words[i] in WRAPPERS or re.match(r"^\w+=", words[i])):
        i += 1
    if i == len(words) or words[i].rsplit("/", 1)[-1] != "git":
        return []
    i += 1
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in VALUED else 1
    return words[i:]


def short(args: list[str], letter: str) -> bool:
    return any(re.fullmatch(rf"-[A-Za-z]*{letter}[A-Za-z]*", a) for a in args)


def judged(words: list[str]) -> tuple[str, str] | None:
    call = git_call(words)
    if not call:
        return None
    name, args = call[0], call[1:]
    options = args[:args.index("--")] if "--" in args else args
    if name in HOOKED and "--no-verify" in options or name == "commit" and any(
            re.fullmatch(r"-[aeiopqsvz]*n\w*", a) for a in options):
        return "deny", f"git {name} skips the hook that checks this change; repair what the hook reports"
    lost = {
        "push": any(a.startswith(("--force", "--mirror", "--delete", "--prune")) for a in options)
        or short(options, "f") or short(options, "d") or any(re.match(r"[+:]\S", a) for a in args),
        "reset": "--hard" in options,
        "clean": (short(options, "f") or "--force" in options) and not (short(options, "n") or "--dry-run" in options),
        "checkout": "--" in args or "." in args or short(options, "f") or "--force" in options,
        "restore": "--staged" not in options and not short(options, "S") or "--worktree" in options or short(options, "W"),
        "stash": args[:1] in (["drop"], ["clear"]),
        "branch": short(options, "D") or "--delete" in options and "--force" in options,
        "reflog": args[:1] in (["expire"], ["delete"]),
        "filter-branch": True,
    }.get(name, False)
    return ("ask", f"git {name} here discards state that no commit may hold; a person decides") if lost else None


def verdict(line: str) -> tuple[str, str] | None:
    try:
        calls = commands(line)
    except ValueError:
        calls = [part.split() for part in re.split(r"[;&|()\n]+", line) if part.split()]
    found = []
    for words in calls:
        shell = next((i for i, w in enumerate(words) if re.fullmatch(r"(?:\S*/)?(?:ba|z|da)?sh", w)), None)
        inner = words[shell + 1:] if shell is not None else []
        nested = next((inner[i + 1] for i, w in enumerate(inner[:-1]) if re.fullmatch(r"-\w*c", w)), None)
        said = verdict(nested) if nested is not None else judged(words)
        found += [said] if said else []
    return min(found, default=None, key=lambda said: said[0] != "deny")


def main() -> int:
    try:
        event = json.load(sys.stdin)
        line = event["tool_input"]["command"] if event.get("tool_name") == "Bash" else ""
    except (ValueError, KeyError, TypeError) as error:
        print(f"guard: unreadable hook event: {error}", file=sys.stderr)
        return 2
    said = verdict(line)
    if said:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": said[0],
                                                 "permissionDecisionReason": said[1]}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
