#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import route  # noqa: E402


def assistant(*parts: dict) -> str:
    return json.dumps({"type": "assistant", "message": {"content": list(parts)}})


def tool(name: str, **given) -> dict:
    return {"type": "tool_use", "name": name, "input": given}


class Choice(unittest.TestCase):
    def test_the_first_tool_call_decides(self):
        lines = [json.dumps({"type": "system", "subtype": "init"}),
                 assistant({"type": "text", "text": "Loading the skill."}, tool("Skill", skill="coding-debug")),
                 assistant(tool("Skill", skill="coding-test"))]
        self.assertEqual(route.choice(lines), "coding-debug")

    def test_a_tool_before_any_skill_is_a_miss_named_by_the_tool(self):
        lines = [assistant(tool("Bash", command="git log")), assistant(tool("Skill", skill="coding-ship"))]
        self.assertEqual(route.choice(lines), "tool:Bash")

    def test_a_plugin_qualified_skill_is_read_by_its_name(self):
        self.assertEqual(route.choice([assistant(tool("Skill", skill="set:coding-review"))]), "coding-review")

    def test_no_tool_call_and_unreadable_lines_are_none(self):
        self.assertEqual(route.choice(["not json", assistant({"type": "text", "text": "done"})]), "none")


class Verdict(unittest.TestCase):
    def test_a_strict_majority_routes(self):
        self.assertTrue(route.verdict("coding-plan", ["coding-plan", "coding-plan", "tool:Bash"]))
        self.assertFalse(route.verdict("coding-plan", ["coding-plan", "tool:Bash", "tool:Bash"]))
        self.assertFalse(route.verdict("coding-plan", ["coding-plan", "tool:Bash"]))


class Lay(unittest.TestCase):
    def test_the_project_installs_only_the_set_and_is_committed(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = pathlib.Path(tmp)
            route.lay(project, route.SKILLS)
            installed = sorted(p.name for p in (project / ".claude" / "skills").iterdir())
            expected = sorted(p.parent.name for p in route.SKILLS.glob("coding-*/SKILL.md"))
            self.assertEqual(installed, expected)
            for name in installed:
                self.assertTrue((project / ".claude" / "skills" / name / "SKILL.md").is_file())
            status = subprocess.run(["git", "-C", str(project), "status", "--porcelain"],
                                    capture_output=True, text=True, check=True).stdout
            self.assertEqual(status, "")


class Rule(unittest.TestCase):
    def test_the_laid_rule_is_the_one_line_setup_writes(self):
        rule = route.routing_rule()
        self.assertTrue(rule.startswith("- Before the first tool call"))
        self.assertIn(rule, route.TEMPLATES.read_text(encoding="utf-8").split("```markdown\n# AGENTS.md", 1)[1])


class Main(unittest.TestCase):
    def run_with(self, first_tool: dict) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            stub = d / "bin" / "claude"
            stub.parent.mkdir()
            event = assistant(first_tool)
            init = json.dumps({"type": "system", "subtype": "init", "model": "stub-model"})
            stub.write_text("#!/bin/sh\nprintf '%s\\n' " + repr(init) + "\nprintf '%s\\n' " + repr(event) + "\n"
                            "printf '%s\\n' '{\"type\": \"result\", \"total_cost_usd\": 0.01}'\n")
            stub.chmod(0o755)
            fixtures = d / "fixtures.yaml"
            fixtures.write_text('- ask: "add an endpoint"\n  expect: coding-implement\n')
            out = d / "out.json"
            path = f"{stub.parent}{os.pathsep}{os.environ.get('PATH', '')}"
            with mock.patch.dict(os.environ, {"PATH": path}), contextlib.redirect_stdout(io.StringIO()):
                code = route.main(["--trials", "3", "--fixtures", str(fixtures), "--out", str(out)])
            return code, json.loads(out.read_text())

    def test_a_routed_fixture_passes(self):
        code, report = self.run_with(tool("Skill", skill="coding-implement"))
        self.assertEqual(code, 0)
        self.assertEqual(report["fixtures"][0]["picks"], ["coding-implement"] * 3)
        self.assertEqual(len(report["fixtures"][0]["transcripts"]), 3)
        self.assertEqual(report["models"], ["stub-model"])

    def test_a_misrouted_fixture_fails_the_run(self):
        code, report = self.run_with(tool("Bash", command="ls"))
        self.assertEqual(code, 1)
        self.assertEqual(report["fixtures"][0]["picks"], ["tool:Bash"] * 3)
        self.assertFalse(report["fixtures"][0]["routed"])


if __name__ == "__main__":
    unittest.main()
