#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "session.py"
HOST = Path(__file__).resolve().parent.parent / ".claude" / "settings.json"


class Session(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.git("init", "-q")
        (self.root / "a.py").write_text("a = 1\n", encoding="utf-8")
        self.commit()

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", *args],
                       cwd=self.root, check=True, capture_output=True)

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-qm", "x")

    def hook(self, command: str, **event) -> str:
        done = subprocess.run([sys.executable, "-B", str(TOOL), command], capture_output=True, text=True, check=True,
                              input=json.dumps({"session_id": "s/1", "cwd": str(self.root), **event}))
        return done.stdout

    def test_a_note_the_session_added_and_committed_blocks_the_stop(self):
        self.hook("start")
        (self.root / "a.py").write_text("a = 1  # " + "TODO later\nbreakpoint()\n", encoding="utf-8")
        self.commit()
        said = json.loads(self.hook("stop"))
        self.assertEqual(said["decision"], "block")
        self.assertIn("a.py:1: TODO", said["reason"])
        self.assertIn("a.py:2: breakpoint()", said["reason"])

    def test_a_clean_session_stops(self):
        self.hook("start")
        (self.root / "a.py").write_text("a = 2\n", encoding="utf-8")
        self.assertEqual(self.hook("stop"), "")

    def test_what_was_dirty_before_the_session_is_not_its_own(self):
        (self.root / "theirs.py").write_text("# " + "TODO theirs\n", encoding="utf-8")
        self.hook("start")
        self.assertEqual(self.hook("stop"), "")

    def test_a_repository_without_a_commit_is_held_from_the_empty_tree(self):
        for committed in (False, True):
            with self.subTest(committed=committed), tempfile.TemporaryDirectory() as new:
                self.root = Path(new).resolve()
                self.git("init", "-q")
                (self.root / "theirs.py").write_text("breakpoint()\n", encoding="utf-8")
                self.git("add", "-A")
                self.hook("start")
                self.assertEqual(self.hook("stop"), "")
                (self.root / "a.py").write_text("breakpoint()\n", encoding="utf-8")
                if committed:
                    self.commit()
                said = json.loads(self.hook("stop"))["reason"]
                self.assertIn("a.py:1: breakpoint()", said)
                self.assertNotIn("theirs.py", said)

    def test_a_resumed_session_keeps_its_first_base(self):
        self.hook("start")
        (self.root / "a.py").write_text("breakpoint()\n", encoding="utf-8")
        self.commit()
        self.hook("start")
        self.assertIn("block", self.hook("stop"))

    def test_the_stop_is_blocked_once(self):
        self.hook("start")
        (self.root / "a.py").write_text("breakpoint()\n", encoding="utf-8")
        self.assertEqual(self.hook("stop", stop_hook_active=True), "")

    def test_outside_a_repository_nothing_is_held(self):
        with tempfile.TemporaryDirectory() as bare:
            self.assertEqual(self.hook("start", cwd=bare) + self.hook("stop", cwd=bare), "")

    def test_install_keeps_the_hosts_settings_and_repeats_nothing(self):
        path = self.root / ".claude" / "settings.local.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"model": "x", "hooks": {"Stop": [{"hooks": []}]}}), encoding="utf-8")
        for _ in range(2):
            subprocess.run([sys.executable, "-B", str(TOOL), "install", str(self.root)], check=True, capture_output=True)
        settings = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual((settings["model"], len(settings["hooks"]["Stop"]), len(settings["hooks"]["PreToolUse"])), ("x", 2, 1))

    def test_this_repository_wires_every_event_to_a_tool_that_exists(self):
        hooks = json.loads(HOST.read_text(encoding="utf-8"))["hooks"]
        self.assertEqual(set(hooks), {"PreToolUse", "SessionStart", "Stop"})
        for entries in hooks.values():
            tool = entries[0]["hooks"][0]["command"].split("/coding-tools/")[1].split()[0]
            self.assertTrue((TOOL.parent / tool).is_file(), tool)


if __name__ == "__main__":
    unittest.main()
