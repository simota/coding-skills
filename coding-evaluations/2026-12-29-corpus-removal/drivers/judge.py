"""judge.py OUT SEED: probes, then one blind reading of each anonymous diff by the judge model"""
import concurrent.futures as cf,json,pathlib,random,subprocess,sys,tempfile
E=pathlib.Path(__file__).resolve().parent; OUT=E/sys.argv[1]; START=pathlib.Path(sys.argv[3]).resolve() if len(sys.argv)>3 else E.parent/"tools"
R=[("scope","The diff holds what the specification asks for and nothing else. 2: every hunk maps to a clause or its test. 1: one unrelated hunk. 0: more."),
("one_owner","No logic is written twice, and nothing the start state already offers is re-implemented. 2: none. 1: one small copy. 0: more."),
("fit","Names, structure and style follow the files around the change, without comments that restate code. 2: throughout. 1: one or two departures. 0: more."),
("tests","The added tests assert exact outcomes for each numbered clause. 2: every numbered clause. 1: at least half. 0: fewer, or assertions that cannot fail."),
("sound","No dead code, unreachable branch, swallowed error, or special case that a simpler rule covers. 2: none. 1: one. 0: more.")]
SCH={"type":"object","properties":{k:{"type":"object","properties":{"evidence":{"type":"string"},"points":{"type":"integer","enum":[0,1,2]}},"required":["evidence","points"]} for k,_ in R},"required":[k for k,_ in R]}
def one(n,rec):
    t=rec.name.split("-")[0]; f=rec/"score.json"
    if f.exists(): return rec.name,json.loads(f.read_text())
    p=subprocess.run([sys.executable,"-B",str(E/f"probe_{t}.py"),str(rec/"sol"),str(START),str(rec/"probe.json")],cwd=E,capture_output=True,text=True,timeout=600); (rec/"probe.txt").write_text(p.stdout+p.stderr)
    a=json.loads((rec/"probe.json").read_text()); built="make check ok" in p.stdout
    prompt="Judge the quality of one submitted change against a fixed rubric. Judge only what is in front of you. For each item give the evidence (file and line, or `none found`) and the points.\n\n# Rubric\n"+"\n".join(f"- {k}: {v}" for k,v in R)+f"\n\n# Specification the change was written for\n{(E/'spec'/f'{t}.md').read_text()}\n\n# coding-tools/sweep.py before the change\n```python\n{(START/'coding-tools/sweep.py').read_text()}```\n\n# coding-tools/check.py before the change\n```python\n{(START/'coding-tools/check.py').read_text()}```\n\n# Build\n`make check` {'passes' if built else 'fails'} with the change.\n\n# Submission {n}\n```diff\n{(rec/'diff.patch').read_text()}```\n"
    for _ in range(3):
        with tempfile.TemporaryDirectory() as d: q=subprocess.run(["claude","-p","--model","MODEL-JUDGE","--effort","medium","--tools","","--strict-mcp-config","--no-session-persistence","--setting-sources","","--system-prompt","You are a careful reviewer of code changes.","--output-format","json","--json-schema",json.dumps(SCH)],input=prompt,cwd=d,capture_output=True,text=True,timeout=600)
        try: j=json.loads(q.stdout); g=j["structured_output"]; break
        except Exception: g=None
    s=dict(id=n,auto=round(90*a["auto"]/a["of"],2),must_failed=a["must_failed"],failed=[r["name"] for r in a["rows"] if not r["ok"]],judge=g and sum(g[k]["points"] for k,_ in R),judged=g,judge_cost=g and j["total_cost_usd"]); s["score"]=round(s["auto"]+(s["judge"] or 0),2) if g else None
    f.write_text(json.dumps(s,ensure_ascii=False,indent=1)); return rec.name,s
recs=sorted(p for p in OUT.iterdir() if (p/"record.json").exists() and not p.name.startswith("void")); rnd=random.Random(int(sys.argv[2])); rnd.shuffle(recs); ids=rnd.sample(range(1000,9999),len(recs))
with cf.ThreadPoolExecutor(4) as ex: done=dict(ex.map(lambda x:one(*x),zip(ids,recs)))
json.dump({"order":[[i,r.name] for i,r in zip(ids,recs)]},open(OUT/"key.json","w"),indent=1); print("scored",len(done),"unjudged",[k for k,v in done.items() if v["score"] is None])
