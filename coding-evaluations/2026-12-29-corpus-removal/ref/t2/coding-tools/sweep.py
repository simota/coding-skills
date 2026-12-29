#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import stat
import subprocess
import sys

NOTES = re.compile(r"\b(TODO|FIXME|XXX|HACK)\b")
HEDGES = re.compile(r"(?i)\b(probably|maybe|perhaps|hopefully|should work|for now|fix later|just in case|"
                    r"temporary|temporarily)\b|たぶん|おそらく|とりあえず|一旦|暫定|後で|様子見|念のため")
QUOTED = re.compile(r'`[^`]*`|"[^"]*"|“[^”]*”|「[^」]*」')
ORDINARY = re.compile(r"[Tt]emporary (file|director|dir|folder|variable|buffer)")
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
LEFTOVERS = tuple((re.compile(suffix), re.compile(pattern, re.M)) for suffix, pattern in (
    (r"\.pyi?", r"\bbreakpoint\(\)|\b(?:i?pdb|pudb)\.set_trace\(\)"),
    (r"\.pyi?", r"@(?:pytest\.mark|unittest)\.skip\b|\bself\.skipTest\("),
    (r"\.(?:[cm]?[jt]sx?|vue|svelte)", r"^[ \t]*debugger\b"),
    (r"\.(?:[cm]?[jt]sx?)", r"\b(?:describe|it|test)\.(?:only|skip)\(|(?<![\w.$])(?:fdescribe|fit|xdescribe|xit)\("),
    (r"\.rb", r"\bbinding\.(?:pry|irb)\b|\bbyebug\b"),
    (r"\.rs", r"\bdbg!\(|#\[ignore\b"),
    (r"\.go", r"\b[tb]\.Skip(?:f|Now)?\("),
    (r"\.(?:java|kts?)", r"@(?:Disabled|Ignore)\b"),
))
CONFLICT = re.compile(r"^(?:<{7}|>{7}) \S")
SECRETS = (
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "an AWS access key id"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b"), "a GitHub token"),
)
GROUNDED = re.compile(
    r"https?://|(?<!\w)#\d+\b|\b[A-Z][A-Z0-9]+-\d+\b|\bRFC ?\d+\b|\bSPDX-|\bcopyright\b|\blicen[cs]ed?\b|"
    r"\b(?:noqa|nosec|pragma|pylint|mypy|pyright|ruff|isort|fmt|yapf|eslint|prettier|biome|istanbul|c8|nolint|"
    r"shellcheck|coding)\b\s*[:=-]|\bnoqa\b|\btype: *ignore\b|@ts-|^//go:|^// ?\+build\b|^/// *<", re.I)
HUNK = re.compile(rb"^@@ -\S+ \+(\d+)(?:,(\d+))?")


class Unswept(RuntimeError):
    pass


def git(root: pathlib.Path, *args: str) -> bytes:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True)
    if done.returncode:
        raise Unswept(done.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return done.stdout


def fingerprint(root: pathlib.Path) -> str:
    try:
        state = hashlib.sha256(git(root, "rev-parse", "HEAD") + git(root, "diff", "HEAD", "--binary", "--no-ext-diff"))
        for name in git(root, "ls-files", "-z", "--others", "--exclude-standard").split(b"\0"):
            path = root / os.fsdecode(name)
            if name and path.is_file():
                state.update(name + b"\0" + path.read_bytes())
    except (OSError, Unswept):
        return "unversioned"
    return state.hexdigest()[:12]


def recorded(path: pathlib.Path, root: pathlib.Path) -> set[str]:
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise Unswept(f"the record {path} is missing") from None
    except (OSError, UnicodeDecodeError) as error:
        raise Unswept(f"the record {path} cannot be read: {error}") from None
    try:
        record = json.loads(raw)
    except (ValueError, RecursionError):
        raise Unswept(f"the record {path} is not JSON") from None
    try:
        trees, checks = (record["tree"], record["tree_after"]), list(record["checks"].values())
        shaped = all(isinstance(t, str) for t in trees) and all(
            isinstance(c["outcome"], str) and isinstance(c["reaches"], list) and all(isinstance(p, str) for p in c["reaches"])
            for c in checks)
    except (AttributeError, KeyError, TypeError):
        shaped = False
    if not shaped:
        raise Unswept(f"the record {path} does not have the shape check.py writes")
    if trees[0] != trees[1]:
        raise Unswept(f"the tree changed during the run that wrote {path}")
    now = fingerprint(root)
    if now == "unversioned" or trees[0] != now:
        raise Unswept(f"the record {path} was made on tree {trees[0]}, not on this one ({now})")
    return {os.path.normpath(p) for c in checks if c["outcome"] == "passed" for p in c["reaches"]}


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


def tokens(path: str, text: str) -> list[re.Match]:
    suffix = pathlib.PurePath(path).suffix.lower()
    strings, comments = next((s, c) for pattern, s, c in SYNTAX if not pattern or re.fullmatch(pattern, suffix))
    return list(re.finditer(rf"(?P<comment>{comments})|{strings}", text, re.S | re.M))


def prose(path: str, text: str) -> list[tuple[int, str]]:
    if PAGE.search(path):
        return list(enumerate(text.split("\n"), 1))
    out = []
    for match in tokens(path, text):
        if match.group("comment"):
            first = text.count("\n", 0, match.start()) + 1
            out += enumerate(match.group("comment").split("\n"), first)
    return out


def leftovers(path: str, text: str) -> list[tuple[int, str]]:
    out = [(number, f"holds {what}") for number, line in enumerate(text.split("\n"), 1)
           for pattern, what in SECRETS if pattern.search(line)]
    out += [(number, "conflict marker") for number, line in enumerate(text.split("\n"), 1) if CONFLICT.match(line)]
    if PAGE.search(path):
        return out
    suffix = pathlib.PurePath(path).suffix.lower()
    patterns = [pattern for language, pattern in LEFTOVERS if language.fullmatch(suffix)]
    if patterns:
        code = list(text)
        for match in tokens(path, text):
            code[match.start():match.end()] = ["\n" if c == "\n" else " " for c in match.group(0)]
        bare = "".join(code)
        out += [(bare.count("\n", 0, hit.start()) + 1, hit.group(0).strip().rstrip("("))
                for pattern in patterns for hit in pattern.finditer(bare)]
    return out


def ungrounded(path: str, text: str) -> list[tuple[int, str]]:
    if PAGE.search(path):
        return []
    out = []
    for match in tokens(path, text):
        said = match.group("comment")
        if said and re.search(r"\w", said) and not (match.start() == 0 and said.startswith("#!")) \
                and not GROUNDED.search(said):
            first = text.count("\n", 0, match.start()) + 1
            out += [(first + i, "comment without a cited constraint or a directive") for i in range(said.count("\n") + 1)]
    return out


def noted(line: str) -> str | None:
    text = ORDINARY.sub("", QUOTED.sub("", line))
    found = NOTES.search(text) or HEDGES.search(text)
    return found.group(0) if found else None


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="The completion sweep: every residual note or hedge this run added to a comment or a page, every "
                    "debugger call, skipped or focused test, conflict marker or credential it added, and every file "
                    "it wrote that carries no evidence.",
        epilog="Exit 0: swept clean. Exit 1: a note, a hedge, an unevidenced file or a file that could not be "
               "read is listed. Exit 2: nothing was swept (stderr says why). A quoted or backticked word is a "
               "mention, not a hedge. A file that was dirty before the run belongs in --not-mine.")
    ap.add_argument("--base", default="HEAD", help="the commit the run started on (default HEAD)")
    ap.add_argument("--evidenced", nargs="*", default=[], metavar="PATH",
                    help="files a check that ran reached, relative to the repository root")
    ap.add_argument("--not-mine", nargs="*", default=[], metavar="PATH", help="files already dirty when the run started")
    ap.add_argument("--record", nargs="?", const="", metavar="PATH",
                    help="also take as evidenced each file a passed check reached, from the record make check wrote on this very "
                         "tree (default .verify/result.json at the repository root)")
    ap.add_argument("--notes-only", action="store_true", help="do not ask for evidence: for a gate that ran the checks itself")
    ap.add_argument("--no-comments", action="store_true",
                    help="also list each added comment that cites nothing outside the code and directs no tool")
    args = ap.parse_args(argv)
    if args.record is not None and args.notes_only:
        ap.error("--record brings evidence, and --notes-only asks for none")
    try:
        root = pathlib.Path(os.fsdecode(git(pathlib.Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))
        base = git(root, "rev-parse", "--verify", "--end-of-options", f"{args.base}^{{tree}}").decode().strip()
        reached = set() if args.record is None else recorded(
            pathlib.Path(args.record) if args.record else root / ".verify" / "result.json", root)
        tracked, untracked = written(root, base)
        skipped = {os.path.normpath(p) for p in args.not_mine}
        texts, unread = readable(root, {*tracked, *untracked} - skipped)
        lines = {p: added(root, base, p) for p in tracked if p in texts}
        lines |= {p: None for p in untracked if p in texts}
        notes = []
        for path in sorted(lines):
            found = [(number, word) for number, text in prose(path, texts[path]) if (word := noted(text))]
            found += leftovers(path, texts[path])
            found += ungrounded(path, texts[path]) if args.no_comments else []
            notes += [(path, number, word) for number, word in sorted(set(found))
                      if lines[path] is None or number in lines[path]]
    except (OSError, Unswept) as error:
        print(f"sweep: not run: {error}", file=sys.stderr)
        return 2
    evidenced = {os.path.normpath(p) for p in args.evidenced}
    bare = [] if args.notes_only else sorted(set(lines) - evidenced - reached)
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
    count = f"{len(lines)} changed" + ("" if args.notes_only else f" / {len(lines) - len(bare)} evidenced")
    print(f"{extent}, {len(notes)} notes; {count}")
    return 1 if notes or bare or unread else 0


if __name__ == "__main__":
    sys.exit(main())
