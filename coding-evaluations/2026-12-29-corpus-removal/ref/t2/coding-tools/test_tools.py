#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import pathlib
import sys
import tempfile
import time
import unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
import engine  # noqa: E402
import refute  # noqa: E402


class Engine(unittest.TestCase):
    def test_strict_closes_every_object(self):
        got = engine.strict({"type": "object", "properties": {
            "a": {"type": "object", "properties": {"b": {"type": "string"}}},
            "c": {"type": "array", "items": {"type": "object", "properties": {}}}}})
        self.assertIs(got["additionalProperties"], False)
        self.assertIs(got["properties"]["a"]["additionalProperties"], False)
        self.assertIs(got["properties"]["c"]["items"]["additionalProperties"], False)

    def test_other_than_never_returns_the_running_engine(self):
        for running in engine.ENGINES["runs_on"]:
            self.assertNotEqual(engine.other_than(running), running)

    def test_other_than_refuses_an_unknown_engine(self):
        with self.assertRaises(engine.EngineError):
            engine.other_than("nosuchengine")

    def test_run_refuses_an_unknown_engine(self):
        with self.assertRaises(engine.EngineError):
            engine.run("nosuchengine", "p", {"type": "object"})

    def test_strict_reaches_nullable_objects_and_schema_lists(self):
        got = engine.strict({"anyOf": [{"type": "object", "properties": {}}],
                             "properties": {"n": {"type": ["object", "null"]}},
                             "type": "object"})
        self.assertIs(got["anyOf"][0]["additionalProperties"], False)
        self.assertIs(got["properties"]["n"]["additionalProperties"], False)

    def test_strict_refuses_to_narrow_a_map(self):
        with self.assertRaises(engine.EngineError):
            engine.strict({"type": "object", "additionalProperties": {"type": "string"}})

    def test_an_answer_that_misses_the_schema_is_not_an_answer(self):
        for bad in ({"verdict": "looks fine"}, {"refuted": "false", "reason": "",
                                               "what_would_settle_it": ""}):
            with self.assertRaises(engine.EngineError, msg=bad):
                engine.conforms(bad, refute.SCHEMA)
        engine.conforms({"refuted": False, "reason": "r", "what_would_settle_it": "w"},
                        refute.SCHEMA)

    def test_conforms_checks_enum_const_and_alternatives(self):
        engine.conforms(10 ** 400, {"type": "integer"})
        with self.assertRaises(engine.EngineError):
            engine.conforms("maybe", {"type": "string", "enum": ["yes", "no"]})
        with self.assertRaises(engine.EngineError):
            engine.conforms({"a": {}}, {"anyOf": [
                {"type": "object", "required": ["b"]}, {"type": "null"}]})
        engine.conforms(None, {"anyOf": [{"type": "object"}, {"type": "null"}]})
        engine.conforms(None, {"anyOf": [False, {"type": "null"}]})
        with self.assertRaises(engine.EngineError):
            engine.conforms(1, {"anyOf": [False]})
        for value, schema in (({"x": 1}, {"type": "object", "properties": {"x": False}}),
                              ([1], {"type": "array", "items": False})):
            with self.assertRaises(engine.EngineError, msg=schema):
                engine.conforms(value, schema)
        engine.conforms([], {"type": "array", "items": False})

    def test_a_boolean_is_not_a_number_in_const_or_enum(self):
        for value, schema in ((True, {"const": 1}), (True, {"enum": [1]}),
                              ([False], {"const": [0]})):
            with self.assertRaises(engine.EngineError, msg=schema):
                engine.conforms(value, schema)
        engine.conforms(1, {"enum": [1, 2]})

    def test_parse_takes_the_last_object_line(self):
        self.assertEqual(engine._parse("x", 'log line\n{"ok": true}\n'), {"ok": True})

    def test_parse_refuses_output_with_no_object(self):
        for body in ("[1, 2]\nnot json\n", '[\n{"ok": true}\n]', "null"):
            with self.subTest(body=body), self.assertRaises(engine.EngineError):
                engine._parse("x", body)

    def test_nonfinite_numbers_are_not_json_answers(self):
        for value in ("NaN", "Infinity", "-Infinity", "1e400"):
            with self.subTest(value=value), self.assertRaises(engine.EngineError):
                engine._parse("fixture", '{"number": ' + value + '}')
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value), self.assertRaises(engine.EngineError):
                engine.conforms(value, {"type": "number"})
        self.assertEqual(engine._parse("fixture", '{"number": ' + str(10 ** 400) + '}'),
                         {"number": 10 ** 400})

    def test_a_line_after_the_answer_does_not_stop_the_search(self):
        for tail in ("NaN", "1e400", "[" * 100000):
            with self.subTest(tail=tail[:8]):
                self.assertEqual(engine._parse("x", '{"ok": true}\n' + tail), {"ok": True})
        for log in ("NaN", "1e400"):
            with self.subTest(log=log):
                self.assertEqual(engine._parse("x", log + '\n{"ok": true}'), {"ok": True})

    def test_a_nested_line_is_not_the_answer_it_sits_in(self):
        answer = '{\n  "ok": false,\n  "checks": [\n    {"ok": true}\n  ]\n}'
        self.assertEqual(engine._parse("x", answer + "\ntokens used: 1234\n"),
                         {"ok": False, "checks": [{"ok": True}]})
        self.assertEqual(engine._parse("x", 'log [1/3] {done} "a [quote\n' + answer),
                         {"ok": False, "checks": [{"ok": True}]})
        for body in (answer.rsplit("\n", 2)[0],
                     '{"ok": false, "checks": [\n{"ok": true}\n',
                     '{"ok": false, "checks": [\n{"ok": true}\n]} trailing junk\n',
                     "log {\n" + answer):
            with self.subTest(body=body), self.assertRaises(engine.EngineError):
                engine._parse("x", body)

    def test_a_refused_answer_is_not_mined_for_a_nested_object(self):
        for body in ('{\n  "score": NaN,\n  "detail":\n    {"refuted": false}\n}',
                     '[\n  NaN,\n  {"refuted": true}\n]',
                     '{\n  "n": 1' + "0" * 5000 + ',\n  "d":\n    {"refuted": false}\n}'):
            with self.subTest(body=body[:20]), self.assertRaises(engine.EngineError):
                engine._parse("x", body)

    def test_unreadable_answers_are_engine_errors_with_their_reason(self):
        cases = {"too long to read": '{"n": 1' + "0" * 5000 + "}",
                 "nests too deeply": '{"x": ' + "[" * 100000 + "]" * 100000 + "}",
                 "non-finite": '{"n": NaN}'}
        for reason, body in cases.items():
            with self.subTest(reason=reason), self.assertRaisesRegex(engine.EngineError, reason):
                engine._parse("x", body)

    def test_a_deep_answer_is_an_engine_error_not_a_traceback(self):
        deep: list = []
        for _ in range(sys.getrecursionlimit() + 10):
            deep = [deep]
        with mock.patch.object(engine, "_ask", return_value={"ok": True, "x": deep}):
            with self.assertRaisesRegex(engine.EngineError, "nests too deeply"):
                engine.run("claude", "fixture", {"type": "object"})

    def test_a_schema_the_runner_cannot_check_is_the_callers_input(self):
        unsupported = json.dumps({"type": "object", "minProperties": 1})
        too_deep_to_load = '{"not": ' * 100000 + "{}" + "}" * 100000
        open_map = json.dumps({"type": "object", "properties": {
            "m": {"type": "object", "additionalProperties": {"type": "integer"}}}})
        for text in (unsupported, too_deep_to_load, open_map):
            with tempfile.TemporaryDirectory() as tmp, self.subTest(schema=text[:30]):
                prompt, path = pathlib.Path(tmp) / "p.txt", pathlib.Path(tmp) / "s.json"
                prompt.write_text("fixture", encoding="utf-8")
                path.write_text(text, encoding="utf-8")
                argv = ["engine.py", "codex", "--running", "claude",
                        "--prompt-file", str(prompt), "--schema", str(path)]
                err = io.StringIO()
                with mock.patch.object(sys, "argv", argv), \
                        mock.patch.object(engine, "_ask") as ask, \
                        contextlib.redirect_stderr(err):
                    self.assertEqual(engine.main(), 2, err.getvalue())
                ask.assert_not_called()
        deep: dict = {"type": "object"}
        for _ in range(sys.getrecursionlimit() + 10):
            deep = {"not": deep}
        with mock.patch.object(engine, "_ask") as ask, self.assertRaises(engine.Unchecked):
            engine.run("claude", "fixture", deep)
        ask.assert_not_called()

    def test_a_failed_process_cannot_supply_a_verdict(self):
        with self.assertRaisesRegex(engine.EngineError, "exited with status 7") as failure:
            engine._spawn("fixture", [sys.executable, "-c",
                          "import sys; print('{\"ok\": true}'); "
                          "print('checker failed', file=sys.stderr); sys.exit(7)"])
        self.assertIn("checker failed", str(failure.exception))

    def test_an_unreadable_answer_is_an_engine_error(self):
        def corrupt_answer(_name, argv):
            out = pathlib.Path(argv[argv.index("-o") + 1])
            out.write_bytes(b"\xff")
            return subprocess.CompletedProcess(argv, 0, "", "")

        with mock.patch.object(engine, "_spawn", side_effect=corrupt_answer):
            with self.assertRaisesRegex(engine.EngineError, "codex.*answer"):
                engine.run("codex", "fixture", engine.SELFTEST)

    def test_explicit_checker_does_not_bypass_running_engine_validation(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = pathlib.Path(tmp) / "prompt.txt"
            schema = pathlib.Path(tmp) / "schema.json"
            prompt.write_text("fixture", encoding="utf-8")
            schema.write_text(json.dumps(engine.SELFTEST), encoding="utf-8")
            argv = ["engine.py", "claude", "--running", "unknown",
                    "--prompt-file", str(prompt), "--schema", str(schema)]
            with mock.patch.object(sys, "argv", argv), \
                    mock.patch.object(engine, "run", return_value={"ok": True}) as run, \
                    contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                self.assertNotEqual(engine.main(), 0)
            run.assert_not_called()

    def test_malformed_schemas_are_not_silently_accepted(self):
        for schema in ({"anyOf": []}, {"oneOf": []}, {"enum": "yes"},
                       {"type": []}, {"type": ""}, {"required": "ok"},
                       {"properties": {"ok": 7}}, {"items": [False]},
                       {"not": {"type": "unsupported"}}):
            with self.subTest(schema=schema), self.assertRaises(engine.Unchecked):
                engine.conforms({"ok": True}, schema)

    def test_schema_preflight_happens_before_launching_an_engine(self):
        with mock.patch.object(engine, "_ask", return_value={}) as ask:
            with self.assertRaises(engine.Unchecked):
                engine.run("claude", "fixture", {"properties": {"absent": {"minimum": 0}}})
        ask.assert_not_called()

    def test_local_runner_failures_are_engine_errors(self):
        with mock.patch.object(engine, "_ask", side_effect=OSError("temporary files unavailable")):
            with self.assertRaisesRegex(engine.EngineError, "temporary files unavailable"):
                engine.run("claude", "fixture", engine.SELFTEST)
        with self.assertRaises(engine.EngineError):
            engine._spawn("fixture", [sys.executable, "-c", "pass", "\x00"])

    def test_main_requires_running(self):
        argv = sys.argv
        try:
            sys.argv = ["engine.py", "codex", "--prompt-file", "p", "--schema", "s"]
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(engine.main(), 2)
            self.assertIn("--running", err.getvalue())
        finally:
            sys.argv = argv

    def test_an_unreadable_prompt_or_schema_is_named(self):
        with tempfile.TemporaryDirectory() as tmp:
            good_prompt = pathlib.Path(tmp) / "prompt.txt"
            good_prompt.write_text("fixture", encoding="utf-8")
            good_schema = pathlib.Path(tmp) / "schema.json"
            good_schema.write_text('{"type": "object"}', encoding="utf-8")
            bad_prompt = pathlib.Path(tmp) / "bad-prompt.txt"
            bad_prompt.write_bytes(b"\xff")
            bad_schema = pathlib.Path(tmp) / "bad-schema.json"
            bad_schema.write_text('{"type": "object",}', encoding="utf-8")
            deep_schema = pathlib.Path(tmp) / "deep-schema.json"
            deep_schema.write_text("[" * 100000 + "]" * 100000, encoding="utf-8")
            for prompt, schema, named in ((bad_prompt, good_schema, bad_prompt),
                                          (good_prompt, bad_schema, bad_schema),
                                          (good_prompt, deep_schema, deep_schema),
                                          (tmp + "/missing.txt", good_schema, "missing.txt")):
                err = io.StringIO()
                with mock.patch.object(sys, "argv", ["engine.py", "--running", "claude",
                                                     "--prompt-file", str(prompt),
                                                     "--schema", str(schema)]), \
                        mock.patch.object(engine, "_ask") as ask, contextlib.redirect_stderr(err):
                    self.assertEqual(engine.main(), 2, named)
                ask.assert_not_called()
                self.assertIn(pathlib.Path(named).name, err.getvalue())


class Refute(unittest.TestCase):
    def test_an_unavailable_checker_does_not_erase_other_readings(self):
        answer = {"refuted": False, "reason": "checked", "what_would_settle_it": "fixture"}
        claims = [{"id": "one", "claim": "fixture"}]
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["refute.py", "claims.json", "--running", "claude", "--json"]), \
                mock.patch.object(refute, "load_claims", return_value=claims), \
                mock.patch.object(refute, "refuters", return_value=["codex", "agy"]), \
                mock.patch.object(refute, "ask", side_effect=[engine.EngineError("failed"), answer]), \
                contextlib.redirect_stdout(output):
            self.assertEqual(refute.main(), 0)
        result = json.loads(output.getvalue())[0]
        self.assertEqual(result["verdict"], "STANDS")
        self.assertEqual(result["independent_readings"], 1)
        self.assertEqual(result["unreachable"], {"codex": "failed"})
        self.assertEqual(result["votes"], {"agy": answer})

    def test_a_run_with_no_readings_fails(self):
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["refute.py", "claims.json", "--running", "claude", "--json"]), \
                mock.patch.object(refute, "load_claims", return_value=[{"id": "one", "claim": "fixture"}]), \
                mock.patch.object(refute, "refuters", return_value=["codex"]), \
                mock.patch.object(refute, "ask", side_effect=engine.EngineError("failed")), \
                contextlib.redirect_stdout(output):
            self.assertEqual(refute.main(), 1)
        result = json.loads(output.getvalue())[0]
        self.assertEqual(result["verdict"], "UNCHECKED")
        self.assertEqual(result["independent_readings"], 0)

    def test_unreadable_claims_are_refused_naming_the_file(self):
        bodies = {"deep": ("[" * 100000 + "]" * 100000).encode(),
                  "comma": b'[{"claim": "x",}]', "bytes": b"\xff"}
        with tempfile.TemporaryDirectory() as tmp:
            for kind, body in bodies.items():
                claims = pathlib.Path(tmp) / f"claims-{kind}.json"
                claims.write_bytes(body)
                err = io.StringIO()
                with mock.patch.object(sys, "argv", ["refute.py", str(claims), "--running", "claude"]), \
                        mock.patch.object(refute, "ask") as ask, contextlib.redirect_stderr(err):
                    self.assertEqual(refute.main(), 1, kind)
                ask.assert_not_called()
                self.assertIn(claims.name, err.getvalue(), kind)
                self.assertNotIn("Traceback", err.getvalue(), kind)

    def test_verdicts(self):
        yes, no = {"refuted": True}, {"refuted": False}
        self.assertEqual(refute.verdict({}), "UNCHECKED")
        self.assertEqual(refute.verdict({"a": yes, "b": yes}), "REFUTED")
        self.assertEqual(refute.verdict({"a": no, "b": no}), "STANDS")
        self.assertEqual(refute.verdict({"a": yes, "b": no}), "CONTESTED")

    def test_a_non_boolean_vote_is_refused(self):
        with self.assertRaises(ValueError):
            refute.verdict({"a": {"refuted": "false"}})

    def test_pool_excludes_the_running_engine(self):
        for running in engine.ENGINES["runs_on"]:
            self.assertNotIn(running, refute.refuters(running))

    def test_claims_without_a_claim_are_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            for body in ([], [{"id": "a"}], [{"claim": "  "}], "text", 3):
                p = pathlib.Path(tmp) / "c.json"
                p.write_text(json.dumps(body), encoding="utf-8")
                with self.assertRaises(ValueError, msg=body):
                    refute.load_claims(str(p))

    def test_a_single_claim_object_is_accepted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "c.json"
            p.write_text(json.dumps({"id": "a", "claim": "x"}), encoding="utf-8")
            self.assertEqual(refute.load_claims(str(p)), [{"id": "a", "claim": "x"}])


class Round4(unittest.TestCase):


    def test_schema_keywords_are_checked_or_refused(self):
        for value, schema in (({}, {"allOf": [{"required": ["x"]}]}),
                              ("a", {"not": {"type": "string"}}),
                              ({"x": 1, "y": 2}, {"type": "object", "properties": {"x": {}},
                                                  "additionalProperties": False}),
                              (-1, {"minimum": 0}),
                              ({"a": 1}, {"properties": {"a": {"$ref": "#/x"}}})):
            with self.assertRaises(engine.EngineError, msg=schema):
                engine.conforms(value, schema)
        engine.conforms({"x": 1}, {"title": "t", "properties": {"x": {"description": "d"}}})

    def test_an_unchecked_keyword_is_never_absorbed_by_a_combinator(self):
        for schema in ({"not": {"minimum": 0}},
                       {"anyOf": [{"minimum": 0}, {"type": "integer"}]},
                       {"oneOf": [{"maximum": 0}]}):
            with self.assertRaises(engine.Unchecked, msg=schema):
                engine.conforms(1, schema)

    def test_make_hooks_replaces_a_dangling_hook_link_only_when_forced(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q", tmp], check=True, env=env)
            (pathlib.Path(tmp) / "coding-tools" / "githooks").mkdir(parents=True)
            for f in ("Makefile", "coding-tools/githooks/pre-commit"):
                (pathlib.Path(tmp) / f).write_bytes((root / f).read_bytes())
            hook = pathlib.Path(tmp) / ".git" / "hooks" / "pre-commit"
            hook.parent.mkdir(exist_ok=True)
            hook.symlink_to("/nonexistent/hook")
            plain = subprocess.run(["make", "-s", "hooks"], cwd=tmp, env=env,
                                   capture_output=True, text=True)
            self.assertIn("refusing", plain.stdout)
            forced = subprocess.run(["make", "-s", "hooks", "FORCE=1"], cwd=tmp, env=env,
                                    capture_output=True, text=True)
            self.assertEqual(forced.returncode, 0, forced.stdout + forced.stderr)
            self.assertFalse(hook.is_symlink())

    def test_make_hooks_accepts_a_hooks_directory_inside_the_worktree(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q", tmp], check=True, env=env)
            subprocess.run(["git", "-C", tmp, "config", "core.hooksPath", ".githooks"],
                           check=True, env=env)
            (pathlib.Path(tmp) / "coding-tools" / "githooks").mkdir(parents=True)
            for f in ("Makefile", "coding-tools/githooks/pre-commit"):
                (pathlib.Path(tmp) / f).write_bytes((root / f).read_bytes())
            r = subprocess.run(["make", "-s", "hooks"], cwd=tmp, env=env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((pathlib.Path(tmp) / ".githooks" / "pre-commit").exists())

    def test_make_hooks_never_deletes_its_own_source(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q", tmp], check=True, env=env)
            subprocess.run(["git", "-C", tmp, "config", "core.hooksPath",
                            "coding-tools/githooks"], check=True, env=env)
            (pathlib.Path(tmp) / "coding-tools" / "githooks").mkdir(parents=True)
            for f in ("Makefile", "coding-tools/githooks/pre-commit"):
                (pathlib.Path(tmp) / f).write_bytes((root / f).read_bytes())
            r = subprocess.run(["make", "-s", "hooks"], cwd=tmp, env=env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((pathlib.Path(tmp) / "coding-tools/githooks/pre-commit").exists())

    def test_make_hooks_recreates_a_missing_hooks_directory(self):
        root = pathlib.Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
            env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
            subprocess.run(["git", "init", "-q", tmp], check=True, env=env)
            (pathlib.Path(tmp) / "coding-tools" / "githooks").mkdir(parents=True)
            for f in ("Makefile", "coding-tools/githooks/pre-commit"):
                (pathlib.Path(tmp) / f).write_bytes((root / f).read_bytes())
            subprocess.run(["rm", "-rf", f"{tmp}/.git/hooks"], check=True)
            r = subprocess.run(["make", "-s", "hooks"], cwd=tmp, env=env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertTrue((pathlib.Path(tmp) / ".git" / "hooks" / "pre-commit").exists())

    def test_strict_leaves_literals_and_refuses_open_maps(self):
        got = engine.strict({"type": "object",
                             "properties": {"k": {"const": {"type": "object"}}}})
        self.assertEqual(got["properties"]["k"]["const"], {"type": "object"})
        with self.assertRaises(engine.EngineError):
            engine.strict({"type": "object", "additionalProperties": True})

    def test_spawn_failures_are_engine_errors(self):
        with self.assertRaises(engine.EngineError):
            engine._spawn("x", [sys.executable, "-c", "pass", "x" * (os.sysconf("SC_ARG_MAX") + 1)])
        r = engine._spawn("x", [sys.executable, "-c",
                                "import sys; sys.stdout.buffer.write(b'\\xff{}')"])
        self.assertIn("{}", r.stdout)
        self.assertEqual(engine._as_argument("--- task"), "\n--- task")

    def test_an_engine_does_not_read_the_callers_stdin(self):
        script = ("import sys, engine; r = engine._spawn('x', [sys.executable, '-c', "
                  "'import sys; print(repr(sys.stdin.read()))']); print(r.stdout)")
        r = subprocess.run([sys.executable, "-c", script], input="INJECTED", text=True,
                           capture_output=True, cwd=pathlib.Path(engine.__file__).parent)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("INJECTED", r.stdout)

    def running(self, pid: int) -> bool:
        try:
            os.kill(pid, 0)
            return pathlib.Path(f"/proc/{pid}/stat").read_text().split()[2] != "Z"
        except ProcessLookupError:
            return False
        except FileNotFoundError:
            return not pathlib.Path("/proc/self/stat").exists()

    def test_a_timeout_stops_what_the_engine_started(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = pathlib.Path(tmp) / "pid"
            child = ("import subprocess, sys, time; "
                     "p = subprocess.Popen(['sleep', '60']); "
                     f"open({str(pidfile)!r}, 'w').write(str(p.pid)); time.sleep(60)")
            with mock.patch.object(engine, "TIMEOUT", 2), \
                    self.assertRaisesRegex(engine.EngineError, "did not answer"):
                engine._spawn("x", [sys.executable, "-c", child])
            pid = int(pidfile.read_text())
            deadline = time.monotonic() + 10
            while self.running(pid) and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertFalse(self.running(pid), "the engine's own child outlived the timeout")

    def test_a_timeout_returns_when_something_outside_the_group_holds_the_pipe(self):
        child = ("import os, time\n"
                 "if os.fork() == 0:\n    os.setsid(); time.sleep(8); os._exit(0)\n"
                 "time.sleep(60)")
        start = time.monotonic()
        with mock.patch.object(engine, "TIMEOUT", 1), \
                self.assertRaisesRegex(engine.EngineError, "did not answer"):
            engine._spawn("x", [sys.executable, "-c", child])
        self.assertLess(time.monotonic() - start, 6)


    def test_make_refute_requires_the_running_engine(self):
        r = subprocess.run(["make", "-s", "-C", str(pathlib.Path(__file__).resolve().parent.parent),
                            "refute", "CLAIMS=x.json"], capture_output=True, text=True)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("RUNNING", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=1)
