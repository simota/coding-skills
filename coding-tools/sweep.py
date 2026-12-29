#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import pathlib
import re
import stat
import subprocess
import sys

NOTES = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
HEDGES = re.compile(r"(?i)\b(probably|maybe|perhaps|hopefully|should work|for now|fix later|just in case|"
                    r"temporary (?:fix|hack|workaround|solution|measure|patch)|"
                    r"temporarily (?:disabled?|skip(?:ped)?|bypass(?:ed)?|ignored?|commented))\b|"
                    r"たぶん|おそらく|とりあえず|暫定|様子見|念のため|"
                    r"一旦(?:これ|この|仮|無視|無効|保留|スキップ)|(?:後|あと)で(?:直|対応|修正|実装|追加|削除|消|やる|考え)")
QUOTED = re.compile(r'`[^`]*`|"[^"]*"|“[^”]*”|「[^」]*」')
PAGE = re.compile(r"\.(md|mdx|rst|adoc|txt)$", re.I)
STRING = r""""(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'"""
DOCSTRING = r'''"""(?:\\.|[^\\])*?"""|''' + r"""'''(?:\\.|[^\\])*?'''"""
BLOCK = r"/\*.*?(?:\*/|\Z)"
MARKUP = r"<!--.*?(?:-->|\Z)"
SYNTAX = (
    (r"\.pyi?", DOCSTRING + "|" + STRING, r"#[^\n]*"),
    (r"\.(?:[cm]?[jt]sx?|go)", STRING + r"|`(?:\\.|[^`\\])*`", rf"//[^\n]*|{BLOCK}"),
    (r"\.(?:c|h|cc|cpp|cxx|hh|hpp|m|mm|java|kts?|cs|rs|swift|scala|dart|proto|scss|less)", STRING,
     rf"//[^\n]*|{BLOCK}"),
    (r"\.php", STRING, rf"//[^\n]*|#(?!\[)[^\n]*|{BLOCK}"),
    (r"\.css", STRING, BLOCK),
    (r"\.(?:html?|xml|svg)", r"(?!)", MARKUP),
    (r"\.(?:vue|svelte)", STRING, rf"(?<!:)//[^\n]*|{BLOCK}|{MARKUP}"),
    (r"\.(?:sql|lua|hs)", STRING, rf"--[^\n]*|{BLOCK}"),
    (r"", STRING, r"(?<!\S)#[^\n]*|^[ \t]*(?://|--|;)[^\n]*"),
)
HUNK = re.compile(rb"^@@ -\S+ \+(\d+)(?:,(\d+))?")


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


def added(root: pathlib.Path, base: str, path: str) -> set[int]:
    found: set[int] = set()
    raw = git(root, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", base, "--", f":(top,literal){path}")
    for line in raw.split(b"\n"):
        hunk = HUNK.match(line)
        if hunk:
            start, count = int(hunk.group(1)), int(hunk.group(2) or 1)
            found.update(range(start, start + count))
    return found


def contents(root: pathlib.Path, path: str) -> str:
    target = root / path
    try:
        mode = target.lstat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return ""
    if not stat.S_ISREG(mode):
        return ""
    raw = target.read_bytes()
    return "" if b"\0" in raw[:8192] else raw.decode("utf-8", "replace")


def readable(root: pathlib.Path, paths: set[str]) -> tuple[dict[str, str], dict[str, str]]:
    texts, unread = {}, {}
    for path in paths:
        try:
            texts[path] = contents(root, path)
        except OSError as error:
            unread[path] = error.strerror
    return texts, unread


def prose(path: str, text: str) -> list[tuple[int, str]]:
    if PAGE.search(path):
        return list(enumerate(text.split("\n"), 1))
    suffix = pathlib.PurePath(path).suffix.lower()
    strings, comments = next((s, c) for pattern, s, c in SYNTAX if not pattern or re.fullmatch(pattern, suffix))
    out = []
    for match in re.finditer(rf"(?P<comment>{comments})|{strings}", text, re.S | re.M):
        if match.group("comment"):
            first = text.count("\n", 0, match.start()) + 1
            out += enumerate(match.group("comment").split("\n"), first)
    return out


def noted(line: str) -> str | None:
    text = QUOTED.sub("", line)
    found = NOTES.search(text) or HEDGES.search(text)
    return found.group(0) if found else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="The completion sweep: every residual note or hedge this run added to a comment or a page, "
                    "and every file it wrote that carries no evidence.",
        epilog="Exit 0: swept clean. Exit 1: a note, a hedge, an unevidenced file or a file that could not be "
               "read is listed. Exit 2: nothing was swept (stderr says why). A quoted or backticked word is a "
               "mention, not a hedge. A file that was dirty before the run belongs in --not-mine.")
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
        texts, unread = readable(root, {*tracked, *untracked} - skipped)
        lines = {p: added(root, base, p) for p in tracked if p in texts}
        lines |= {p: None for p in untracked if p in texts}
        notes = [(path, number, word) for path in sorted(lines) for number, text in prose(path, texts[path])
                 if (lines[path] is None or number in lines[path]) and (word := noted(text))]
    except (OSError, Unswept) as error:
        print(f"sweep: not run: {error}", file=sys.stderr)
        return 2
    evidenced = {os.path.normpath(p) for p in args.evidenced}
    bare = sorted(set(lines) - evidenced)
    for path, number, word in notes:
        print(f"{path}:{number}: {word}")
    for path in bare:
        print(f"{path}: no evidence (name it in --evidenced once a check reached it, "
              "or in --not-mine if it was there before the run)")
    for path in sorted(unread):
        print(f"{path}: not read: {unread[path]}")
    for path in sorted(evidenced - set(lines) - set(unread)):
        print(f"{path}: named as evidenced, not written since the base")
    extent = f"swept in part, {len(unread)} not read; in the rest" if unread else "swept"
    print(f"{extent}, {len(notes)} notes; {len(lines)} changed / {len(lines) - len(bare)} evidenced")
    return 1 if notes or bare or unread else 0


if __name__ == "__main__":
    sys.exit(main())
