#!/usr/bin/env python3
from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "coding-setup"
TEMPLATES = (SKILL / "reference" / "templates.md").read_text(encoding="utf-8")
LAY = (SKILL / "playbooks" / "lay.md").read_text(encoding="utf-8")
SKILL_MD = (SKILL / "SKILL.md").read_text(encoding="utf-8")


def section(page: str, heading: str) -> str:
    return re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", page, re.S | re.M).group(1)


def shape(heading: str) -> str:
    rest = TEMPLATES[TEMPLATES.index(f"\n## {heading}\n"):]
    return re.search(r"^```\w*\n(.*?)^```", rest, re.S | re.M).group(1)


def step(page: str, heading: str, number: int) -> str:
    return re.search(rf"^{number}\. (.*?)(?=^\d+\. |\Z)", section(page, heading),
                     re.S | re.M).group(1)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", *args], check=True, text=True,
                          capture_output=True).stdout


class Workflow(unittest.TestCase):
    def setUp(self) -> None:
        self.doc = yaml.safe_load(shape("The CI workflow"))
        self.triggers = self.doc.get("on", self.doc.get(True))

    def test_runs_when_a_merge_queue_asks(self) -> None:
        self.assertIn("merge queue", section(LAY, "Forge settings"))
        self.assertIn("merge_group", self.triggers)

    def test_keeps_the_hidden_log_directory(self) -> None:
        uploads = [s for job in self.doc["jobs"].values() for s in job["steps"]
                   if "upload-artifact" in s.get("uses", "")]
        self.assertTrue(uploads)
        for upload in uploads:
            if any(p.startswith(".") for p in upload["with"]["path"].split()):
                self.assertIs(upload["with"].get("include-hidden-files"), True)


class PullRequestTemplate(unittest.TestCase):
    def test_asks_for_the_count_the_safety_rule_leans_on(self) -> None:
        self.assertIn("count of tests", section(LAY, "The safety rules every host gets"))
        self.assertRegex(shape("The pull request template"), r"how many tests ran")


class ReviewRules(unittest.TestCase):
    def test_the_review_rules_are_one_of_the_gate_files_owned(self) -> None:
        self.assertRegex(shape("CODEOWNERS"), r"(?m)^/REVIEW\.md\s+<owner>")

    def test_the_copy_read_is_the_protected_base_branch_or_the_default(self) -> None:
        row = next(line for line in LAY.splitlines() if line.startswith("| `REVIEW.md` |"))
        for text in (section(TEMPLATES, "The review rules"), row):
            self.assertIn("base branch", " ".join(text.split()))

    def test_garden_files_a_missing_review_rules_file(self) -> None:
        sweep = (ROOT / "skills" / "coding-garden" / "playbooks" / "sweep.md").read_text(encoding="utf-8")
        self.assertIn("`REVIEW.md` absent", section(sweep, "Who takes each finding"))
        self.assertRegex(" ".join(step(sweep, "The order", 4).split()), r"[Nn]o `REVIEW\.md`")

    def test_the_fix_route_reaches_every_owner_garden_sends_a_finding_to(self) -> None:
        garden = ROOT / "skills" / "coding-garden" / "playbooks"
        sweep = (garden / "sweep.md").read_text(encoding="utf-8")
        owners = {name for row in section(sweep, "Who takes each finding").splitlines() if row.startswith("|")
                  for name in re.findall(r"`(coding-[a-z-]+)`", row.split("|")[2])}
        route = yaml.safe_load((ROOT / "coding-registry" / "routes.yaml").read_text(encoding="utf-8"))["garden-to-zero"]
        self.assertEqual(owners - {"coding-plan"}, set(route["chain"]) - {"coding-garden"})
        self.assertIn("a boundary in question", section((garden / "fix.md").read_text(encoding="utf-8"),
                                                        "Before the first fix"))


class Proof(unittest.TestCase):

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name)
        git(self.repo, "init", "-q")
        (self.repo / "product.txt").write_text("ok\n")
        git(self.repo, "add", "product.txt")
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "commit", "-qm", "base")
        script = shape("The verify script") \
            .replace("<default branch>", "HEAD") \
            .replace("<shared code>", "shared/") \
            .replace("<seconds a default run may take>", "60") \
            .replace("index+='|^(<other index pages, published docs and kept changelog of the host>)$'\n", "") \
            .replace("  : # run unit        <unit tests, each test's time written under .verify/>",
                     "  run unit grep -q ok product.txt") \
            .replace("  : # run integration <integration tests>",
                     "  run integration grep -q ok product.txt") \
            .replace('  : # run related <the host\'s command for the tests that reach these files> "${changed[@]}"',
                     '  run related grep -q ok "${changed[@]}"')
        for check in ("unit", "integration", "related"):
            self.assertIn(f"run {check} grep", script)
        (self.repo / "scripts").mkdir()
        self.script = self.repo / "scripts" / "verify.sh"
        self.script.write_text(script)
        (self.repo / ".gitignore").write_text(".verify/\n")

    def verify(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(["./scripts/verify.sh", *args], cwd=self.repo, text=True,
                              capture_output=True)

    def commit_all(self) -> None:
        git(self.repo, "add", "-A")
        git(self.repo, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
            "commit", "-qm", "lay")

    def test_the_script_is_made_executable_before_anything_calls_it(self) -> None:
        self.assertFalse(os.access(self.script, os.X_OK))
        with self.assertRaises(PermissionError):
            self.verify()
        self.assertIn("executable", step(LAY, "The order", 1))

    def test_a_tree_holding_what_lay_wrote_is_not_refused(self) -> None:
        self.assertNotEqual(git(self.repo, "status", "--porcelain"), "")
        self.assertNotIn("no uncommitted work", step(LAY, "Proving the gate", 1))
        self.assertNotIn("over uncommitted work", SKILL_MD)
        self.assertNotIn("shown clean", SKILL_MD)
        self.assertNotIn("clean tree", section(LAY, "What it leaves behind"))

    def test_a_break_is_planted_and_undone_beside_uncommitted_files(self) -> None:
        self.script.chmod(0o755)
        before = git(self.repo, "status", "--porcelain")
        self.assertEqual(self.verify().returncode, 0)
        self.assertEqual(self.verify("--full").returncode, 0)
        (self.repo / "product.txt").write_text("planted\n")
        red = self.verify()
        self.assertEqual(red.returncode, 1)
        self.assertIn("verify: FAILED: unit", red.stdout)
        git(self.repo, "restore", "product.txt")
        self.assertEqual(git(self.repo, "status", "--porcelain"), before)
        self.assertEqual(self.verify("--full").returncode, 0)

    def test_the_full_set_is_seen_green_before_it_is_seen_red(self) -> None:
        self.script.write_text(self.script.read_text().replace(
            "run integration grep -q ok product.txt", "run integration false"))
        self.script.chmod(0o755)
        self.commit_all()
        self.assertEqual(self.verify().returncode, 0)
        already_red = self.verify("--full")
        self.assertIn("verify: FAILED: integration", already_red.stdout)
        self.assertIn("--full", step(LAY, "Proving the gate", 2))
        self.assertIn("--full", section(SKILL_MD, "Verify with"))


    def test_the_default_run_holds_only_the_checks_that_reach_the_change(self) -> None:
        self.script.chmod(0o755)
        self.commit_all()
        (self.repo / "product.txt").write_text("ok, edited\n")
        green = self.verify()
        self.assertEqual(green.returncode, 0, green.stdout)
        self.assertIn("== related", green.stdout)
        self.assertNotIn("== unit", green.stdout)
        (self.repo / "product.txt").write_text("planted\n")
        red = self.verify()
        self.assertEqual(red.returncode, 1)
        self.assertIn("verify: FAILED: related", red.stdout)

    def test_an_untouched_tree_runs_no_related_check(self) -> None:
        self.script.chmod(0o755)
        self.commit_all()
        run = self.verify()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertNotIn("== related", run.stdout)

    def test_a_widening_or_deleted_path_runs_every_check(self) -> None:
        self.script.chmod(0o755)
        (self.repo / "shared").mkdir()
        (self.repo / "shared" / "lib.txt").write_text("ok\n")
        (self.repo / "gone.txt").write_text("ok\n")
        self.commit_all()
        (self.repo / "shared" / "lib.txt").write_text("ok, edited\n")
        widened = self.verify()
        self.assertIn("shared/lib.txt widens the change", widened.stdout)
        self.assertIn("== integration", widened.stdout)
        git(self.repo, "restore", "shared/lib.txt")
        (self.repo / "gone.txt").unlink()
        deleted = self.verify()
        self.assertIn("gone.txt widens the change", deleted.stdout)
        self.assertIn("== unit", deleted.stdout)

    def test_noise_fails_on_a_note_a_hedge_or_a_page_outside_the_index(self) -> None:
        self.script.chmod(0o755)
        (self.repo / "AGENTS.md").write_text('No `TODO` note and no "probably" in code or docs.\n')
        (self.repo / "app.py").write_text("x = 1\n")
        self.commit_all()
        green = self.verify("--full")
        self.assertEqual(green.returncode, 0, green.stdout)
        (self.repo / "app.py").write_text("x = 1  # RFC 9110 5.6.7: the date might be obsolete, etc.\n")
        possibility = self.verify("--full")
        self.assertEqual(possibility.returncode, 0, possibility.stdout)
        (self.repo / "app.py").write_text("x = 1\n")
        planted = {
            "app.py": ("x = 1  # TODO: handle the retry case\n", "app.py:1:"),
            "lib.js": ("// this probably works\nconst y = 2\n", "lib.js:1:"),
            "AGENTS.md": ("Run the tests for now.\n", "AGENTS.md:1:"),
            "docs/design.md": ("# Design\n", "docs/design.md: a page outside the index"),
            "CHANGELOG.md": ("# 1.0\n", "CHANGELOG.md: a page outside the index"),
        }
        for name, (text, expected) in planted.items():
            with self.subTest(name=name):
                path = self.repo / name
                path.parent.mkdir(exist_ok=True)
                before = path.read_text() if path.exists() else None
                path.write_text(text)
                git(self.repo, "add", "-A")
                red = self.verify()
                self.assertIn("verify: FAILED: noise", red.stdout)
                self.assertIn(expected, (self.repo / ".verify" / "noise.log").read_text())
                if before is None:
                    git(self.repo, "rm", "-qf", name)
                else:
                    path.write_text(before)
                    git(self.repo, "add", "-A")
        self.assertEqual(self.verify().returncode, 0)

    def test_each_check_run_has_its_time_written(self) -> None:
        self.script.chmod(0o755)
        self.verify("--full")
        timings = (self.repo / ".verify" / "timings").read_text()
        self.assertEqual([line.split("\t")[0] for line in timings.splitlines()],
                         ["noise", "unit", "integration"])

    def test_a_default_run_over_its_budget_is_reported_and_not_failed(self) -> None:
        self.script.chmod(0o755)
        self.commit_all()
        (self.repo / "product.txt").write_text("ok, edited\n")
        over = subprocess.run(["./scripts/verify.sh"], cwd=self.repo, text=True, capture_output=True,
                              env={**os.environ, "VERIFY_BUDGET": "-1"})
        self.assertEqual(over.returncode, 0, over.stdout)
        self.assertIn("over the -1s budget", over.stdout)
        self.assertTrue((self.repo / ".verify" / "over-budget").exists())
        within = self.verify()
        self.assertEqual(within.returncode, 0, within.stdout)
        self.assertNotIn("budget", within.stdout)
        self.assertFalse((self.repo / ".verify" / "over-budget").exists())
        (self.repo / "product.txt").write_text("planted\n")
        red = subprocess.run(["./scripts/verify.sh"], cwd=self.repo, text=True, capture_output=True,
                             env={**os.environ, "VERIFY_BUDGET": "-1"})
        self.assertEqual(red.returncode, 1, red.stdout)

    def test_a_baseline_comes_only_from_a_full_run_over_a_committed_tree(self) -> None:
        self.script.chmod(0o755)
        self.verify("--full")
        self.assertEqual(list((self.repo / ".verify").glob("baseline-*")), [])
        self.commit_all()
        self.verify()
        self.assertEqual(list((self.repo / ".verify").glob("baseline-*")), [])
        self.verify("--full")
        sha = git(self.repo, "rev-parse", "HEAD").strip()
        self.assertEqual((self.repo / ".verify" / f"baseline-{sha}").read_text(), "verify: ok\n")

if __name__ == "__main__":
    unittest.main()
