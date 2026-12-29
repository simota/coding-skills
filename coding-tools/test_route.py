#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import hashlib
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
    return {"type": "tool_use", "id": "call-1", "name": name, "input": given}


def terminal(subtype="success", is_error=False, **extra) -> str:
    return json.dumps({"type": "result", "subtype": subtype, "is_error": is_error, **extra})


def stream(*lines: str) -> str:
    return "\n".join(lines) + "\n"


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
            installed = sorted(p.parent.name for p in (project / ".claude" / "skills").glob("coding-*/SKILL.md"))
            expected = sorted(p.parent.name for p in route.SKILLS.glob("coding-*/SKILL.md"))
            self.assertEqual(installed, expected)
            for name in installed:
                self.assertTrue((project / ".claude" / "skills" / name / "SKILL.md").is_file())
                self.assertFalse((project / ".claude" / "skills" / name).is_symlink())
            for entry in (project / ".claude").rglob("*"):
                if entry.is_symlink():
                    self.assertTrue(entry.resolve(strict=True).is_relative_to(project.resolve()))
            self.assertFalse((project / ".claude" / "coding-registry" / "fixtures.yaml").exists())
            history = subprocess.run(["git", "-C", str(project), "rev-list", "--all", "--count"],
                                     capture_output=True, text=True, check=True).stdout.strip()
            self.assertEqual(history, "1")
            status = subprocess.run(["git", "-C", str(project), "status", "--porcelain"],
                                    capture_output=True, text=True, check=True).stdout
            self.assertEqual(status, "")

    def test_a_project_reached_through_a_symlink_is_laid(self):
        with tempfile.TemporaryDirectory() as tmp:
            real = pathlib.Path(tmp) / "real"
            real.mkdir()
            alias = pathlib.Path(tmp) / "alias"
            alias.symlink_to(real)
            route.lay(alias, route.SKILLS)
            self.assertTrue((real / ".claude" / "skills" / "coding-debug" / "sweep.py").exists())


class Rule(unittest.TestCase):
    def test_the_laid_rule_is_the_one_line_setup_writes(self):
        rule = route.routing_rule()
        self.assertTrue(rule.startswith("- Before the first tool call"))
        self.assertIn(rule, route.TEMPLATES.read_text(encoding="utf-8").split("```markdown\n# AGENTS.md", 1)[1])


class Observation(unittest.TestCase):
    def setUp(self):
        self.request = assistant(tool("Skill", skill="coding-debug"))

    def test_known_terminal_outcomes(self):
        cases = [
            ("success_skill", stream(self.request, terminal()), 0, True, "coding-debug"),
            ("success_none", stream(assistant({"type": "text", "text": "Hello"}), terminal()), 0, True, "none"),
            ("bounded", stream(self.request, terminal("error_max_turns", True)), 1, True, "coding-debug"),
            ("execution_error", stream(self.request, terminal("error_during_execution", True)), 23, False, None),
            ("unexpected_exit", stream(self.request, terminal()), 23, False, None),
            ("missing_terminal", stream(self.request), 0, False, None),
            ("invalid_terminal", stream(self.request, '{"type":"result"}'), 0, False, None),
            ("duplicate_terminal", stream(self.request, terminal(), terminal()), 0, False, None),
            ("malformed_json", stream("{", self.request, terminal()), 0, False, None),
            ("nonobject_event", stream("[]", self.request, terminal()), 0, False, None),
            ("assistant_error", stream('{"type":"assistant","error":"authentication_failed","message":{"content":[]}}', self.request, terminal()), 0, False, None),
            ("error_cap", stream(self.request, terminal("error_max_turns", True)), 23, False, None),
        ]
        for name, stdout, code, valid, pick in cases:
            with self.subTest(name=name):
                observed = route.observation(stdout, code)
                self.assertIs(observed["runtime_valid"], valid)
                self.assertEqual(observed["selection"], "none" if name == "success_none" else "coding-debug")
                if valid:
                    self.assertEqual(observed["pick"], pick)
                else:
                    self.assertTrue(observed["pick"].startswith("error:"))
                self.assertIsNone(observed["exposure"]["skill_body_bytes"])
        self.assertIs(route.observation(stream(self.request, terminal("error_max_turns", True)), 1)["task_complete"], False)

    def test_a_tool_result_is_observed_separately_from_a_request(self):
        for error in (True, False):
            result = json.dumps({"type": "user", "message": {"content": [
                {"type": "tool_result", "tool_use_id": "call-1", "is_error": error, "content": "skill text"}]}})
            observed = route.observation(stream(self.request, result, terminal()), 0)
            self.assertEqual(observed["runtime_valid"], not error)
            self.assertEqual(observed["exposure"]["skill_results"],
                             [{"skill": "coding-debug", "tool_succeeded": not error, "returned_text_bytes": 10}])
        request_only = route.observation(stream(self.request, terminal()), 0)
        self.assertEqual(request_only["exposure"]["skill_results"], [])

    def test_another_tool_failing_beside_the_skill_does_not_void_the_selection(self):
        missing = json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "read-1", "is_error": True, "content": "no such file"}]}})
        observed = route.observation(stream(self.request, missing, terminal("error_max_turns", True)), 1)
        self.assertEqual((observed["pick"], observed["errors"]), ("coding-debug", []))

    def test_malformed_shapes_do_not_raise_or_become_none_success(self):
        events = [None, [], 8, {"type": "assistant", "message": None},
                  {"type": "assistant", "message": {"content": [None]}},
                  {"type": "assistant", "message": {"content": [
                      {"type": "tool_use", "id": [], "name": "Skill", "input": {"skill": 5}}]}}]
        for event in events:
            with self.subTest(event=event):
                observed = route.observation(stream(json.dumps(event), self.request, terminal()), 0)
                self.assertFalse(observed["runtime_valid"])

    def test_missing_cost_and_tokens_are_not_invented(self):
        unknown = route.observation(stream(self.request, terminal()), 0)
        self.assertIsNone(unknown["cost_usd"])
        self.assertIsNone(unknown["usage"])
        known = route.observation(stream(self.request, terminal(total_cost_usd=0.1, usage={"input_tokens": 23})), 0)
        self.assertEqual(known["usage"], {"input_tokens": 23})
        self.assertEqual(known["cost_usd"], 0.1)
        for bad in ("unknown", float("nan"), -1, 10 ** 400):
            self.assertFalse(route.observation(stream(self.request, terminal(total_cost_usd=bad)), 0)["runtime_valid"])

    def test_unselected_or_erroring_turn_limits_are_invalid(self):
        text = assistant({"type": "text", "text": "Hello"})
        self.assertFalse(route.observation(stream(text, terminal("error_max_turns", True)), 1)["runtime_valid"])
        bad = json.dumps({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": "call-1", "is_error": True, "content": "denied"}]}})
        self.assertFalse(route.observation(stream(self.request, bad, terminal("error_max_turns", True)), 1)["runtime_valid"])


class Process(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = pathlib.Path(tmp.name)
        self.stub = self.root / "claude"
        self.env = mock.patch.dict(os.environ, {"PATH": str(self.root) + os.pathsep + os.environ.get("PATH", "")})
        self.env.start()
        self.addCleanup(self.env.stop)

    def test_timeout_retains_partial_logs(self):
        self.stub.write_text("#!/bin/sh\nprintf 'partial\\n'\nprintf 'diagnostic\\n' >&2\nsleep 30\n")
        self.stub.chmod(0o755)
        records = self.root / "records"
        result = route.ask(self.root, "task", None, 3, records)
        self.assertFalse(result["runtime_valid"])
        self.assertTrue(result["timed_out"])
        self.assertEqual((records / "stdout.jsonl").read_bytes(), b"partial\n")
        self.assertEqual((records / "stderr.txt").read_bytes(), b"diagnostic\n")
        self.assertEqual(result["sha256"], hashlib.sha256(b"partial\n").hexdigest())

    def test_missing_engine_is_recorded(self):
        with mock.patch.dict(os.environ, {"PATH": str(self.root)}):
            result = route.ask(self.root, "task", None, 1)
        self.assertFalse(result["runtime_valid"])
        self.assertIn("launch_error", result["errors"])
        self.assertIsNone(result["returncode"])


class Main(unittest.TestCase):
    def run_with(self, first_tool: dict) -> tuple[int, dict]:
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            stub = d / "bin" / "claude"
            stub.parent.mkdir()
            event = assistant(first_tool)
            init = json.dumps({"type": "system", "subtype": "init", "model": "stub-model"})
            stub.write_text("#!/bin/sh\nprintf '%s\\n' " + repr(init) + "\nprintf '%s\\n' " + repr(event) + "\n"
                            "printf '%s\\n' '{\"type\": \"result\", \"subtype\":\"success\", \"is_error\":false, \"total_cost_usd\": 0.01}'\n")
            stub.chmod(0o755)
            fixtures = d / "fixtures.yaml"
            fixtures.write_text('- ask: "add an endpoint"\n  expect: coding-implement\n')
            out = d / "out.json"
            path = f"{stub.parent}{os.pathsep}{os.environ.get('PATH', '')}"
            with mock.patch.dict(os.environ, {"PATH": path}), contextlib.redirect_stdout(io.StringIO()):
                code = route.main(["--trials", "3", "--fixtures", str(fixtures), "--out", str(out)])
            report = json.loads(out.read_text())
            for result in report["fixtures"][0]["runs"]:
                self.assertEqual(hashlib.sha256(pathlib.Path(result["stdout_path"]).read_bytes()).hexdigest(), result["sha256"])
                self.assertTrue(pathlib.Path(result["stderr_path"]).exists())
                manifest = pathlib.Path(result["initial_files_path"]).read_bytes()
                self.assertEqual(hashlib.sha256(manifest).hexdigest(), result["initial_files_sha256"])
            return code, report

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

    def test_nonpositive_parameters_are_rejected_before_launch(self):
        for option in ("--trials", "--jobs", "--timeout"):
            with self.subTest(option=option), mock.patch.object(route, "ask") as ask:
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    route.main([option, "0"])
                ask.assert_not_called()

    def test_bad_fixtures_are_rejected_before_launch(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = pathlib.Path(tmp) / "fixtures.yaml"
            for content in ("null", "- ask: []\n  expect: none", "- ask: hello", "- ask: hello\n  expect: none\n  hidden: value"):
                path.write_text(content)
                with mock.patch.object(route, "ask") as ask, contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(route.main(["--fixtures", str(path)]), 2)
                    ask.assert_not_called()

    def test_trials_start_clean_and_keep_their_seeded_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            fixtures = root / "fixtures.yaml"
            fixtures.write_text('- ask: "add an endpoint"\n  expect: coding-implement\n')
            projects = []
            output = stream(assistant(tool("Skill", skill="coding-implement")), terminal())
            def answer(project, text, model, timeout, artifacts):
                projects.append(str(project))
                self.assertFalse((project / "left-by-earlier-trial").exists())
                (project / "left-by-earlier-trial").write_text("state")
                artifacts.mkdir(parents=True, exist_ok=True)
                (artifacts / "stdout.jsonl").write_text(output)
                (artifacts / "stderr.txt").write_text("")
                return {**route.observation(output, 0), "sha256": hashlib.sha256(output.encode()).hexdigest()}
            out = root / "out.json"
            with mock.patch.object(route, "ask", answer), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(route.main(["--fixtures", str(fixtures), "--out", str(out)]), 0)
            report = json.loads(out.read_text())
            self.assertEqual(len(set(projects)), 3)
            actual = [(r["fixture_index"], r["trial_index"]) for r in report["order"]]
            expected = [(0, i) for i in range(3)]
            route.random.Random(20261206).shuffle(expected)
            self.assertEqual(actual, expected)

    def test_one_invalid_trial_is_not_hidden_by_a_majority(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            fixtures = root / "fixtures.yaml"
            fixtures.write_text('- ask: "add an endpoint"\n  expect: coding-implement\n')
            calls = []
            def answer(i, t, position, fixture, args, records, rule):
                calls.append(t)
                observed = route.observation(stream(assistant(tool("Skill", skill="coding-implement")), terminal()),
                                             23 if t == 0 else 0)
                return {**observed, "sha256": str(t), "trial_index": t}
            out = root / "out.json"
            with mock.patch.object(route, "trial", answer), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(route.main(["--fixtures", str(fixtures), "--out", str(out)]), 1)
            report = json.loads(out.read_text())
            self.assertEqual(report["invalid_trials"], 1)
            self.assertFalse(report["fixtures"][0]["routed"])


if __name__ == "__main__":
    unittest.main()
