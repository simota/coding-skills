import json,pathlib,re,subprocess,concurrent.futures as cf,sys
S=pathlib.Path(__file__).parent; U=json.load(open(S/"units.json")); O=S/"cls"; O.mkdir(exist_ok=True)
MECH="""Mechanisms that exist and run in this repository's checks, CI, pre-commit or session hooks:
- sweep.py: fails on added TODO/FIXME/XXX/HACK, hedges (probably, for now, temporary...), debugger calls, unconditionally skipped or focused tests, conflict markers, credentials; with --no-comments, any added comment citing nothing; without --notes-only, any changed file not named as evidenced; its --help documents its use, exits and last line; an unknown base or unreadable file is not a clean sweep
- session.py + .claude/settings.json: records base commit and dirty files at session start and runs sweep.py at session stop
- guard.py (before a command runs): refuses --no-verify; asks a person before force push, reset --hard, clean -f, checkout --, restore, stash drop, branch -D, reflog expire
- toolbox.py: tool header fields (Purpose, Use when, Run, Proves, Side effects, Verified), allowed Side effects words, executable bit, cap of 20, no secrets, no home paths, INDEX.md generated and compared
- refute.py --help: sends a claim to the other engines; exit codes; verdict words
- validate.py V0-V40: sizes, frontmatter, sections, links, vocabulary (statuses DONE/PARTIAL/BLOCKED, evidence levels, residual classes, tiers, prediction outcomes) declared in coding-registry/harness.yaml, routes (chains, max stages, loop needs oracle/checker/max_cycles), capabilities.yaml (owner, not:, signals), reference headers
- render.py: writes the delivered blocks and slop classes; figures_check.py: re-runs the git behaviours the reference pages state
- test_setup_templates.py: runs the verify.sh template
- check.py (make check): runs every check, names what failed, never reports a subset as a pass"""
RULES="""Classify each numbered unit of a text written for coding agents.
class 1: restates what code, a type, a schema, a registry file, a --help text or a generated source in this repository already states; no independent judgement.
class 2: a rule whose violation one of the mechanisms listed below detects or prevents, wholly. Only when the listed mechanism really covers it. A rule that a tool could enforce in theory but none listed does is NOT class 2.
class 3: needs judgement, or gives background or facts, that none of the mechanisms carries.
class 0: a heading, table header, separator, marker or link line with no meaning of its own.
If a unit mixes 2 and 3, answer 3 and name the enforced half in `target`.
domain: true only for a class 3 unit that carries specific knowledge a competent general-purpose coding model would not reliably supply or default to unprompted: a concrete tool behaviour, an exact number, a named procedure or convention of this set. General coding advice (test boundaries, read the code first, small diffs, catch narrowly, name things well) is domain false.
target: for class 1 and 2 the file or check that carries it; for class 3 empty or the enforced half.
reason: at most 12 words."""
SCH={"type":"object","properties":{"units":{"type":"array","items":{"type":"object","properties":{"id":{"type":"integer"},"class":{"type":"integer","enum":[0,1,2,3]},"domain":{"type":"boolean"},"target":{"type":"string"},"reason":{"type":"string"}},"required":["id","class","domain","target","reason"]}}},"required":["units"]}
def one(rel):
    f=O/(rel.replace("/","__")+".json")
    if f.exists(): return rel,"cached"
    us=U[rel]["units"]
    p=f"{RULES}\n\n{MECH}\n\nFile: {rel}\nAnswer for every id from 0 to {len(us)-1}.\n\n"+"\n".join(f"[{u['id']}] {u['text']}" for u in us)
    for _ in range(3):
        r=subprocess.run(["claude","-p","--model","MODEL-JUDGE","--effort","low","--tools","","--strict-mcp-config","--no-session-persistence","--setting-sources","","--output-format","json","--json-schema",json.dumps(SCH)],input=p,capture_output=True,text=True,cwd=O)
        try:
            j=json.loads(r.stdout); g=j["structured_output"]["units"]
            if {x["id"] for x in g}=={u["id"] for u in us}: f.write_text(json.dumps({"cost":j["total_cost_usd"],"units":g},ensure_ascii=False)); return rel,"ok"
            e="ids"
        except Exception as x: e=repr(x)+r.stdout[:200]+r.stderr[:200]
    return rel,"FAIL "+e
with cf.ThreadPoolExecutor(10) as ex:
    for rel,s in ex.map(one,U):
        if s!="ok": print(rel,s)
print("done",len(list(O.glob("*.json"))))
