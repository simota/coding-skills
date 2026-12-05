import argparse
import hashlib
import json
import pathlib
import subprocess

import tiktoken

parser = argparse.ArgumentParser()
parser.add_argument("--repo", type=pathlib.Path, default=pathlib.Path.cwd())
parser.add_argument("--out", type=pathlib.Path, required=True)
args = parser.parse_args()
encoding = tiktoken.get_encoding("o200k_base")
result = {"measurement": "static per-file reference counts; not actual agent input tokens",
          "tiktoken_version": tiktoken.__version__, "encoding": "o200k_base", "versions": {}}
for label, ref in [("A", "561f2cac6ca4a7eeae3c18a45ee6dfa75e9c666f"),
                   ("B", "e154676a74238620dde3e4ad709d87e4a47c697c")]:
    entries = subprocess.check_output(["git", "ls-tree", "-rz", ref, "--", "skills", "coding-registry/delivered"], cwd=args.repo)
    rows = []
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        metadata, raw_path = entry.split(b"\t", 1)
        if metadata.startswith(b"120000") or not raw_path.endswith(b".md"):
            continue
        path = raw_path.decode("utf-8")
        raw = subprocess.check_output(["git", "show", ref + ":" + path], cwd=args.repo)
        text = raw.decode("utf-8")
        rows.append({"path": path, "bytes": len(raw), "lines": len(text.splitlines()),
                     "reference_tokens": len(encoding.encode(text, disallowed_special=())),
                     "sha256": hashlib.sha256(raw).hexdigest()})
    body = [r for r in rows if r["path"].endswith("/SKILL.md")]
    result["versions"][label] = {"commit": ref, "files": rows,
                                "skill_md_bytes": sum(r["bytes"] for r in body),
                                "skill_md_reference_tokens": sum(r["reference_tokens"] for r in body),
                                "all_markdown_reference_tokens": sum(r["reference_tokens"] for r in rows)}
args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({k: {field: value for field, value in v.items() if field != "files"}
                  for k, v in result["versions"].items()}))
