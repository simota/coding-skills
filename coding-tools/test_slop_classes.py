#!/usr/bin/env python3
from __future__ import annotations

import pathlib
import re
import unittest

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
CLASSES = yaml.safe_load((ROOT / "coding-registry" / "slop.yaml").read_text(encoding="utf-8"))["classes"]


def _class(title: str) -> dict:
    return next(c for c in CLASSES if c["title"] == title)


def exempts_lean_builtins(tool: str) -> bool:
    return re.search(r"other than propext, Classical\.choice and Quot\.sound", tool) is not None


def judges_sorry_against_the_base(tool: str) -> bool:
    return "sorryAx included" in tool and re.search(r"sorryAx,? or\b", tool) is None


def gives_a_new_theorem_a_baseline(tool: str) -> bool:
    return "the base commit's own declarations" in tool


class ProofThatProvesNothing(unittest.TestCase):
    def setUp(self):
        c = _class("A proof that proves nothing")
        self.body = " ".join(c["body"].split())
        self.check = self.body.split("**Check:**", 1)[1]
        self.axioms_tool = next(t for t in c["tools"] if "#print axioms" in t)

    def test_a_narrowed_precondition_is_the_defect_and_a_relaxed_one_is_not(self):
        self.assertNotRegex(self.body, r"weaken\w*\s+`requires`")
        self.assertRegex(self.check, r"`requires`[^.;]*narrow")
        self.assertRegex(self.check, r"`ensures`[^.;]*weaken")

    def test_the_precondition_must_admit_every_required_input_not_just_one(self):
        self.assertNotIn("one input the precondition admits", self.check)
        self.assertIn("every input the requirement covers", self.check)

    def test_the_axioms_lean_itself_supplies_do_not_fire_the_gate(self):
        self.assertTrue(exempts_lean_builtins(self.axioms_tool))
        self.assertFalse(exempts_lean_builtins(
            "Lean #print axioms: sorryAx, or propext, Classical.choice and Quot.sound"))

    def test_a_sorry_already_at_the_base_does_not_fire_the_gate(self):
        self.assertTrue(judges_sorry_against_the_base(self.axioms_tool))
        self.assertFalse(judges_sorry_against_the_base(
            "Lean #print axioms: sorryAx, or an axiom absent at the base commit"))

    def test_a_new_theorem_is_judged_against_the_axioms_the_base_declared(self):
        self.assertTrue(gives_a_new_theorem_a_baseline(self.axioms_tool))
        self.assertFalse(gives_a_new_theorem_a_baseline(
            "Lean #print axioms: an axiom absent from its output at the base commit"))

    def test_the_tool_and_the_check_judge_a_new_axiom_alike(self):
        self.assertRegex(self.check, r"escape hatch[^.;]*(adds|in the diff)")
        self.assertNotIn("the repo never declared", self.axioms_tool)
        self.assertRegex(self.axioms_tool, r"base commit")


if __name__ == "__main__":
    unittest.main()
