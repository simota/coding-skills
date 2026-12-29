#!/usr/bin/env python3
from __future__ import annotations

import os.path
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote, urlsplit

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.dont_write_bytecode = True
from fences import code_spans, h2_lines, leading_code, links, live_text, marker_lines  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FAILURES: list[str] = []


def fail(rule: str, msg: str) -> None:
    FAILURES.append(f"{rule}: {msg}")


class UniqueKeyLoader(yaml.SafeLoader):

    def construct_mapping(self, node, deep=False):
        seen = set()
        for key_node, _ in node.value:
            if key_node.tag == "tag:yaml.org,2002:merge":
                continue
            key = self.construct_object(key_node, deep=deep)
            try:
                if key in seen:
                    raise yaml.constructor.ConstructorError(
                        "while constructing a mapping", node.start_mark,
                        f"found duplicate key {key!r}", key_node.start_mark)
                seen.add(key)
            except TypeError:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping", node.start_mark,
                    "found an unhashable key", key_node.start_mark) from None
        return super().construct_mapping(node, deep=deep)


class RegistryLoadError(ValueError):
    pass


def load(name: str):
    label = f"coding-registry/{name}"
    try:
        with (ROOT / label).open(encoding="utf-8") as fh:
            return yaml.load(fh, Loader=UniqueKeyLoader)
    except yaml.YAMLError as error:
        mark = getattr(error, "problem_mark", None)
        if mark is not None:
            label += f":{mark.line + 1}:{mark.column + 1}"
        problem = getattr(error, "problem", None) or str(error).splitlines()[0]
        raise RegistryLoadError(f"{label}: invalid YAML: {problem}") from error
    except UnicodeError as error:
        raise RegistryLoadError(f"{label}: not valid UTF-8: {error}") from error
    except OSError as error:
        raise RegistryLoadError(f"{label}: cannot read registry: {error.strerror or error}") from error


COUNT = "a positive integer"
TEXT = "a non-empty string"
NONEMPTY = "non-empty"
STRINGS = [str]
LIMITS = ("skill_md_lines", "description_chars", "playbook_lines", "playbooks_per_skill",
          "shared_file_lines", "shared_lines_total", "skills_max", "routes_max",
          "route_stages_max", "repo_md_lines_total")
SHAPES = {
    "harness.yaml": {
        "set": TEXT, "prefix": TEXT, "shared_dir": TEXT, "skills_dir": str,
        "platform_dirs": STRINGS, "limits": {"*": COUNT, **dict.fromkeys(LIMITS, COUNT)},
        "permission_classes": {"*": {"tools": str, "writes?": bool}},
        "forbidden_description_terms": STRINGS, "engines?": dict, "refutation?": dict,
        "linked_tools?": {"*": ("all", STRINGS)},
        "finding_visuals?": {"playbook?": str, "contract?": str, "why?": str,
                             "required_of?": STRINGS, "forms?": STRINGS,
                             "triggers?": STRINGS, "floor?": STRINGS},
        "vocabulary": {"*": STRINGS, "patterns": STRINGS, "evidence_levels": STRINGS,
                       "residual_classes": STRINGS},
        "document_labels": STRINGS,
        "label_by_path": {"*": str}, "reference_headers": STRINGS,
        "source_authorities?": {"*": (str, None)}, "source_none_marker?": str,
        "verified_markers?": STRINGS, "external_paths?": STRINGS, "rot_patterns": STRINGS,
        "signature": {"name": TEXT, "contract": TEXT, "vocabulary": TEXT,
                      "required_of": STRINGS, "own_word": TEXT},
        "delivered": {"*": {"section": str, "only?": str}},
    },
    "capabilities.yaml": {"*": {"class?": str, "does?": STRINGS, "signals?": STRINGS,
                                "not?": [{"what?": str, "go?": str}]}},
    "routes.yaml": {"*": {"pattern?": str, "chain": (NONEMPTY, STRINGS)}},
}


def misshapen(value, shape, where: str) -> list[str]:
    at = where or "the file"
    if shape is TEXT:
        return [] if isinstance(value, str) and value.strip() else [f"{at} must be {TEXT}"]
    if shape is None:
        return [] if value is None else [f"{at} must be null"]
    if shape is COUNT:
        return [] if type(value) is int and value > 0 else [f"{at} must be {COUNT}"]
    if isinstance(shape, str):
        return [] if value == shape else [f"{at} must be {shape!r}"]
    if isinstance(shape, tuple) and shape[0] is NONEMPTY:
        if isinstance(value, list) and not value:
            return [f"{at} must not be empty"]
        return misshapen(value, shape[1], where)
    if isinstance(shape, tuple):
        tried = [misshapen(value, option, where) for option in shape]
        if all(tried):
            return [f"{at} must be one of: " + "; or ".join(
                p[0].removeprefix(at + " must be ") for p in tried)]
        return []
    if isinstance(shape, type):
        ok = isinstance(value, shape) and not (shape is int and isinstance(value, bool))
        return [] if ok else [f"{at} must be a {shape.__name__}"]
    if isinstance(shape, list):
        if not isinstance(value, list):
            return [f"{at} must be a list"]
        return [p for i, item in enumerate(value) for p in misshapen(item, shape[0], f"{where}[{i}]")]
    if not isinstance(value, dict):
        return [f"{at} must be a mapping"]
    problems = []
    if "*" in shape:
        for key, item in value.items():
            if not isinstance(key, str):
                problems.append(f"{at}: key {key!r} must be a string")
            problems += misshapen(item, shape.get(key, shape["*"]),
                                  f"{where}.{key}" if where else str(key))
        for key in shape:
            if key != "*" and key not in value:
                problems.append(f"{where}.{key} is missing" if where else f"{key} is missing")
        return problems
    for key, sub in shape.items():
        name = key.rstrip("?")
        path = f"{where}.{name}" if where else name
        if name in value:
            problems += misshapen(value[name], sub, path)
        elif not key.endswith("?"):
            problems.append(f"{path} is missing")
    return problems


try:
    H = load("harness.yaml")
    CAP = load("capabilities.yaml")
    ROUTES = load("routes.yaml")
    FIX = load("fixtures.yaml")
except RegistryLoadError as error:
    print(f"V0: {error}", file=sys.stderr)
    raise SystemExit(1) from None
_SHAPE_PROBLEMS = [f"coding-registry/{name}: {p}" for name, data in (("harness.yaml", H), ("capabilities.yaml", CAP),
                                        ("routes.yaml", ROUTES))
                   for p in misshapen(data, SHAPES[name], "")]
if not _SHAPE_PROBLEMS:
    _named = H["signature"].get("vocabulary")
    if _named is not None and _named not in H["vocabulary"]:
        _SHAPE_PROBLEMS.append(f"coding-registry/harness.yaml: signature.vocabulary must "
                               f"name a vocabulary list, not {_named!r}")
if _SHAPE_PROBLEMS:
    for problem in _SHAPE_PROBLEMS:
        print(f"V0: {problem}", file=sys.stderr)
    raise SystemExit(1)

LIM = H["limits"]
VOCAB = H["vocabulary"]
PREFIX = H["prefix"]
SET = H["set"]
SHARED = H["shared_dir"]
ROUTING_FILE = f"{SHARED}/ROUTING.md"
SIGNATURE = H["signature"]
PLATFORM_DIRS = set(H["platform_dirs"])

SKILLS_ROOT = ROOT / H["skills_dir"] if H.get("skills_dir") else ROOT
SKILL_DIRS = sorted(p for p in SKILLS_ROOT.glob(f"{PREFIX}*") if (p / "SKILL.md").exists())
SKILLS = [p.name for p in SKILL_DIRS]
PATH_TOKEN_RE = re.compile(r"[^\s]*(?:/[^\s]*|\.(?:md|yaml|py))")
MARKER_RE = re.compile(r"#" + r"TODO\(agent\):")


def read(p: Path) -> str:
    try:
        target, root = os.path.realpath(p, strict=True), os.path.realpath(ROOT)
        if not target.startswith(os.path.join(root, "")):
            fail("V27", f"{p.relative_to(ROOT)} points outside the repo ({target})")
            return ""
        with open(target, encoding="utf-8") as page:
            return page.read().removeprefix("\ufeff")
    except (OSError, RuntimeError, UnicodeDecodeError) as e:
        fail("V27", f"{p.relative_to(ROOT)} cannot be read: {getattr(e, 'strerror', None) or e}")
        return ""


_FRONTMATTER: dict[str, dict] = {}


def frontmatter(text: str, label: str) -> dict:
    if label in _FRONTMATTER:
        return _FRONTMATTER[label]
    out: dict = {}
    m = re.match(r"---[ \t]*\n(.*?)\n---[ \t]*(?:\n|\Z)", text, re.S)
    if m:
        try:
            got = yaml.load(m.group(1), Loader=UniqueKeyLoader)
        except yaml.YAMLError as e:
            fail("V1", f"{label} frontmatter is not valid YAML: " + str(e).splitlines()[0])
            got = {}
        if not isinstance(got, dict):
            fail("V1", f"{label} frontmatter is not a mapping of keys to values")
            got = {}
        for key, value in got.items():
            if key in ("name", "description", "allowed-tools") and not isinstance(value, str):
                fail("V1", f"{label} frontmatter {key} must be a string")
                value = ""
            out[str(key)] = "" if value is None else value if isinstance(value, str) else str(value)
    else:
        fail("V1", f"{label} has no complete YAML frontmatter at the start of the page")
    _FRONTMATTER[label] = out
    return out


def walk(d: Path):
    try:
        if not d.resolve(strict=True).is_relative_to(ROOT.resolve()):
            fail("V27", f"{d.relative_to(ROOT)} points outside the repo")
            return
        entries = sorted(d.iterdir())
    except (OSError, RuntimeError) as e:
        fail("V27", f"{d.relative_to(ROOT)} cannot be walked: {getattr(e, 'strerror', None) or e}")
        return
    for entry in entries:
        yield entry
        if entry.is_dir() and not entry.is_symlink():
            yield from walk(entry)


def _commonmark_lines(text: str) -> list[str]:
    return re.sub(r"\r\n?", "\n", text).removesuffix("\n").split("\n")


def sections(text: str) -> dict[str, str]:
    out, cur, buf = {}, None, []
    lines = _commonmark_lines(text)
    heads = h2_lines(lines)
    for i, line in enumerate(lines):
        title = heads.get(i)
        if title is not None:
            if cur:
                out[cur] = "\n".join(buf)
            cur, buf = title, []
        elif cur:
            buf.append(line)
    if cur:
        out[cur] = "\n".join(buf)
    return out


def section_links(text: str, title: str) -> list[str]:
    lines = _commonmark_lines(text)
    heads = list(h2_lines(lines).items())
    targets = []
    for index, (start, name) in enumerate(heads):
        if name == title:
            end = heads[index + 1][0] if index + 1 < len(heads) else len(lines)
            targets.extend(links(text, line_range=(start + 1, end)))
    return targets


def local_link_path(href: str) -> str | None:
    target = urlsplit(href)
    if target.scheme.lower() == "file":
        raise ValueError("file: links are not repository-relative")
    if target.scheme or target.netloc:
        return None
    return unquote(target.path)


def link_paths(base: Path, targets: list[str]) -> set[Path]:
    found = set()
    for href in targets:
        try:
            path = local_link_path(href)
        except ValueError:
            continue
        if path:
            found.add(Path(os.path.normpath(base / path)))
    return found


def inline_paths(text: str) -> list[str]:
    found = []
    for value in code_spans(text):
        path = re.sub(r":\d+(?::\d+)?$", "", value.split("#", 1)[0])
        if PATH_TOKEN_RE.fullmatch(path):
            found.append(path)
    return found


FIXED_SECTIONS = ["Owns", "Before starting", "Decide first",
                  "Always / Never", "Verify with", "Done when"]


def v1_sizes():
    for d in SKILL_DIRS:
        t = read(d / "SKILL.md")
        n = len(t.splitlines())
        if n > LIM["skill_md_lines"]:
            fail("V1", f"{d.name}/SKILL.md is {n} lines (max {LIM['skill_md_lines']})")
        metadata = frontmatter(t, d.name)
        for field in ("name", "description", "allowed-tools"):
            if not metadata.get(field, "").strip():
                fail("V1", f"{d.name} frontmatter is missing a non-empty {field}")
        if metadata.get("name") and metadata["name"] != d.name:
            fail("V1", f"{d.name} frontmatter name is {metadata['name']!r}, not its directory name")
        desc = metadata.get("description", "")
        if len(desc) > LIM["description_chars"]:
            fail("V1", f"{d.name} description is {len(desc)} chars "
                       f"(max {LIM['description_chars']}; the listing truncates)")


def v2_description_terms():
    others = set(SKILLS)
    for d in SKILL_DIRS:
        desc = frontmatter(read(d / "SKILL.md"), d.name).get("description", "")
        for term in H["forbidden_description_terms"]:
            if term.lower() in desc.lower():
                fail("V2", f"{d.name} description contains {term!r}; "
                           "boundaries belong in capabilities.yaml `not:`")
        for name in others - {d.name}:
            if name in desc:
                fail("V2", f"{d.name} description names {name}")


def v3_roster():
    declared = set(CAP)
    if declared != set(SKILLS):
        fail("V3", f"capabilities.yaml vs disk: only in yaml={sorted(declared - set(SKILLS))} "
                   f"only on disk={sorted(set(SKILLS) - declared)}")


def v4_playbook_orphans():
    for d in SKILL_DIRS:
        pb_dir = d / "playbooks"
        if not pb_dir.exists():
            continue
        linked = link_paths(d, section_links(read(d / "SKILL.md"), "Decide first"))
        for pb in sorted(pb_dir.glob("*.md")):
            if pb not in linked:
                fail("V4", f"{d.name}/playbooks/{pb.name} is not linked from Decide first")
    _flat("V4", "playbooks")


def _page_dirs(parent: Path) -> list[Path]:
    return sorted(p for p in parent.glob("*") if p.is_dir() and any(p.rglob("*.md")))


def _flat(rule: str, kind: str) -> None:
    for d in SKILL_DIRS:
        for sub in _page_dirs(d / kind):
            fail(rule, f"{d.name}/{kind}/{sub.name}/ is a directory; {kind} pages sit directly "
                       f"in {kind}/, where the rules read them")


def v5_playbook_budget():
    for d in SKILL_DIRS:
        pbs = sorted((d / "playbooks").glob("*.md")) if (d / "playbooks").exists() else []
        if len(pbs) > LIM["playbooks_per_skill"]:
            fail("V5", f"{d.name} has {len(pbs)} playbooks (max {LIM['playbooks_per_skill']})")
        for pb in pbs:
            n = len(read(pb).splitlines())
            if n > LIM["playbook_lines"]:
                fail("V5", f"{pb.relative_to(ROOT)} is {n} lines (max {LIM['playbook_lines']})")


def _shared_pages() -> list[tuple[int, str]]:
    return [(len(read(f).splitlines()), f.name)
            for f in sorted((SKILLS_ROOT / SHARED).glob("*.md"))]


def _repo_markdown_lines() -> int:
    return sum(len(read(f).splitlines()) for f in ROOT.rglob("*.md") if ".git" not in f.parts)


def v6_budgets():
    for sub in _page_dirs(SKILLS_ROOT / SHARED):
        fail("V6", f"{SHARED}/{sub.name}/ is a directory; shared pages sit directly "
                   f"in {SHARED}/, where the rules read them")
    shared = _shared_pages()
    for n, name in shared:
        if n > LIM["shared_file_lines"]:
            fail("V6", f"{SHARED}/{name} is {n} lines (max {LIM['shared_file_lines']})")
    total = sum(n for n, _ in shared)
    if total > LIM["shared_lines_total"]:
        fail("V6", f"{SHARED} totals {total} lines (max {LIM['shared_lines_total']})")
    repo = _repo_markdown_lines()
    if repo > LIM["repo_md_lines_total"]:
        fail("V6", f"repo markdown totals {repo} lines (max {LIM['repo_md_lines_total']})")


def v7_routes_real():
    for name, r in ROUTES.items():
        for s in r.get("chain", []):
            if s not in SKILLS:
                fail("V7", f"route {name} chains {s}, which does not exist")


def v8_links():
    for f in ROOT.rglob("*.md"):
        if ".git" in f.parts:
            continue
        for target in links(read(f)):
            try:
                local = local_link_path(target)
                if not local:
                    continue
                path = f.parent / local
                if Path(local).is_absolute() or not path.resolve().is_relative_to(ROOT.resolve()):
                    fail("V8", f"{f.relative_to(ROOT)} links to {target}, outside the repo")
                elif not path.exists():
                    fail("V8", f"{f.relative_to(ROOT)} links to missing {target}")
            except (OSError, RuntimeError, ValueError) as e:
                fail("V8", f"{f.relative_to(ROOT)} cannot resolve link {target!r}: {e}")


def _norm(s: str) -> str:
    return unicodedata.normalize("NFKC", s).lower()


def v9_signals():
    seen: dict[str, str] = {}
    for name, c in CAP.items():
        sigs = c.get("signals", [])
        if not sigs:
            fail("V9", f"{name} declares no signals")
        for s in sigs:
            k = _norm(s)
            if k in seen:
                fail("V9", f"signal {s!r} claimed by both {seen[k]} and {name}")
            seen[k] = name


def _says(text: str, phrase: str) -> bool:
    return re.search(rf"(?<!\w){re.escape(phrase)}s?(?!\w)", text) is not None


def v10_fixtures():
    if not isinstance(FIX, list) or not FIX:
        fail("V10", "fixtures.yaml must be a non-empty list of ask/expect mappings")
        return
    known, asked = {*SKILLS, "none"}, set()
    for index, entry in enumerate(FIX, 1):
        if not isinstance(entry, dict) or any(
                not isinstance(entry.get(key), str) or not entry[key].strip()
                for key in ("ask", "expect")):
            fail("V10", f"fixture {index} must name non-empty ask and expect strings")
            continue
        if entry["expect"] not in known:
            fail("V10", f"{entry['ask']!r} expects {entry['expect']}, which is no skill and not none")
        if _norm(entry["ask"]) in asked:
            fail("V10", f"{entry['ask']!r} is asked twice")
        asked.add(_norm(entry["ask"]))


def v11_count():
    if len(SKILLS) > LIM["skills_max"]:
        fail("V11", f"{len(SKILLS)} skills (max {LIM['skills_max']}); "
                    "past the cap an addition must retire one")


def v12_prefix():
    for d in SKILLS_ROOT.iterdir():
        if d.is_dir() and (d / "SKILL.md").exists() and not d.name.startswith(PREFIX):
            fail("V12", f"{d.name} does not start with {PREFIX!r}")


def v13_route_budget():
    if len(ROUTES) > LIM["routes_max"]:
        fail("V13", f"{len(ROUTES)} routes (max {LIM['routes_max']})")
    for name, r in ROUTES.items():
        n = len(r.get("chain", []))
        if n > LIM["route_stages_max"]:
            fail("V13", f"route {name} chains {n} stages (max {LIM['route_stages_max']})")


def v14_patterns():
    for name, r in ROUTES.items():
        p = r.get("pattern")
        if p not in VOCAB["patterns"]:
            fail("V14", f"route {name} uses pattern {p!r}, not in the vocabulary")
        if p == "loop":
            for key in ("oracle", "checker"):
                if not isinstance(r.get(key), str) or not r[key].strip():
                    fail("V14", f"loop route {name} needs a non-empty {key}")
            cycles = r.get("max_cycles")
            if type(cycles) is not int or cycles <= 0:
                fail("V14", f"loop route {name} max_cycles must be a positive integer")
        if p == "report-only" and (not isinstance(r.get("stops_at"), str) or not r["stops_at"].strip()):
            fail("V14", f"report-only route {name} needs a non-empty stops_at")


def v15_permission_class():
    classes = H["permission_classes"]
    for d in SKILL_DIRS:
        declared = CAP.get(d.name, {}).get("class")
        if declared not in classes:
            fail("V15", f"{d.name} declares unknown class {declared!r}")
            continue
        want = classes[declared]["tools"]
        got = frontmatter(read(d / "SKILL.md"), d.name).get("allowed-tools", "")
        if got != want:
            fail("V15", f"{d.name} allowed-tools is {got!r}, class {declared} requires {want!r}")


def v16_sections():
    for d in SKILL_DIRS:
        have = sections(read(d / "SKILL.md"))
        for s in FIXED_SECTIONS:
            if s not in have:
                fail("V16", f"{d.name}/SKILL.md is missing section {s!r}")


def v17_delivery():
    for key, spec in H["delivered"].items():
        want = read(ROOT / "coding-registry" / "delivered" / f"{key}.md").rstrip("\n")
        open_m, close_m = f"<!-- deliver:{key} -->", f"<!-- /deliver:{key} -->"
        owners = set(SIGNATURE["required_of"]) if spec.get("only") == "signature" else set(SKILLS)
        for d in SKILL_DIRS:
            text = read(d / "SKILL.md")
            lines = text.splitlines()
            present = marker_lines(lines, open_m) or marker_lines(lines, close_m)
            if d.name not in owners:
                if present:
                    fail("V17", f"{d.name}/SKILL.md carries the {key} block, which is "
                                f"delivered only to {sorted(owners)} (run: make render)")
                continue
            span = delivered_block(text, key)
            if span is None:
                fail("V17", f"{d.name}/SKILL.md is missing the {key} delivery block, "
                            "or its markers are unpaired")
                continue
            got = "\n".join(lines[span[0] + 1:span[1]]).strip("\n")
            if got != want:
                fail("V17", f"{d.name}/SKILL.md {key} block differs from "
                            f"coding-registry/delivered/{key}.md (run: make render)")
            heads = sorted(h2_lines(lines).items())
            starts = [i for i, title in heads if title == spec["section"]]
            if not any(start < span[0] < min((i for i, _ in heads if i > start),
                                             default=len(lines))
                       for start in starts):
                fail("V17", f"{d.name}/SKILL.md {key} block is not under {spec['section']!r}")


def v18_signals_in_description():
    for d in SKILL_DIRS:
        desc = _norm(frontmatter(read(d / "SKILL.md"), d.name).get("description", ""))
        for s in CAP.get(d.name, {}).get("signals", []):
            if not _says(desc, _norm(s)):
                fail("V18", f"{d.name} signal {s!r} is not literal in its description; "
                            "the listing carries nothing else")


def v19_paths_resolve():
    if not SKILL_DIRS:
        return
    probe = SKILL_DIRS[0]
    shared = sorted((SKILLS_ROOT / SHARED).glob("*.md"))
    for d in SKILL_DIRS:
        readable = [d / "SKILL.md"] + sorted(d.glob("playbooks/*.md")) \
            + sorted(d.glob("reference/*.md"))
        for f in readable:
            _check_paths(f, d, f"{d.name}/{f.relative_to(d)}", f.relative_to(d).parent)
    for f in shared:
        _check_paths(f, probe, f"{SHARED}/{f.name}", Path(SHARED))


def _is_own_reference(p: str) -> bool:
    if any(p == x or (x.endswith("/") and p.startswith(x))
           for x in H.get("external_paths", [])):
        return False
    if p.endswith((".md", ".yaml", ".py")):
        return True
    return p.startswith((f"{SHARED}/", "registry/", "playbooks/", "reference/"))


def _check_paths(f: Path, base: Path, label: str, where: Path) -> None:
    for href in links(read(f)):
        try:
            target = local_link_path(href)
        except ValueError:
            continue
        if not target or Path(target).is_absolute():
            continue
        norm = os.path.normpath(str(where / target))
        if norm == ".." or norm.startswith("../"):
            fail("V19", f"{label} links to {target!r}, which climbs out of the skill "
                        "directory; paths are normalised lexically")
        elif not (base / norm).exists():
            fail("V19", f"{label} links to {target!r}, which does not resolve from a "
                        "skill directory")
    for p in inline_paths(read(f)):
        if p.startswith(("~", "/")) or re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", p) or not _is_own_reference(p):
            continue
        if ".." in p:
            fail("V19", f"{label} references {p!r}; paths are normalised lexically, "
                        "so `..` does not traverse the install symlink")
        elif not (base / p).exists():
            fail("V19", f"{label} references {p!r}, which does not resolve from a "
                        "skill directory")


DEFINITION_FORMS = (("row", "{w}"), ("row", "[{w}]"), ("heading", "{w}"))
ROUTE_VOCAB = {"patterns", "checkers"}


def v20_contract_vocabulary():
    defined = set()
    for p in (SKILLS_ROOT / SHARED).glob("*.md"):
        defined |= leading_code(read(p))
    for key, words in VOCAB.items():
        if key in ROUTE_VOCAB:
            continue
        for word in words:
            forms = {(kind, code.format(w=word)) for kind, code in DEFINITION_FORMS}
            if not forms & defined:
                fail("V20", f"no page under {SHARED}/ defines {word!r} ({key}) — "
                            "a table row or a heading, not a mention")


def delivered_block(text: str, key: str) -> tuple[int, int] | None:
    lines = text.splitlines()
    opens = marker_lines(lines, f"<!-- deliver:{key} -->")
    closes = marker_lines(lines, f"<!-- /deliver:{key} -->")
    if len(opens) == len(closes) == 1 and opens[0] < closes[0]:
        return opens[0], closes[0]
    return None


def strip_delivered(text: str) -> str:
    for key in H["delivered"]:
        span = delivered_block(text, key)
        if span:
            lines = text.splitlines()
            text = "\n".join(lines[:span[0]] + lines[span[1] + 1:])
    return text


def shows(text: str, word: str, *, whole_word: bool = False) -> bool:
    pattern = (rf"(?<![\w-]){re.escape(word)}(?![\w-])" if whole_word
               else re.escape(word))
    return any(re.search(pattern, fragment)
               for fragment in (*live_text(text).values(),
                                *code_spans(text, include_html=True)))


def v21_verify_names_a_grade():
    for d in SKILL_DIRS:
        body = strip_delivered(sections(read(d / "SKILL.md")).get("Verify with", ""))
        if not any(shows(body, g, whole_word=True) for g in VOCAB["evidence_levels"]):
            fail("V21", f"{d.name} Verify with names no evidence grade of its own; "
                        "the delivered block does not count")


def v22_no_markers():
    for f in ROOT.rglob("*.md"):
        if ".git" in f.parts or f.parts[-2:-1] == ("delivered",):
            continue
        for i in live_markers(read(f)):
            fail("V22", f"{f.relative_to(ROOT)}:{i + 1} a residual note is written into the tree; "
                        "the residual belongs in the handoff's `open`")


def live_markers(text: str) -> list[int]:
    return [line for line, rendered in sorted(live_text(text).items()) if MARKER_RE.search(rendered)]


def v23_labels():
    import fnmatch
    for pat, label in H["label_by_path"].items():
        if label not in H["document_labels"]:
            fail("V23", f"label_by_path[{pat!r}] is {label!r}, not one of "
                        f"{H['document_labels']}")
    for f in sorted(ROOT.rglob("*.md")):
        if ".git" in f.parts:
            continue
        rel = str(f.relative_to(ROOT))
        want = None
        for pat, label in H["label_by_path"].items():
            if fnmatch.fnmatch(rel, pat):
                want = label
                break
        if want is None:
            continue
        lines = read(f).splitlines()
        if lines and lines[0].rstrip() == "---":
            end = next((i for i, l in enumerate(lines[1:], 1) if l.rstrip() == "---"), 0)
            lines = lines[end + 1:]
        first = next((l for l in lines if l.strip()), "")
        if first.strip() != f"<!-- {SET}:{want} -->":
            fail("V23", f"{rel} label is {first.strip()!r}, expected {SET}:{want}")


OWN_DIRS = {Path(__file__).resolve().parent.name, "coding-registry"}


def v24_rendered_tables():
    routing = read(SKILLS_ROOT / ROUTING_FILE)
    readme = read(ROOT / "README.md")
    readme_rows = leading_code(readme, linked=True)
    for name in SKILLS:
        if ("row", name) not in readme_rows:
            fail("V24", f"README.md does not list {name}")
    for doc, text in ((SKILLS_ROOT / ROUTING_FILE, routing), (ROOT / "README.md", readme)):
        for found in set(re.findall(rf"`({PREFIX}[a-z][a-z-]*)`", text)):
            if found not in SKILLS and found not in OWN_DIRS:
                fail("V24", f"{doc.relative_to(ROOT)} names {found}, which does not exist")


def v25_playbook_rot():
    pats = [re.compile(p) for p in H["rot_patterns"]]
    for d in SKILL_DIRS:
        for pb in sorted((d / "playbooks").glob("*.md")) if (d / "playbooks").exists() else []:
            for i, line in enumerate(read(pb).splitlines(), 1):
                for p in pats:
                    if p.search(line):
                        fail("V25", f"{pb.relative_to(ROOT)}:{i} pins a version or date; "
                                    "content that goes stale belongs outside the budget")


def v26_boundaries_real():
    for name, c in CAP.items():
        for entry in c.get("not", []):
            go = entry.get("go", "")
            if go.startswith(PREFIX) and go not in SKILLS:
                fail("V26", f"{name} `not:` sends work to {go}, which does not exist")


def v27_symlinks_stay_inside():
    for d in SKILL_DIRS + [SKILLS_ROOT / SHARED]:
        for entry in walk(d):
            if not entry.is_symlink():
                continue
            label = entry.relative_to(SKILLS_ROOT)
            try:
                target = (entry.parent / entry.readlink()).resolve()
            except (OSError, RuntimeError):
                fail("V27", f"{label} is a symlink loop")
                continue
            if not target.exists():
                fail("V27", f"{label} is a broken symlink")
            elif ROOT.resolve() not in target.parents and target != ROOT.resolve():
                fail("V27", f"{label} points outside the repo ({target})")


def v28_namespace_agrees():
    if PREFIX != f"{SET}-":
        fail("V28", f"prefix is {PREFIX!r}; set {SET!r} requires {SET + '-'!r}")
    if SHARED != f"_{SET}":
        fail("V28", f"shared_dir is {SHARED!r}; set {SET!r} requires {'_' + SET!r}")
    if not (SKILLS_ROOT / SHARED).is_dir():
        fail("V28", f"{SHARED}/ does not exist")
    for d in sorted(list(ROOT.iterdir()) + list(SKILLS_ROOT.iterdir() if SKILLS_ROOT != ROOT else [])):
        if not d.is_dir() or d.name in PLATFORM_DIRS:
            continue
        if not (d.name.startswith(PREFIX) or d.name == SHARED):
            fail("V28", f"{d.name}/ carries no set name; a directory this set owns "
                        f"is {PREFIX}* or {SHARED}, so that copying it into a shared "
                        "skills directory cannot collide")


def stated_lines(text: str) -> list[str]:
    live = live_text(text)
    return [line if i in live or code_spans(text, line_range=(i, i + 1), include_html=True)
            else "" for i, line in enumerate(source_lines(text))]


def source_lines(text: str) -> list[str]:
    return re.split(r"\r\n?|\n", text.removesuffix("\n"))


def v29_reference_headers():
    want = H["reference_headers"]
    for d in SKILL_DIRS:
        for f in sorted((d / "reference").glob("*.md")) if (d / "reference").exists() else []:
            head = stated_lines(read(f))[:12]
            for header in want:
                if not any(l.startswith(header) for l in head):
                    fail("V29", f"{f.relative_to(ROOT)} has no {header!r} in its first "
                                "12 lines; the deferred layer states what it claims "
                                "and when anyone last checked")


def v30_reference_orphans():
    _flat("V30", "reference")
    for d in SKILL_DIRS:
        ref_dir = d / "reference"
        if not ref_dir.exists():
            continue
        linked = link_paths(d, section_links(read(d / "SKILL.md"), "Decide first"))
        for pb in sorted((d / "playbooks").glob("*.md")) if (d / "playbooks").exists() else []:
            text = read(pb)
            linked |= link_paths(pb.parent, links(text))
            linked |= {Path(os.path.normpath(d / p)) for p in inline_paths(text)}
        for f in sorted(ref_dir.glob("*.md")):
            if f not in linked:
                fail("V30", f"{f.relative_to(ROOT)} is reachable from nothing — "
                            "not the Decide first table, not a playbook")


def v31_verified_names_a_check():
    markers = H.get("verified_markers")
    if not markers:
        fail("V31", "harness.yaml declares no verified_markers; this rule is checking nothing")
        return
    for d in SKILL_DIRS:
        for f in sorted((d / "reference").glob("*.md")) if (d / "reference").exists() else []:
            lines = stated_lines(read(f))
            start = next((i for i, l in enumerate(lines) if l.startswith("Verified:")), None)
            if start is None:
                continue
            block = [lines[start]]
            for l in lines[start + 1:]:
                if not l.strip() or any(l.startswith(h) for h in H["reference_headers"]):
                    break
                block.append(l)
            text = " ".join(block)
            if not any(m in text for m in markers):
                fail("V31", f"{f.relative_to(ROOT)} states a `Verified:` date and nothing "
                            "else; name what re-checks it, or say `no automated check`")

def v32_checker_engine():
    eng = H.get("engines") or {}
    runs_on = eng.get("runs_on") if isinstance(eng, dict) else None
    if not isinstance(runs_on, list) or any(not isinstance(name, str) or not name.strip() for name in runs_on):
        fail("V32", "engines.runs_on must be a list of non-empty engine names")
        runs_on = []
    if len(set(runs_on)) != len(runs_on):
        fail("V32", "engines.runs_on repeats an engine; duplicate entries are not independent checkers")
    if len(set(runs_on)) < 2:
        fail("V32", f"engines.runs_on is {runs_on}; with fewer than two engines no "
                    "run can be checked by one that did not produce the work")
    allowed = VOCAB.get("checkers") or []
    if not allowed:
        fail("V32", "harness.yaml declares no checker vocabulary; "
                    "this rule is checking nothing")
        return
    for name, r in ROUTES.items():
        if r.get("pattern") != "loop":
            continue
        c = r.get("checker")
        if c in runs_on:
            fail("V32", f"loop route {name} pins its checker to {c!r}; on a run that "
                        f"is {c!r} that is the maker marking its own work")
        elif c not in allowed:
            fail("V32", f"loop route {name} checks with {c!r}, not in {allowed}")
        elif c == "rerun":
            first = (r.get("chain") or [None])[0]
            if CAP.get(first, {}).get("class") != "read-only":
                fail("V32", f"loop route {name} is judged by running {first} again, "
                            "which can write; the judge is never the skill that made the change")


def v33_refutation_lens():
    r = H.get("refutation") or {}
    for key in ("lens", "refuted_when"):
        if not isinstance(r.get(key), str) or not r[key].strip():
            fail("V33", f"harness.yaml declares no refutation {key} as text; "
                        f"{SET}-tools/refute.py has nothing domain-specific to ask with")


def v34_tools_reachable():
    declared_tools = H.get("linked_tools") or {}
    if not declared_tools:
        fail("V34", "harness.yaml declares no linked_tools; this rule is "
                    "checking nothing")
        return
    for tool, who in declared_tools.items():
        source = ROOT / f"{SET}-tools" / tool
        if not source.exists():
            fail("V34", f"linked_tools names {tool}, which is not in {SET}-tools/")
            continue
        wanted = set(SKILLS) if who == "all" else set(who)
        unknown = wanted - set(SKILLS)
        if unknown:
            fail("V34", f"linked_tools[{tool}] names {sorted(unknown)}, "
                        "which are not skills")
        for d in SKILL_DIRS:
            cls = CAP.get(d.name, {}).get("class")
            has_shell = "Bash" in H["permission_classes"].get(cls, {}).get("tools", "")
            link = d / tool
            should = d.name in wanted and has_shell
            if should and not link.is_symlink():
                fail("V34", f"{d.name} may run {SET}-tools/{tool} but cannot reach "
                            f"it; link it as {tool}")
            if not should and link.is_symlink():
                why = ("its class grants no Bash" if d.name in wanted
                       else f"linked_tools[{tool}] does not name it")
                fail("V34", f"{d.name} links {tool} and {why}")
            if link.is_symlink():
                try:
                    target = link.resolve(strict=True)
                    if target != source.resolve():
                        fail("V34", f"{d.name}/{tool} points at {target}, not the set's own")
                except (OSError, RuntimeError):
                    continue
    tools_dir = (ROOT / f"{SET}-tools").resolve()
    for d in SKILL_DIRS:
        for entry in walk(d):
            label = entry.relative_to(SKILLS_ROOT)
            try:
                target = entry.resolve(strict=True) if entry.is_symlink() else None
            except (OSError, RuntimeError):
                continue
            if target is not None and (target == tools_dir or target in tools_dir.parents):
                fail("V34", f"{label} reaches the whole {SET}-tools/; "
                            "tools are linked one by one")
            elif target is not None and tools_dir in target.parents:
                declared_here = entry.parent == d and entry.name in declared_tools
                if not declared_here or target.name != entry.name:
                    fail("V34", f"{label} links {SET}-tools/{target.name}, which "
                                "linked_tools does not declare there under that name")
            elif entry.parent == d and entry.suffix == ".py" and entry.name not in declared_tools:
                fail("V34", f"{label} is a tool link nothing "
                            "declares; add it to linked_tools or remove it")


def v35_signature():
    contract = f"{SHARED}/{SIGNATURE['contract']}"
    path = SKILLS_ROOT / contract
    if not path.exists():
        fail("V35", f"signature names {contract}, which does not exist")
        return
    defined = leading_code(read(path))
    for word in VOCAB[SIGNATURE["vocabulary"]]:
        if not {("row", word), ("heading", word)} & defined:
            fail("V35", f"{contract} never defines {word!r}, which "
                        f"{SIGNATURE['vocabulary']} declares — a table row or a "
                        "heading, not a mention")
    for name in SIGNATURE["required_of"]:
        if name not in SKILLS:
            fail("V35", f"signature.required_of names {name!r}, which is not a skill")
            continue
        body = strip_delivered(read(SKILLS_ROOT / name / "SKILL.md"))
        if not shows(body, SIGNATURE["own_word"]):
            fail("V35", f"{name} owes the {SIGNATURE['name']} mechanism and never names "
                        f"it in its own words; the delivered block does not count")


def v36_finding_visuals():
    fv = H.get("finding_visuals")
    if not fv:
        fail("V36", "harness.yaml declares no finding_visuals; this rule is "
                    "checking nothing")
        return
    required = fv.get("required_of")
    if required is None:
        fail("V36", "finding_visuals declares no required_of")
        return
    if not required:
        if not (fv.get("why") or "").strip():
            fail("V36", "finding_visuals.required_of is empty and says nothing "
                        "about why no skill in this set owes a diagram")
        return
    if not (fv.get("playbook") and fv.get("contract")):
        fail("V36", "finding_visuals names no playbook or contract; "
                    f"{required} owe files the rule cannot find")
        return
    words = list(fv.get("triggers") or []) + list(fv.get("floor") or [])
    if not words or not fv.get("forms"):
        fail("V36", "finding_visuals declares no triggers, floor or forms; "
                    "the rule would check that a file exists and nothing else")
        return
    for name in required:
        if name not in SKILLS:
            fail("V36", f"finding_visuals.required_of names {name!r}, "
                        "which is not a skill")
            continue
        pb = SKILLS_ROOT / name / "playbooks" / fv["playbook"]
        ref = SKILLS_ROOT / name / "reference" / fv["contract"]
        for f in (pb, ref):
            if not f.exists():
                fail("V36", f"{name} owes {f.relative_to(SKILLS_ROOT)}, "
                            "which does not exist")
        if not (pb.exists() and ref.exists()):
            continue
        pages = (read(pb), read(ref))
        spans = {span for page in pages for span in code_spans(page, include_html=True)}
        prose = [_norm(fragment) for page in pages
                 for fragment in (*live_text(page).values(), *code_spans(page, include_html=True))]
        for word in words:
            if word not in spans:
                fail("V36", f"{name} never defines {word!r}, which "
                            "finding_visuals declares")
        for form in fv["forms"]:
            if not any(_norm(form) in fragment for fragment in prose):
                fail("V36", f"{name} never names the {form!r} form")
        linked = link_paths(SKILLS_ROOT / name,
                            section_links(read(SKILLS_ROOT / name / "SKILL.md"), "Decide first"))
        if pb not in linked:
            fail("V36", f"{name}/SKILL.md does not reach {fv['playbook']} from "
                        "Decide first; a rule nothing links to is read on no launches")


def v37_source_pins_the_rot():
    def names(text: str, name: str) -> bool:
        return re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text) is not None

    def pinned(text: str, pin: str) -> bool:
        return re.search(rf"(?<![\w-]){re.escape(pin)}(?![\w-]|\.[\w*]|\+\w)", text) is not None

    declared = H.get("source_authorities")
    none_marker = H.get("source_none_marker")
    if declared is None or not none_marker:
        fail("V37", "harness.yaml declares no source_authorities/source_none_marker; "
                    "this rule is checking nothing. A set whose reference layer "
                    "depends on nothing outside itself declares the map empty — "
                    "silence and emptiness have to look different")
        return
    for d in SKILL_DIRS:
        for f in sorted((d / "reference").glob("*.md")) if (d / "reference").exists() else []:
            raw = source_lines(read(f))
            lines = stated_lines(read(f))
            start = next((i for i, l in enumerate(lines) if l.startswith("Source:")), None)
            if start is None:
                continue
            end = start
            while (end + 1 < len(lines) and lines[end + 1].strip()
                   and not any(lines[end + 1].startswith(h) for h in H["reference_headers"])):
                end += 1
            head = " ".join(lines[start:end + 1])
            body = "\n".join(raw[:start] + raw[end + 1:])
            named = [a for a in declared if names(head, a)]
            if not named and not names(head, none_marker):
                fail("V37", f"{f.relative_to(ROOT)} names no source and does not say "
                            f"{none_marker!r}; a page that depends on nothing says so, "
                            "because silence reads the same from a page that rots")
            for name, version in declared.items():
                if names(body, name) and not names(head, name):
                    fail("V37", f"{f.relative_to(ROOT)} leans on {name} and its `Source:` "
                                "does not name it; the header is where the rot is declared")
                if names(head, name) and not names(body, name):
                    fail("V37", f"{f.relative_to(ROOT)} names {name} in `Source:` and never "
                                "uses it; a source the page does not depend on pins nothing")
                if version and names(head, name):
                    pin = f"{name} {version}"
                    if not pinned(head, pin):
                        fail("V37", f"{f.relative_to(ROOT)} names {name} in `Source:` without "
                                    f"the pinned version; the registry pins {version}, and a "
                                    "source without one cannot be compared with anything later")
                    elif not pinned(body, pin):
                        fail("V37", f"{f.relative_to(ROOT)} pins {pin} and the page never says "
                                    f"{pin}; one of the two moved without the other")


_ENUM_T = r"[A-Za-z][A-Za-z0-9-]*(?: [A-Za-z][A-Za-z0-9-]*)*"
ENUM_RE = re.compile(rf"(?:^[\s>*+-]*|[:#]\s*)({_ENUM_T}(?:\s*\|\s*{_ENUM_T})+)"
                     r"(?=\s*(?:[^\w\s|]|$))")


def _is_enumeration(words: list[str]) -> bool:
    return any(re.fullmatch(r"[A-Z][A-Z0-9-]*(?: [A-Z][A-Z0-9-]*)*", w) for w in words)


def v38_enumerations_declared():
    declared = {w for words in VOCAB.values() for w in words}
    for f in sorted(SKILLS_ROOT.rglob("*.md")):
        if ".git" in f.parts:
            continue
        for i, line in enumerate(read(f).splitlines(), 1):
            for m in ENUM_RE.finditer(line):
                words = [w.strip() for w in m.group(1).split("|")]
                if not _is_enumeration(words):
                    continue
                missing = [w for w in words if w not in declared]
                if missing:
                    fail("V38", f"{f.relative_to(ROOT)}:{i} switches on {', '.join(missing)}, "
                                "which harness.yaml vocabulary does not declare")


FIGURE = re.compile(r"(?<![A-Za-z0-9_#§])(?<!\d\.)\d+")


def v39_budget_comments_carry_no_figure():
    def check(i: int, line: str) -> None:
        if FIGURE.search(line.split("#", 1)[1]):
            fail("V39", f"coding-registry/harness.yaml:{i} writes a figure into a budget "
                        "comment; the measured use is printed by make validate")
    inside, pending = False, []
    for i, line in enumerate(read(ROOT / "coding-registry" / "harness.yaml").splitlines(), 1):
        if line.startswith("#"):
            pending.append((i, line))
            continue
        if line.strip() and not line.startswith(" "):
            inside = line.startswith("limits:")
        if line.strip():
            if inside:
                for held in pending:
                    check(*held)
            pending = []
        if inside and "#" in line:
            check(i, line)
    if inside:
        for held in pending:
            check(*held)


def v40_slop_classes():
    path = "coding-registry/slop.yaml"
    classes = yaml.safe_load(read(ROOT / path)).get("classes") or []
    if not classes:
        fail("V40", f"{path} lists no classes; implement and setup would check nothing")
    for n, c in enumerate(classes, 1):
        title = c.get("title") if isinstance(c, dict) else None
        if not title:
            fail("V40", f"{path} class {n} is not a mapping with a title")
            continue
        if "**Check:**" not in str(c.get("body", "")):
            fail("V40", f"{path} class {n} ({title}) has no **Check:** in its body; "
                        "implement runs that line before a handoff")
        tools = c.get("tools")
        if not isinstance(tools, list) or not all(isinstance(t, str) and t.strip() for t in tools):
            fail("V40", f"{path} class {n} ({title}) needs `tools`: a list of names, "
                        "empty when no tool decides any part of it")


def usage() -> str:
    def lines(p: Path) -> int:
        return len(read(p).splitlines())
    shared = _shared_pages()
    use = {
        "skill_md_lines": max((lines(d / "SKILL.md"), d.name) for d in SKILL_DIRS),
        "description_chars": max((len(frontmatter(read(d / "SKILL.md"), d.name)
                                      .get("description", "")), d.name) for d in SKILL_DIRS),
        "playbook_lines": max([(lines(p), f"{d.name}/{p.name}") for d in SKILL_DIRS
                               for p in d.glob("playbooks/*.md")], default=(0, "none")),
        "playbooks_per_skill": max((len(list(d.glob("playbooks/*.md"))), d.name)
                                   for d in SKILL_DIRS),
        "shared_file_lines": max(shared),
        "shared_lines_total": (sum(n for n, _ in shared), SHARED),
        "skills_max": (len(SKILLS), "skills"),
        "routes_max": (len(ROUTES), "routes"),
        "route_stages_max": max((len(r.get("chain", [])), name) for name, r in ROUTES.items()),
        "repo_md_lines_total": (_repo_markdown_lines(), "markdown"),
    }
    return "\n".join(f"  {k} {use[k][0]}/{LIM[k]} ({use[k][1]})" for k in LIMITS)


RULES = [v1_sizes, v2_description_terms, v3_roster, v4_playbook_orphans,
         v5_playbook_budget, v6_budgets, v7_routes_real, v8_links, v9_signals,
         v10_fixtures, v11_count, v12_prefix, v13_route_budget, v14_patterns,
         v15_permission_class, v16_sections, v17_delivery,
         v18_signals_in_description, v19_paths_resolve, v20_contract_vocabulary,
         v21_verify_names_a_grade, v22_no_markers, v23_labels,
         v24_rendered_tables, v25_playbook_rot, v26_boundaries_real,
         v27_symlinks_stay_inside, v28_namespace_agrees,
         v29_reference_headers, v30_reference_orphans, v31_verified_names_a_check,
         v32_checker_engine,
         v33_refutation_lens,
         v34_tools_reachable,
         v35_signature,
         v36_finding_visuals,
         v37_source_pins_the_rot,
         v38_enumerations_declared,
         v39_budget_comments_carry_no_figure,
         v40_slop_classes]


def _earlier_hook(installed: Path) -> bool:
    import subprocess
    if installed.is_symlink() or not installed.is_file():
        return False
    try:
        blob = subprocess.run(["git", "hash-object", str(installed)], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip()
        log = subprocess.run(["git", "log", "--all", "--root", "--format=", "--raw", "--no-abbrev", "--",
                              "coding-tools/githooks/pre-commit"],
                             cwd=ROOT, capture_output=True, text=True).stdout
    except OSError:
        return False
    return bool(blob) and blob in {line.split()[3] for line in log.splitlines()
                                   if len(line.split()) > 3}


CRASHED = "the rule could not run"


def main() -> int:
    for rule in RULES:
        try:
            rule()
        except Exception as e:
            import traceback
            frames = traceback.extract_tb(e.__traceback__)
            here = Path(__file__).resolve()
            frame = next((f for f in reversed(frames) if Path(f.filename).resolve() == here),
                         frames[-1])
            fail(rule.__name__.split("_")[0].upper(),
                 f"{CRASHED}: {type(e).__name__}: {e} "
                 f"({Path(frame.filename).name}:{frame.lineno})")
    import subprocess
    try:
        got = subprocess.run(["git", "rev-parse", "--git-path", "hooks/pre-commit"],
                             cwd=ROOT, capture_output=True, text=True)
    except OSError:
        got = None
    if got is None or got.returncode != 0:
        hooks = ""
    else:
        installed = ROOT / got.stdout.strip()
        ours = (ROOT / "coding-tools" / "githooks" / "pre-commit").read_bytes()
        state = ("off — run: make hooks" if not installed.exists() else "on"
                 if installed.read_bytes() == ours else "stale — run: make hooks"
                 if _earlier_hook(installed) else "foreign — not this repo's pre-commit")
        hooks = f" · hooks {state}"
    print(f"{len(RULES)} rules · {len(SKILLS)} skills{hooks}")
    if not FAILURES:
        print(usage())
    if FAILURES:
        for f in sorted(FAILURES):
            print(f"  {f}")
        print(f"\n{len(FAILURES)} failure(s)")
        return 1
    print("green")
    return 0


if __name__ == "__main__":
    sys.exit(main())
