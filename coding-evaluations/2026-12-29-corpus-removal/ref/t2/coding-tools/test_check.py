#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import check  # noqa: E402

OK = [sys.executable, "-c", "print('fine')"]
BROKEN = [sys.executable, "-c", "import sys; print('first'); print('the reason'); sys.exit(1)"]


class Check(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        (self.root / "coding-tools").mkdir()
        (self.root / "coding-tools" / "pins.py").write_text("", encoding="utf-8")
        (self.root / ".gitignore").write_text(".verify/\n", encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"],
                     ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit", "-qm", "base"]):
            subprocess.run(["git", "-C", str(self.root), *args], check=True, capture_output=True)
        for name, value in (("ROOT", self.root), ("TOOLS", self.root / "coding-tools"),
                            ("RECORD", self.root / ".verify")):
            patch = mock.patch.object(check, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def run_checks(self, found: dict[str, list[str]], *only: str) -> tuple[int, str, dict | None]:
        said = io.StringIO()
        with mock.patch.object(check, "checks", return_value=found), contextlib.redirect_stdout(said), \
                contextlib.redirect_stderr(said):
            code = check.main(list(only))
        record = self.root / ".verify" / "result.json"
        return code, said.getvalue(), json.loads(record.read_text()) if record.exists() else None

    def test_every_check_passing_is_recorded_against_its_tree(self):
        code, said, record = self.run_checks({"one": OK, "two": OK})
        self.assertEqual((code, record["status"], record["tree"]), (0, "passed", check.tree()))
        self.assertIn("2/2 checks passed", said)
        self.assertNotIn("fine", said)

    def test_a_failure_shows_its_reason_and_the_other_checks_still_run(self):
        code, said, record = self.run_checks({"one": BROKEN, "two": OK})
        self.assertEqual((code, record["status"]), (1, "failed"))
        self.assertEqual(record["checks"]["two"]["outcome"], "passed")
        self.assertIn("the reason", said)
        self.assertIn("failed: one", said)

    def test_a_chosen_check_is_partial_and_names_what_did_not_run(self):
        code, said, record = self.run_checks({"one": OK, "two": BROKEN}, "one")
        self.assertEqual((code, record["status"], record["not_run"]), (0, "partial", ["two"]))
        self.assertIn("PARTIAL", said)

    def test_an_unknown_check_runs_nothing(self):
        self.assertEqual(self.run_checks({"one": OK}, "none")[::2], (2, None))

    def test_a_missing_pin_is_not_run_and_leaves_no_earlier_success(self):
        self.run_checks({"one": OK})
        (self.root / "coding-tools" / "pins.py").write_text("raise SystemExit('ruff missing')", encoding="utf-8")
        code, said, record = self.run_checks({"one": OK})
        self.assertEqual((code, record), (2, None))
        self.assertIn("ruff missing", said)

    def test_a_tree_that_moves_during_the_run_is_stale(self):
        moves = [sys.executable, "-c", f"open({str(self.root / 'new.txt')!r}, 'w').write('x')"]
        code, said, record = self.run_checks({"one": moves})
        self.assertEqual((code, record["status"]), (1, "stale"))
        self.assertIn("run it again", said)

    def test_a_long_failure_says_what_was_cut_and_where_it_is(self):
        long = [sys.executable, "-c", "print(*range(100), sep='\\n'); raise SystemExit(1)"]
        said = self.run_checks({"one": long})[1]
        self.assertIn("[60 earlier lines in .verify/one.log]", said)
        self.assertEqual(len((self.root / ".verify" / "one.log").read_text().splitlines()), 100)

    def test_skipped_tests_are_counted(self):
        skips = [sys.executable, "-c", "print('OK (skipped=3)')"]
        code, said, _ = self.run_checks({"one": skips})
        self.assertEqual(code, 0)
        self.assertIn("3 tests skipped", said)

    def test_every_test_module_of_the_set_is_a_check(self):
        with mock.patch.object(check, "TOOLS", Path(__file__).resolve().parent):
            modules = {p.stem for p in check.TOOLS.glob("test_*.py")} - {"test_validate"}
            self.assertLessEqual(modules | {"lint", "change"}, set(check.checks()))

    def test_a_check_names_the_files_it_reads(self):
        (self.root / "coding-tools" / "test_pins.py").write_text("", encoding="utf-8")
        self.assertEqual(check.reaches("test_pins"), ["coding-tools/pins.py", "coding-tools/test_pins.py"])
        self.assertEqual(check.reaches("change"), [])


if __name__ == "__main__":
    unittest.main()
