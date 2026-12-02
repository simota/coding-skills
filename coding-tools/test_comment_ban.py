#!/usr/bin/env python3
from __future__ import annotations

import ast
import io
import re
import subprocess
import sys
import tempfile
import tokenize
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"


def read(*parts: str) -> str:
    return SKILLS.joinpath(*parts).read_text(encoding="utf-8")


def line_starting(page: str, opening: str) -> str:
    return next(line for line in page.splitlines() if line.startswith(opening))


def bullet(page: str, opening: str) -> str:
    return re.search(rf"^{re.escape(opening)}.*?(?=^- |^\n|\Z)", page, re.S | re.M).group(0)


KEPT = {
    "a cited outside constraint": r"outside\s+constraint",
    "a directive a tool reads": r"directive\s+a\s+tool\s+reads",
    "a licence or provenance header": r"licence\s+or\s+provenance\s+header",
    "a test's oracle identifier": r"oracle\s+identifier",
}

LAY_ROW = line_starting(read("coding-setup", "playbooks", "lay.md"), "| Code carries no comment")
HOST_RULE, HOST_GATE = (cell.strip() for cell in LAY_ROW.strip("|").split(" | "))

SAMPLES = {
    "marker.py": "x = 1  #TODO(agent): OUT-OF-SCOPE the workaround under this\n"
                 "#TODO(agent): DEFERRED finish the last case\n",
    "kept.py": "#!/usr/bin/env python3\n# type: ignore\nimport os  # noqa: F401\n"
               "# upstream issue #123: the API returns seconds\nz = 3\n",
    "plain.py": "# Explain the calculation\nx = 1\n",
    "commented_out.py": "# x = compute(1)\ny = 2\n",
    "fixme.py": "# FIXME: workaround until upstream ships\ny = 2\n",
    "hack.py": "# HACK: just in case\ny = 2\n",
    "bare_todo.py": "# TODO: later\ny = 2\n",
}


def gate_exit(sample: str) -> int:
    codes = re.findall(r"`([A-Z]+\d*)`", re.search(r"ruff ((?:`[A-Z]+\d*`(?:, )?)+)", HOST_GATE).group(1))
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / sample
        path.write_text(SAMPLES[sample], encoding="utf-8")
        return subprocess.run([sys.executable, "-m", "ruff", "check", "--no-cache", "--isolated",
                               "--select", ",".join(codes), str(path)],
                              capture_output=True).returncode


class KeptKinds(unittest.TestCase):
    def assert_names_every_kept_kind(self, text: str, where: str) -> None:
        for kind, pattern in KEPT.items():
            with self.subTest(where=where, kind=kind):
                self.assertRegex(text, pattern)

    def test_contract_never_trims_every_kept_kind(self):
        never_trimmed = re.search(r"Never trimmed:.*?\.", read("_coding", "CONTRACT.md"), re.S).group(0)
        self.assert_names_every_kept_kind(never_trimmed, "CONTRACT.md")

    def test_refactor_leaves_a_cited_outside_constraint(self):
        rule = bullet(read("coding-refactor", "SKILL.md"), "- Always: leave no comment")
        self.assertRegex(rule, KEPT["a cited outside constraint"])
        self.assertIn("`_coding/CONTRACT.md`", rule)

    def test_host_rules_cannot_cite_the_contract_so_they_name_every_kept_kind(self):
        templates = read("coding-setup", "reference", "templates.md")
        self.assert_names_every_kept_kind(line_starting(templates, "- No comment in code"), "templates.md")
        self.assert_names_every_kept_kind(HOST_RULE, "lay.md")

    def test_no_rule_keeps_a_residual_note(self):
        templates = read("coding-setup", "reference", "templates.md")
        never_trimmed = re.search(r"Never trimmed:.*?\.", read("_coding", "CONTRACT.md"), re.S).group(0)
        for where, text in (("CONTRACT.md", never_trimmed), ("lay.md", HOST_RULE),
                            ("templates.md", line_starting(templates, "- No comment in code"))):
            with self.subTest(where=where):
                self.assertNotRegex(text, r"`#TODO\(agent\):`\s+marker")


class Gate(unittest.TestCase):
    def test_gate_passes_what_the_rule_keeps(self):
        self.assertEqual(gate_exit("kept.py"), 0)

    def test_gate_fails_on_a_planted_excuse(self):
        for sample in ("commented_out.py", "fixme.py", "hack.py", "bare_todo.py", "marker.py"):
            with self.subTest(sample=sample):
                self.assertNotEqual(gate_exit(sample), 0)

    def test_what_the_gate_cannot_see_is_named_discipline(self):
        self.assertEqual(gate_exit("plain.py"), 0)
        self.assertIn("discipline", HOST_GATE)

    def test_gate_red_on_the_untouched_tree_is_not_wired(self):
        self.assertRegex(HOST_GATE, r"[Rr]ed on the untouched tree, they are not wired")
        self.assertIn("`coding-refactor`", HOST_GATE)


sys.path.insert(0, str(ROOT / "coding-tools"))
from fences import live_text  # noqa: E402

TOOLS = ROOT / "coding-tools"
CONFIG = [ROOT / "Makefile", TOOLS / "githooks" / "pre-commit", TOOLS / "ruff.toml",
          TOOLS / "requirements.txt", *sorted((ROOT / "coding-registry").glob("*.yaml")),
          *sorted((ROOT / ".github" / "workflows").glob("*.yml"))]
HEDGE = re.compile(r"(?i)\b(probably|maybe|perhaps|hopefully|should work|for now|just in case|"
                   r"might|seems?|etc)\b|たぶん|おそらく|とりあえず|一旦|暫定|様子見|念のため")
QUOTED = re.compile(r'"[^"]*"|“[^”]*”|「[^」]*」')


def python_comments(source: str) -> list[int]:
    return [tok.start[0] for tok in tokenize.generate_tokens(io.StringIO(source).readline)
            if tok.type == tokenize.COMMENT
            and not (tok.start[0] == 1 and tok.string.startswith("#!"))
            and not re.fullmatch(r"#\s*noqa(:\s*[A-Z]+\d+(\s*,\s*[A-Z]+\d+)*)?", tok.string)]


def docstrings(source: str) -> list[int]:
    return [node.body[0].lineno for node in ast.walk(ast.parse(source))
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and node.body and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str)]


def config_comments(source: str) -> list[int]:
    found = []
    for number, line in enumerate(source.splitlines(), 1):
        if number == 1 and line.startswith("#!"):
            continue
        bare = QUOTED.sub("", re.sub(r"'[^']*'", "", line))
        if bare.lstrip().startswith("#") or re.search(r"\s#(\s|$)", bare):
            found.append(number)
    return found


def hedges(markdown: str) -> list[int]:
    return [line + 1 for line, text in sorted(live_text(markdown).items())
            if HEDGE.search(QUOTED.sub("", text))]


class OwnTree(unittest.TestCase):
    def test_the_checks_fire_on_a_planted_sample(self):
        self.assertEqual(python_comments("x = 1  # why\n"), [1])
        self.assertEqual(python_comments("#!/usr/bin/env python3\nimport os  # noqa: F401\n"), [])
        self.assertEqual(docstrings('def f():\n    """Explain."""\n    return 1\n'), [2])
        self.assertEqual(config_comments("a: 1  # why\n# note\nb: '#x'\n"), [1, 2])
        self.assertEqual(hedges("This probably works.\nNo \"probably\" here.\n`maybe`\n暫定対応\n"), [1, 4])

    def test_the_tools_carry_no_comment_and_no_docstring(self):
        for path in sorted(TOOLS.glob("*.py")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(path=path.name):
                self.assertEqual(python_comments(source), [])
                self.assertEqual(docstrings(source), [])

    def test_the_config_carries_no_comment(self):
        for path in CONFIG:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertEqual(config_comments(path.read_text(encoding="utf-8")), [])

    def test_the_pages_carry_no_hedge(self):
        pages = [ROOT / "README.md", *sorted(SKILLS.rglob("*.md")),
                 *sorted((ROOT / "coding-registry" / "delivered").glob("*.md"))]
        for path in pages:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertEqual(hedges(path.read_text(encoding="utf-8")), [])

    def test_no_document_restates_the_code(self):
        self.assertFalse((ROOT / "docs").exists())


if __name__ == "__main__":
    unittest.main()
