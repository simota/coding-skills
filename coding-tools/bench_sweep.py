#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import pathlib
import statistics
import subprocess
import sys
import tempfile
import time

TOOL = pathlib.Path(__file__).resolve().parent / "sweep.py"
GIT = ("git", "-c", "user.name=bench", "-c", "user.email=bench@example.invalid", "-c", "commit.gpgsign=false",
       "-c", "gc.auto=0")


def lay(root: pathlib.Path, files: int, changed: int, lines: int) -> None:
    def git(*args: str) -> None:
        subprocess.run([*GIT, *args], cwd=root, check=True, capture_output=True)

    root.mkdir()
    git("init", "-q")
    paths = [root / f"pkg{i // 1000:03}" / f"m{i // 50}" / f"f{i}.py" for i in range(files)]
    for i, path in enumerate(paths):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"value = {i}\n" + "".join(f"call({n})  # step {n}\n" for n in range(lines)), encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "base")
    for path in paths[::files // changed][:changed]:
        with path.open("a", encoding="utf-8") as page:
            page.write("done = True  # TODO: planted\n")


def once(tool: pathlib.Path, root: pathlib.Path) -> tuple[float, float, bytes]:
    with tempfile.TemporaryFile() as said:
        started = time.perf_counter()
        child = subprocess.Popen([sys.executable, "-B", str(tool)], cwd=root, stdout=said, stderr=subprocess.STDOUT)
        _, status, usage = os.wait4(child.pid, 0)
        seconds = time.perf_counter() - started
        child.returncode = os.waitstatus_to_exitcode(status)
        said.seek(0)
        return seconds, usage.ru_maxrss / (1024 * 1024 if sys.platform == "darwin" else 1024), said.read()


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Time the sweep of a commit against the one in this tree, run by run in turn, over generated "
                    "repositories: median (min to max) seconds and peak memory.",
        epilog="Exit 1: the two said different things about a repository, so their times do not compare.")
    ap.add_argument("base", help="the commit whose sweep.py is the baseline")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--monorepo", type=int, default=20000, metavar="FILES", help="tracked files of the large repository")
    args = ap.parse_args()
    shapes = {"7 files changed": (100, 7, 100), "1000 files changed": (1000, 1000, 100),
              f"20 changed of {args.monorepo}": (args.monorepo, 20, 20), "1 file of 20000 lines": (1, 1, 20000)}
    differ = 0
    with tempfile.TemporaryDirectory(prefix="coding-bench-") as tmp:
        before = pathlib.Path(tmp) / "sweep_before.py"
        before.write_bytes(subprocess.run(["git", "-C", str(TOOL.parent), "show", f"{args.base}:./sweep.py"],
                                          check=True, capture_output=True).stdout)
        for number, (name, shape) in enumerate(shapes.items()):
            root = pathlib.Path(tmp) / str(number)
            lay(root, *shape)
            runs = [(once(before, root), once(TOOL, root)) for _ in range(args.rounds)]
            same = len({said for pair in runs for _, _, said in pair}) == 1
            differ += not same
            print(f"{name}: " + "; ".join(
                f"{label} {statistics.median(s):.3f}s ({min(s):.3f} to {max(s):.3f}), {max(r[1] for r in side):.0f} MB"
                for label, side in (("before", [a for a, _ in runs]), ("now", [b for _, b in runs]))
                for s in [[r[0] for r in side]]) + ("" if same else "; OUTPUT DIFFERS"), flush=True)
    return 1 if differ else 0


if __name__ == "__main__":
    sys.exit(main())
