#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

import guard

TOOL = Path(__file__).resolve().parent / "guard.py"

DENIED = ("git commit --no-verify -m x", "git commit -nm x", "git commit -anm x", "git push --no-verify", "cd a && git -C b commit -n",
          "git -c core.hooksPath=/dev/null rebase --no-verify main", "GIT_EDITOR=true git commit --no-verify",
          "bash -c 'git commit --no-verify -m x'", "git add a\ngit commit --no-verify -m \"it's\"",
          "git commit --no-verify -F - <<'E'\ndon't\nE")
ASKED = ("git push --force", "git push -f origin x", "git push --force-with-lease", "git push origin +x", "git push origin :x",
         "git push -d origin x", "git reset --hard HEAD~1", "git clean -fd", "git checkout -- a.py", "git checkout .",
         "git restore a.py", "git restore --staged --worktree a.py", "git stash drop", "git stash clear", "git branch -D x",
         "git reflog expire --all", "git status; git reset --hard", "sudo git clean -xf", "(git reset --hard)",
         "if git reset --hard HEAD; then echo done; fi", "if a; then b; elif git clean -fd; then c; fi",
         "while ! git push -f; do sleep 1; done", "until git stash drop; do :; done", "coproc git reset --hard")
FREE = ("git commit -m 'no --no-verify here'", "git commit -m x -- -n", "git push origin x", "git push -u origin x", "git reset HEAD~1",
        "git clean -nfd", "git checkout -b x", "git checkout main", "git restore --staged a.py", "git stash", "git stash pop --index",
        "git branch -d x", "git log -n 5", "grep -- --no-verify a.sh", "echo git push --force", "git diff", "git commit --amend -m n",
        "make check", "", "git")


class Guard(unittest.TestCase):
    def decided(self, line: str) -> str | None:
        done = subprocess.run([sys.executable, "-B", str(TOOL)], capture_output=True, text=True, check=True,
                              input=json.dumps({"tool_name": "Bash", "tool_input": {"command": line}}))
        return json.loads(done.stdout)["hookSpecificOutput"]["permissionDecision"] if done.stdout else None

    def test_each_command_gets_its_decision(self):
        for want, lines in (("deny", DENIED), ("ask", ASKED), (None, FREE)):
            for line in lines:
                with self.subTest(line=line):
                    self.assertEqual((guard.verdict(line) or (None,))[0], want)

    def test_the_hook_answers_in_the_form_the_host_reads(self):
        self.assertEqual([self.decided(line) for line in (DENIED[0], ASKED[0], FREE[0])], ["deny", "ask", None])

    def test_a_refusal_outranks_a_question(self):
        self.assertEqual(guard.verdict("git reset --hard && git commit -n -m x")[0], "deny")

    def test_an_unreadable_event_stops_the_command(self):
        done = subprocess.run([sys.executable, "-B", str(TOOL)], capture_output=True, text=True, input="{")
        self.assertEqual(done.returncode, 2)

    def test_another_tool_is_left_alone(self):
        done = subprocess.run([sys.executable, "-B", str(TOOL)], capture_output=True, text=True,
                              input=json.dumps({"tool_name": "Read", "tool_input": {"file_path": "x"}}))
        self.assertEqual((done.returncode, done.stdout), (0, ""))


if __name__ == "__main__":
    unittest.main()
