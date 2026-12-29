#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import sweep

TOOL = pathlib.Path(__file__).resolve().parent / "sweep.py"


class Sweep(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.git("init", "-q")
        self.write("app.py", "x = 1\n# TODO: already here\n")
        self.commit("base")
        self.base = self.git("rev-parse", "HEAD").strip()

    def git(self, *args: str) -> str:
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "commit.gpgsign=false", *args],
                              cwd=self.root, check=True, capture_output=True, text=True).stdout

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def sweep(self, *args: str, cwd: str = ".") -> tuple[int, list[str], str]:
        done = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.root / cwd, capture_output=True, text=True)
        return done.returncode, done.stdout.splitlines(), done.stderr

    def test_an_evidenced_change_with_no_note_is_clean(self):
        self.write("app.py", "x = 2\n# TODO: already here\n")
        self.assertEqual(self.sweep("--evidenced", "app.py"), (0, ["swept, 0 notes; 1 changed / 1 evidenced"], ""))

    def test_a_file_without_evidence_fails_and_is_named(self):
        self.write("app.py", "x = 2\n# TODO: already here\n")
        self.write("new file.py", "y = 1\n")
        code, out, _ = self.sweep("--evidenced", "app.py")
        self.assertEqual((code, out), (1, ["new file.py: no evidence (name it in --evidenced once a check reached it, "
                                          "or in --not-mine if it was there before the run)", "swept, 0 notes; 2 changed / 1 evidenced"]))

    def test_added_notes_and_hedges_are_found_where_they_stand(self):
        self.write("app.py", "x = 1\n# TODO: already here\ny = 2  # FIXME later\n")
        self.write("docs.md", "Fine.\nこれは暫定対応\n")
        code, out, _ = self.sweep("--evidenced", "app.py", "docs.md")
        self.assertEqual(code, 1)
        self.assertEqual(out[:2], ["app.py:3: FIXME", "docs.md:2: 暫定"])

    def test_a_mention_and_a_code_identifier_are_not_notes(self):
        self.write("app.py", 'x = 1\n# TODO: already here\nmaybe = "TODO"\n# rejects `TODO` and "for now"\n')
        self.assertEqual(self.sweep("--evidenced", "app.py")[0], 0)

    def test_an_ordinary_word_is_not_a_hedge(self):
        for text in ("Uses a temporary directory.", "# clean up Temporary files", "Clear temporary variables."):
            with self.subTest(text=text):
                self.assertEqual(self.found("page.md", text + "\n"), [])

    def test_a_postponed_repair_is_a_hedge_in_either_language(self):
        for text in ("A temporary workaround.", "Temporarily disabled.", "Temporary, see #12",
                     "temporary until the codec lands", "Temporarily avoid the literal type.", "for now", "後で直す", "リリースした後で直す",
                     "一旦これで進める", "その後で直す", "暫定対応", "probably fine"):
            with self.subTest(text=text):
                self.assertEqual(len(self.found("page.md", text + "\n")), 1)

    def found(self, name: str, text: str) -> list[str]:
        self.write(name, text)
        return [line for line in self.sweep("--evidenced", name)[1] if line.startswith(f"{name}:")]

    def test_an_operator_or_a_string_is_not_a_comment(self):
        for name, text in (("m.py", "value = 2 * temporary\n"), ("d.py", "value = a // temporary\n"),
                           ("s.py", 'url = """\n# TODO\n"""\n'), ("m.c", "int v = 2 * temporary;\n"),
                           ("d.js", "n -- temporary;\nu = 'http: // TODO';\n"),
                           ("p.css", "a { --temporary: 1; }\n"), ("q.sh", "echo 'a # TODO'\necho $# TODO\n")):
            with self.subTest(name=name):
                self.assertEqual(self.found(name, text), [])

    def test_a_note_is_found_in_each_comment_syntax(self):
        for name, text, line in (("b.c", "/*\nTODO: validate\n*/\n", 2), ("t.ts", "f(); // FIXME\n", 1),
                                 ("n.py", "x=1#TODO\n", 1), ("y.yaml", "a: don't  # TODO\n", 1),
                                 ("q.sql", "select 1; -- HACK\n", 1), ("p.html", "<p>\n<!--\nTODO\n-->\n", 3),
                                 ("Makefile", "all: # TODO\n", 1), ("i.php", "$x = 1; # TODO\n", 1), ("k.unknown", "# TODO\n", 1)):
            with self.subTest(name=name):
                self.assertEqual([hit.split(": ")[0] for hit in self.found(name, text)], [f"{name}:{line}"])

    def test_a_note_added_inside_a_comment_that_was_already_there_is_found(self):
        self.write("old.c", "/*\nabout\n*/\nint a;\n")
        self.commit("block")
        self.assertEqual(self.found("old.c", "/*\nabout\nTODO: validate\n*/\nint a;\n"), ["old.c:3: TODO"])

    def test_a_name_git_quotes_and_a_line_that_looks_like_a_header_are_read_right(self):
        names = ["tab\tname.py", 'q"uote.py', "back\\slash.py", "new\nline.py", "日本語.py", "two words.py",
                 "b/b/x.py", ":(top)odd.py", "ends\t"]
        for name in names:
            self.write(name, "a = 1\n# TODO: already here\nb = 1\n")
        self.commit("names")
        for key in ("diff.noprefix", "diff.mnemonicPrefix", "core.quotePath", "diff.suppressBlankEmpty"):
            self.git("config", key, "true")
        self.git("config", "diff.interHunkContext", "3")
        for name in names:
            self.write(name, "++ b/app.py\n@@ -1 +2 @@\n# HACK\n# TODO: already here\n\nb = 2  # FIXME\n")
        code, out, _ = self.sweep("--evidenced", *names)
        self.assertEqual("\n".join(out[:-1]), "\n".join(
            f"{name}:{line}" for name in sorted(names) for line in ("3: HACK", "4: TODO", "6: FIXME")))
        self.assertEqual((code, out[-1]), (1, f"swept, 27 notes; {len(names)} changed / {len(names)} evidenced"))

    def test_the_git_runs_do_not_grow_with_the_files_changed(self):
        def runs(count: int) -> int:
            for i in range(count):
                self.write(f"many/{i}.py", "x = 1\n")
            self.commit("many")
            for i in range(count):
                self.write(f"many/{i}.py", "x = 2\n")
            with mock.patch.object(pathlib.Path, "cwd", lambda: self.root), \
                    mock.patch.object(sweep, "git", side_effect=sweep.git) as git, \
                    contextlib.redirect_stdout(io.StringIO()) as said:
                sweep.main([])
            self.assertIn(f"{count} changed", said.getvalue())
            return git.call_count

        self.assertEqual(runs(2), runs(9))

    def test_a_note_already_committed_by_the_run_is_found_from_its_base(self):
        self.write("app.py", "x = 1\n# TODO: already here\n# HACK around it\n")
        self.commit("work")
        self.assertEqual(self.sweep()[1], ["swept, 0 notes; 0 changed / 0 evidenced"])
        self.assertEqual(self.sweep("--base", self.base)[1][0], "app.py:3: HACK")

    def test_a_debugger_call_and_a_silenced_test_are_found_in_code_only(self):
        for name, text, word in (("a.py", "x = 1\nbreakpoint()\n", "breakpoint()"), ("p.py", "import pdb; pdb.set_trace()\n", "pdb.set_trace()"),
                                 ("s.py", "@unittest.skip('slow')\ndef t(): pass\n", "@unittest.skip"),
                                 ("m.py", "@pytest.mark.skip\n", "@pytest.mark.skip"), ("d.ts", "f();\n  debugger;\n", "debugger"),
                                 ("o.test.js", "it.only('a', f)\n", "it.only"), ("x.test.js", "xit('a', f)\n", "xit"),
                                 ("r.rb", "binding.pry\n", "binding.pry"), ("l.rs", "dbg!(x);\n", "dbg!"), ("l_test.go", "t.Skip()\n", "t.Skip"),
                                 ("c.md", "a\n<<<<<<< HEAD\n", "conflict marker")):
            with self.subTest(name=name):
                self.assertEqual([line.split(": ", 1)[1] for line in self.found(name, text)], [word])
        for name, text in (("a.py", "s = 'breakpoint()'\n"), ("c.py", "@unittest.skipIf(x, 'y')\ndef t(): pass\n"),
                           ("e.py", "@pytest.mark.skipif(x)\n"), ("d.ts", "const debuggers = 1;\n"), ("f.js", "model.fit(x)\n"),
                           ("t.md", "a\n=======\nbreakpoint()\n")):
            with self.subTest(name=name):
                self.assertEqual(self.found(name, text), [])

    def test_a_credential_is_found_even_in_a_string(self):
        self.assertEqual(self.found("k.py", "k = 'AKIA" + "A" * 16 + "'\n"), ["k.py:1: holds an AWS access key id"])

    def test_a_comment_owes_a_citation_or_a_tool(self):
        self.write("app.py", "x = 1\n# TODO: already here\n# explains x\n")
        self.assertEqual(self.sweep("--notes-only")[0], 0)
        self.assertEqual(self.sweep("--notes-only", "--no-comments"),
                         (1, ["app.py:3: comment without a cited constraint or a directive", "swept, 1 notes; 1 changed"], ""))
        for kept in ("#!/usr/bin/env python3", "import a  # noqa: F401", "# upstream issue #123: seconds", "# RFC 9110 orders these",
                     "# https://example.invalid/spec", "# SPDX-License-Identifier: MIT", "x = 1  # type: ignore[attr-defined]", "# ABC-12: ships free",
                     "s = '# text'"):
            with self.subTest(kept=kept):
                self.write("app.py", kept + "\n")
                self.assertEqual(self.sweep("--notes-only", "--no-comments")[0], 0)

    def test_a_gate_that_ran_the_checks_asks_for_no_evidence(self):
        self.write("new.py", "y = 1\n")
        self.assertEqual(self.sweep("--notes-only"), (0, ["swept, 0 notes; 1 changed"], ""))

    def test_work_dirty_at_the_start_is_left_out(self):
        self.write("theirs.py", "# TODO: theirs\n")
        self.assertEqual(self.sweep("--not-mine", "theirs.py"), (0, ["swept, 0 notes; 0 changed / 0 evidenced"], ""))

    def test_paths_are_the_repository_root_from_any_directory(self):
        self.write("sub/a.py", "a = 1\n")
        self.assertEqual(self.sweep("--evidenced", "sub/a.py", cwd="sub")[0], 0)

    def test_an_unknown_base_is_not_a_clean_sweep(self):
        code, out, err = self.sweep("--base", "nosuch")
        self.assertEqual((code, out), (2, []))
        self.assertIn("not run", err)

    def test_evidence_for_a_file_never_written_is_reported(self):
        self.assertEqual(self.sweep("--evidenced", "ghost.py")[1][0],
                         "ghost.py: named as evidenced, not written since the base")

    def deny(self, name: str) -> None:
        path = self.root / name
        path.chmod(0)
        self.addCleanup(path.chmod, 0o600)

    @unittest.skipIf(os.geteuid() == 0, "root reads a file of any mode")
    def test_an_unreadable_file_is_named_and_the_rest_is_still_swept(self):
        self.write("app.py", "x = 1\n# TODO: already here\n# HACK\n")
        self.write("bare.py", "y = 1\n")
        self.write("secret.json", "{}\n")
        self.deny("secret.json")
        self.assertEqual(self.sweep("--evidenced", "app.py", "secret.json"), (1, [
            "app.py:3: HACK", "bare.py: no evidence (name it in --evidenced once a check reached it, "
            "or in --not-mine if it was there before the run)", "secret.json: not read: Permission denied",
            "swept in part, 1 not read; in the rest, 1 notes; 2 changed / 1 evidenced"], ""))

    @unittest.skipIf(os.geteuid() == 0, "root reads a file of any mode")
    def test_an_unreadable_tracked_file_is_not_clean_unless_it_is_not_mine(self):
        self.write("app.py", "x = 2\n")
        self.deny("app.py")
        self.assertEqual(self.sweep("--evidenced", "app.py"), (1, [
            "app.py: not read: Permission denied",
            "swept in part, 1 not read; in the rest, 0 notes; 0 changed / 0 evidenced"], ""))
        self.assertEqual(self.sweep("--not-mine", "app.py"), (0, ["swept, 0 notes; 0 changed / 0 evidenced"], ""))

    def test_a_file_whose_metadata_is_denied_is_not_read(self):
        self.write("new.py", "y = 1\n")
        self.write("secret.json", "{}\n")
        lstat = pathlib.Path.lstat

        def denied(path):
            if path.name == "secret.json":
                raise PermissionError(1, "Operation not permitted", str(path))
            return lstat(path)

        out = io.StringIO()
        with (mock.patch.object(pathlib.Path, "lstat", denied), mock.patch.object(pathlib.Path, "cwd", lambda: self.root),
              contextlib.redirect_stdout(out)):
            code = sweep.main(["--evidenced", "new.py", "secret.json"])
        self.assertEqual((code, out.getvalue().splitlines()), (1, [
            "secret.json: not read: Operation not permitted",
            "swept in part, 1 not read; in the rest, 0 notes; 1 changed / 1 evidenced"]))

    def test_a_deleted_file_and_one_whose_directory_became_a_file_are_read_as_empty(self):
        self.write("gone.py", "a = 1\n")
        self.write("dir/a.py", "a = 1\n")
        self.commit("more")
        (self.root / "gone.py").unlink()
        (self.root / "dir/a.py").unlink()
        (self.root / "dir").rmdir()
        self.write("dir", "plain\n")
        self.assertEqual(self.sweep("--evidenced", "gone.py", "dir", "dir/a.py"),
                         (0, ["swept, 0 notes; 3 changed / 3 evidenced"], ""))


if __name__ == "__main__":
    unittest.main()
