#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import pathlib
import re
import subprocess
import sys

NOTES = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
HEDGES = re.compile(r"(?i)\b(probably|maybe|perhaps|hopefully|should work|for now|fix later|just in case|"
                    r"temporary|temporarily)\b|たぶん|おそらく|とりあえず|一旦|暫定|後で|様子見|念のため")
QUOTED = re.compile(r'`[^`]*`|"[^"]*"|“[^”]*”|「[^」]*」')
PAGE = re.compile(r"\.(md|mdx|rst|adoc|txt)$", re.I)
COMMENT = re.compile(r"(?:^|\s)(#|//|/\*|\*|--|<!--|;)(?=[\s!:A-Z]|$).*")
HUNK = re.compile(rb"^@@ -\S+ \+(\d+)")


class Unswept(RuntimeError):
    pass


def git(root: pathlib.Path, *args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode:
        raise Unswept(done.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return done.stdout


def names(raw: bytes) -> list[str]:
    return [os.fsdecode(name) for name in raw.split(b"\0") if name]


def written(root: pathlib.Path, base: str) -> tuple[list[str], list[str]]:
    tracked = names(git(root, "diff", "--name-only", "-z", "--no-renames", base, "--"))
    untracked = names(git(root, "ls-files", "-z", "--others", "--exclude-standard"))
    return tracked, untracked


def added(root: pathlib.Path, base: str, path: str) -> list[tuple[int, str]]:
    out, number = [], 0
    raw = git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", base, "--", f":(top,literal){path}")
    for line in raw.split(b"\n"):
        hunk = HUNK.match(line)
        if hunk:
            number = int(hunk.group(1))
        elif number and line.startswith(b"+"):
            out.append((number, line[1:].decode("utf-8", "replace")))
            number += 1
    return out


def whole(root: pathlib.Path, path: str) -> list[tuple[int, str]]:
    target = root / path
    if target.is_symlink() or not target.is_file():
        return []
    raw = target.read_bytes()
    if b"\0" in raw[:8192]:
        return []
    return list(enumerate(raw.decode("utf-8", "replace").splitlines(), 1))


def noted(path: str, line: str) -> str | None:
    text = QUOTED.sub("", line)
    if not PAGE.search(path):
        comment = COMMENT.search(text)
        if not comment:
            return None
        text = comment.group(0)
    found = NOTES.search(text) or HEDGES.search(text)
    return found.group(0) if found else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="The completion sweep: every residual note or hedge this run added to a comment or a page, "
                    "and every file it wrote that carries no evidence.",
        epilog="Exit 0: swept clean. Exit 1: a note, a hedge or an unevidenced file is listed. Exit 2: nothing was "
               "swept (stderr says why). A quoted or backticked word is a mention, not a hedge.")
    ap.add_argument("--base", default="HEAD", help="the commit the run started on (default HEAD)")
    ap.add_argument("--evidenced", nargs="*", default=[], metavar="PATH",
                    help="files a check that ran reached, relative to the repository root")
    ap.add_argument("--not-mine", nargs="*", default=[], metavar="PATH", help="files already dirty when the run started")
    args = ap.parse_args(argv)
    try:
        root = pathlib.Path(os.fsdecode(git(pathlib.Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))
        base = git(root, "rev-parse", "--verify", "--end-of-options", f"{args.base}^{{tree}}").decode().strip()
        tracked, untracked = written(root, base)
        skipped = {os.path.normpath(p) for p in args.not_mine}
        lines = {p: added(root, base, p) for p in tracked if p not in skipped}
        lines |= {p: whole(root, p) for p in untracked if p not in skipped}
    except (OSError, Unswept) as error:
        print(f"sweep: not run: {error}", file=sys.stderr)
        return 2
    notes = [(path, number, word) for path in sorted(lines) for number, text in lines[path]
             if (word := noted(path, text))]
    evidenced = {os.path.normpath(p) for p in args.evidenced}
    bare = sorted(set(lines) - evidenced)
    for path, number, word in notes:
        print(f"{path}:{number}: {word}")
    for path in bare:
        print(f"{path}: no evidence")
    for path in sorted(evidenced - set(lines)):
        print(f"{path}: named as evidenced, not written since the base")
    print(f"swept, {len(notes)} notes; {len(lines)} changed / {len(lines) - len(bare)} evidenced")
    return 1 if notes or bare else 0


if __name__ == "__main__":
    sys.exit(main())
