#!/usr/bin/env python3
from __future__ import annotations

import argparse
import ast
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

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
RUST = r""""(?:\\.|[^"\\\n])*"|'(?:\\u\{[^}\n]*\}|\\x..|\\.|[^'\\\n])'"""
NESTING = re.compile(r"\.(?:rs|kts?|swift|scala)")
SYNTAX = (
    (r"\.pyi?", DOCSTRING + "|" + STRING, r"#[^\n]*"),
    (r"\.(?:[cm]?[jt]sx?|go)", STRING + r"|`(?:\\.|[^`\\])*`", rf"//[^\n]*|{BLOCK}"),
    (r"\.rs", RUST, r"//[^\n]*|/\*"),
    (r"\.(?:kts?|swift|scala)", STRING, r"//[^\n]*|/\*"),
    (r"\.(?:c|h|cc|cpp|cxx|hh|hpp|m|mm|java|cs|dart|proto|scss|less)", STRING, rf"//[^\n]*|{BLOCK}"),
    (r"\.rb", STRING, r"^=begin\b.*?(?:^=end\b[^\n]*|\Z)|(?<!\S)#[^\n]*"),
    (r"\.lua", STRING, r"--\[(?P<level>=*)\[.*?(?:\](?P=level)\]|\Z)|--[^\n]*"),
    (r"\.php", STRING, rf"//[^\n]*|#(?!\[)[^\n]*|{BLOCK}"),
    (r"\.css", STRING, BLOCK),
    (r"\.(?:html?|xml|svg)", r"(?!)", MARKUP),
    (r"\.(?:vue|svelte)", STRING, rf"(?<!:)//[^\n]*|{BLOCK}|{MARKUP}"),
    (r"\.(?:sql|hs)", STRING, rf"--[^\n]*|{BLOCK}"),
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


def git(root: pathlib.Path, *args: str, env: dict | None = None, input: bytes | None = None) -> bytes:
    done = subprocess.run(["git", "-C", str(root), *args], capture_output=True, env=env, input=input)
    if done.returncode:
        raise Unswept(done.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} failed")
    return done.stdout


def names(raw: bytes) -> list[str]:
    return [os.fsdecode(name) for name in raw.split(b"\0") if name]


class Change:
    def __init__(self, root: pathlib.Path, base: str, scratch: str):
        self.root, self.base = root, base
        self.env = {**os.environ, "GIT_INDEX_FILE": os.path.join(scratch, "index")}
        index = os.fsdecode(git(root, "rev-parse", "--path-format=absolute", "--git-path", "index").rstrip(b"\n"))
        if os.path.exists(index):
            shutil.copyfile(index, self.env["GIT_INDEX_FILE"])
        self.untracked = names(git(root, "ls-files", "-z", "--others", "--exclude-standard"))
        self.tracked = names(git(root, "diff", "--name-only", "-z", "--no-renames", base, "--"))

    def moves(self, readable: set[str]) -> dict[str, str]:
        fresh = [os.fsencode(p) for p in self.untracked if p in readable]
        if fresh:
            git(self.root, "add", "-N", "--pathspec-from-file=-", "--pathspec-file-nul", env=self.env,
                input=b"\0".join(b":(top,literal)" + p for p in fresh))
        paths = [f":(top,literal){p}" for p in sorted({*self.tracked, *self.untracked} & readable)]
        raw = names(git(self.root, "diff", "--name-status", "-z", "-M", self.base, "--", *paths, env=self.env)) if paths else []
        found = {}
        while raw:
            kind, path = raw.pop(0), raw.pop(0)
            if kind.startswith("R"):
                found[raw.pop(0)] = path
        return found

    def lines(self, path: str, old: str | None) -> set[int]:
        found: set[int] = set()
        raw = git(self.root, "diff", "-U0", "--no-color", "--no-ext-diff", "-M" if old else "--no-renames", self.base, "--",
                  *(f":(top,literal){p}" for p in (old, path) if p), env=self.env)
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


def closes(text: str, start: int) -> int:
    depth = 0
    for mark in re.finditer(r"/\*|\*/", text[start:]):
        depth += 1 if mark.group(0) == "/*" else -1
        if depth == 0:
            return start + mark.end()
    return len(text)


def tokens(path: str, text: str) -> list[tuple[int, int, bool]]:
    suffix = pathlib.PurePath(path).suffix.lower()
    strings, comments = next((s, c) for pattern, s, c in SYNTAX if not pattern or re.fullmatch(pattern, suffix))
    scan, at, out = re.compile(rf"(?P<comment>{comments})|{strings}", re.S | re.M), 0, []
    while match := scan.search(text, at):
        said = match.group("comment")
        at = closes(text, match.start()) if said == "/*" and NESTING.fullmatch(suffix) else match.end()
        out.append((match.start(), at, bool(said)))
    return out


def docstrings(path: str, text: str) -> list[tuple[int, str]]:
    if not re.search(r"\.pyi?$", path, re.I):
        return []
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):
        return []
    out = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and ast.get_docstring(node, False):
            held = node.body[0]
            said = re.split(r"\r\n?|\n", text)[held.lineno - 1:held.end_lineno]
            said[-1] = said[-1].encode()[:held.end_col_offset].decode()
            said[0] = said[0].encode()[held.col_offset:].decode()
            mark = re.match(r"""[rRuU]*(\"{3}|'{3}|"|')""", said[0])
            if mark:
                said[0] = said[0][mark.end():]
                said[-1] = said[-1].removesuffix(mark.group(1))
            out += enumerate(said, held.lineno)
    return out


def prose(path: str, text: str) -> list[tuple[int, str]]:
    if PAGE.search(path):
        return list(enumerate(text.split("\n"), 1))
    out = docstrings(path, text)
    for start, end, comment in tokens(path, text):
        if comment:
            out += enumerate(text[start:end].split("\n"), text.count("\n", 0, start) + 1)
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
        for start, end, _ in tokens(path, text):
            code[start:end] = ["\n" if c == "\n" else " " for c in text[start:end]]
        bare = "".join(code)
        out += [(bare.count("\n", 0, hit.start()) + 1, hit.group(0).strip().rstrip("("))
                for pattern in patterns for hit in pattern.finditer(bare)]
    return out


def ungrounded(path: str, text: str) -> list[tuple[int, str]]:
    if PAGE.search(path):
        return []
    out = []
    for start, end, comment in tokens(path, text):
        said = text[start:end]
        if comment and re.search(r"\w", said) and not (start == 0 and said.startswith("#!")) and not GROUNDED.search(said):
            first = text.count("\n", 0, start) + 1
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
    ap.add_argument("--notes-only", action="store_true", help="do not ask for evidence: for a gate that ran the checks itself")
    ap.add_argument("--no-comments", action="store_true",
                    help="also list each added comment that cites nothing outside the code and directs no tool")
    args = ap.parse_args(argv)
    try:
        root = pathlib.Path(os.fsdecode(git(pathlib.Path.cwd(), "rev-parse", "--show-toplevel").rstrip(b"\n")))
        base = git(root, "rev-parse", "--verify", "--end-of-options", f"{args.base}^{{tree}}").decode().strip()
        skipped = {os.path.normpath(p) for p in args.not_mine}
        with tempfile.TemporaryDirectory() as scratch:
            change = Change(root, base, scratch)
            every = {*change.tracked, *change.untracked}
            texts, unread = readable(root, every - skipped)
            moves = {new: old for new, old in change.moves(every - set(unread)).items() if new in texts}
            texts = {p: text for p, text in texts.items() if p not in moves.values()}
            lines = {p: change.lines(p, moves.get(p)) for p in texts if p in moves or p in change.tracked}
            lines |= {p: None for p in texts if p not in lines}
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
    bare = [] if args.notes_only else sorted(set(lines) - evidenced)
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
