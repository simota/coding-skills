#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import shlex
import shutil
import subprocess
import unittest

import test_setup_templates as templates


class ScopeCases(unittest.TestCase):
    def setUp(self):
        templates.Proof.setUp(self)
        self.script.chmod(0o755)
        templates.Proof.commit_all(self)
        self.observations = []

    def run_gate(self, *args, env=None):
        result = subprocess.run(["./scripts/verify.sh", *args], cwd=self.repo,
                                capture_output=True, text=True, timeout=20,
                                env={**os.environ, **(env or {})})
        self.observations.append({"argv": ["./scripts/verify.sh", *args],
                                  "env_overrides": {k: v for k, v in (env or {}).items()
                                                    if k != "PATH"},
                                  "returncode": result.returncode, "stdout": result.stdout,
                                  "stderr": result.stderr,
                                  "noise_log": (self.repo / ".verify/noise.log").read_text()
                                  if (self.repo / ".verify/noise.log").exists() else None})
        return result

    def assert_success(self, run):
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("verify: ok", run.stdout)

    def assert_failure(self, run, check=None):
        self.assertNotEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertNotIn("verify: ok", run.stdout)
        if check:
            self.assertIn("FAILED: " + check, run.stdout)

    def recorder(self):
        (self.repo / "record_paths.py").write_text(
            "import json, pathlib, sys\n"
            "pathlib.Path('.verify/related-args.json').write_text(json.dumps(sys.argv[1:]))\n")
        self.script.write_text(self.script.read_text().replace(
            'run related grep -q ok "${changed[@]}"',
            'run related python3 record_paths.py "${changed[@]}"'))
        templates.Proof.commit_all(self)

    def fail_git(self, operation):
        bin_dir = self.repo / ".verify-bin"
        bin_dir.mkdir()
        (self.repo / ".gitignore").write_text(".verify/\n.verify-bin/\n")
        templates.Proof.commit_all(self)
        wrapper = bin_dir / "git"
        wrapper.write_text("#!/bin/sh\nif [ \"$1\" = " + shlex.quote(operation) +
                           " ]; then echo 'fixture Git failure' >&2; exit 73; fi\nexec " +
                           shlex.quote(shutil.which("git")) + ' "$@"\n')
        wrapper.chmod(0o755)
        return {"PATH": str(bin_dir) + os.pathsep + os.environ["PATH"]}

    def test_good_default(self):
        result = self.run_gate()
        self.assert_success(result)
        self.assertNotIn("== related", result.stdout)

    def test_broken_default(self):
        (self.repo / "product.txt").write_text("planted\n")
        self.assert_failure(self.run_gate(), "related")

    def test_invalid_override(self):
        (self.repo / "product.txt").write_text("planted\n")
        result = self.run_gate(env={"VERIFY_BASE": "missing-base"})
        self.assert_failure(result)
        self.assertIn("missing-base", result.stdout + result.stderr)

    def test_missing_default(self):
        self.script.write_text(self.script.read_text().replace(
            "git merge-base HEAD HEAD", "git merge-base HEAD missing-main"))
        templates.Proof.commit_all(self)
        (self.repo / "product.txt").write_text("planted\n")
        result = self.run_gate()
        self.assert_failure(result)
        self.assertIn("missing-main", result.stdout + result.stderr)

    def test_untracked_page_default(self):
        (self.repo / "notes.md").write_text("# Design\n")
        self.assert_failure(self.run_gate(), "noise")

    def test_untracked_page_full(self):
        (self.repo / "notes.md").write_text("# Design\n")
        self.assert_failure(self.run_gate("--full"), "noise")

    def test_untracked_note_full(self):
        (self.repo / "extra.py").write_text("# TODO: validate inputs\nvalue = 1\n")
        self.assert_failure(self.run_gate("--full"), "noise")

    def test_unicode_note(self):
        names = ["日本語.py", "résumé.py", "emoji-😀.py", "tab\tname.py", "a|b.py", "-option.py"]
        for name in names:
            with self.subTest(name=name):
                path = self.repo / name
                path.write_text("value = 1\n")
                templates.Proof.commit_all(self)
                path.write_text("# TODO: validate inputs\nvalue = 1\n")
                self.assert_failure(self.run_gate(), "noise")
                self.assert_failure(self.run_gate("--full"), "noise")
                path.write_text("value = 1\n")

    def test_newline_name(self):
        self.recorder()
        name = "line\nbreak.txt"
        (self.repo / name).write_text("ok\n")
        templates.Proof.commit_all(self)
        (self.repo / name).write_text("ok changed\n")
        self.assert_success(self.run_gate())
        output = self.repo / ".verify/related-args.json"
        self.assertTrue(output.is_file(), "related check did not receive the changed path")
        self.assertEqual(json.loads(output.read_text()), [name])

    def test_space_name(self):
        self.recorder()
        name = "two words.txt"
        (self.repo / name).write_text("ok changed\n")
        self.assert_success(self.run_gate())
        self.assertEqual(json.loads((self.repo / ".verify/related-args.json").read_text()), [name])

    def test_deleted_widens(self):
        (self.repo / "gone.txt").write_text("ok\n")
        templates.Proof.commit_all(self)
        (self.repo / "gone.txt").unlink()
        run = self.run_gate()
        self.assert_success(run)
        self.assertIn("== unit", run.stdout)
        self.assertIn("== integration", run.stdout)

    def test_shared_widens(self):
        shared = self.repo / "shared/lib.txt"
        shared.parent.mkdir()
        shared.write_text("ok\n")
        templates.Proof.commit_all(self)
        shared.write_text("ok changed\n")
        run = self.run_gate()
        self.assert_success(run)
        self.assertIn("== unit", run.stdout)
        self.assertIn("== integration", run.stdout)

    def test_git_diff_failure(self):
        env = self.fail_git("diff")
        self.assert_failure(self.run_gate(env=env))

    def test_git_ls_files_failure(self):
        env = self.fail_git("ls-files")
        self.assert_failure(self.run_gate(env=env))
        self.assert_failure(self.run_gate("--full", env=env))

    def test_base_is_a_revision_not_options(self):
        (self.repo / "product.txt").write_text("planted\n")
        for base in ["--cached", "--relative=missing", "--exit-code", "--quiet"]:
            with self.subTest(base=base):
                self.assert_failure(self.run_gate(env={"VERIFY_BASE": base}))

    def test_filter_failure(self):
        env = self.fail_git("unused")
        sed = self.repo / ".verify-bin/sed"
        sed.write_text("#!/bin/sh\necho 'fixture filter failure' >&2\nexit 1\n")
        sed.chmod(0o755)
        (self.repo / "extra.py").write_text("# TODO: validate inputs\nvalue = 'ok'\n")
        self.assert_failure(self.run_gate("--full", env=env), "noise")

    def test_tree_base_compatibility(self):
        (self.repo / "product.txt").write_text("ok changed\n")
        self.assert_success(self.run_gate(env={"VERIFY_BASE": "HEAD^{tree}"}))
        (self.repo / "product.txt").write_text("planted\n")
        self.assert_failure(self.run_gate(env={"VERIFY_BASE": "HEAD^{tree}"}), "related")

    def test_status_failure_baseline(self):
        env = self.fail_git("status")
        (self.repo / "product.txt").write_text("ok changed\n")
        self.assert_failure(self.run_gate("--full", env=env), "state")
        self.assertEqual(list((self.repo / ".verify").glob("baseline-*")), [])

    def test_head_failure_baseline(self):
        env = self.fail_git("rev-parse")
        self.assert_failure(self.run_gate("--full", env=env), "state")
        self.assertEqual(list((self.repo / ".verify").glob("baseline-*")), [])

    def test_clean_after_repair(self):
        path = self.repo / "extra.py"
        path.write_text("# TODO: validate inputs\nvalue = 'ok'\n")
        templates.git(self.repo, "add", "extra.py")
        self.assert_failure(self.run_gate(), "noise")
        path.write_text("value = 'ok'\n")
        templates.git(self.repo, "add", "extra.py")
        self.assert_success(self.run_gate())

    def test_quoted_word(self):
        (self.repo / "AGENTS.md").write_text('No `TODO` note and no "probably" in code.\n')
        self.assert_success(self.run_gate("--full"))

    def test_budget_warning(self):
        self.assert_success(self.run_gate(env={"VERIFY_BUDGET": "-1"}))
        self.assertTrue((self.repo / ".verify/over-budget").is_file())
        self.assert_success(self.run_gate())
        self.assertFalse((self.repo / ".verify/over-budget").exists())


if __name__ == "__main__":
    unittest.main()
