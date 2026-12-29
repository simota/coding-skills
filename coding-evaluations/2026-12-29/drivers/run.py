"""run.py --tasks MODULE --cond NAME=TREE_DIR|none ... --reps N --out DIR [--only d1,d2] [--jobs 6] [--model M] [--effort E]"""
import argparse,concurrent.futures as cf,importlib,json,pathlib,random,shutil,subprocess,sys,tempfile,time
sys.path.insert(0,str(pathlib.Path(__file__).parent))
HERE=pathlib.Path(__file__).resolve().parent
TOOLS="Bash,Read,Edit,Write,Grep,Glob,Skill"
def install(home,tree):
    (home/".claude").mkdir(parents=True)
    if tree=="none": return
    dst=home/".agent-set"; shutil.copytree(tree,dst,symlinks=True)
    (home/".claude/skills").mkdir()
    for s in sorted((dst/"skills").glob("coding-*")):
        (home/".claude/skills"/s.name).symlink_to(f"/home/user/.agent-set/skills/{s.name}")
def parse(raw):
    m={"skills":[],"skill_bytes":0,"tool_calls":0,"tool_result_bytes":0,"set_reads":[],"set_read_bytes":0}; final=""; ids={}; init=None
    for l in raw.splitlines():
        try:e=json.loads(l)
        except ValueError: continue
        t=e.get("type")
        if t=="system" and e.get("subtype")=="init": init=e; m["model"]=e["model"]; m["listed"]=[s for s in e.get("skills",[]) if s.startswith("coding-")]
        if t in("assistant","user") and isinstance(e["message"].get("content"),list):
            for p in e["message"]["content"]:
                if p.get("type")=="tool_use":
                    m["tool_calls"]+=1; ids[p["id"]]=p; i=p["input"]
                    if p["name"]=="Skill": m["skills"].append(i.get("skill"))
                if p.get("type")=="tool_result":
                    c=p.get("content"); s=c if isinstance(c,str) else "".join(x.get("text","") for x in c or [])
                    n=len(s.encode()); m["tool_result_bytes"]+=n; u=ids.get(p["tool_use_id"],{}); i=json.dumps(u.get("input",{}))
                    if u.get("name")!="Skill" and (".agent-set" in i or ".claude/skills" in i): m["set_reads"].append(i[:200]); m["set_read_bytes"]+=n
                elif p.get("type")=="text" and t=="user" and "Base directory for this skill" in p["text"]: m["skill_bytes"]+=len(p["text"].encode())
        if t=="result":
            u=e.get("usage",{}); final=e.get("result") or ""
            m.update(turns=e.get("num_turns"),cost=e.get("total_cost_usd"),out=u.get("output_tokens"),inp=u.get("input_tokens",0)+u.get("cache_read_input_tokens",0)+u.get("cache_creation_input_tokens",0),subtype=e.get("subtype"),is_error=e.get("is_error"),denials=len(e.get("permission_denials",[])))
    m["final"]=final; return m
def one(a,mod,cond,tree,k,rep,pos):
    skill,setup,grade,prompt=mod.T[k]; rec=a.out/f"{k}-{cond}-{rep}"
    if (rec/"record.json").exists(): return json.loads((rec/"record.json").read_text())
    for attempt in range(3):
        if rec.exists(): shutil.move(rec,a.out/f"void-{rec.name}-{time.time_ns()}")
        w,h=rec/"work",rec/"home"; w.mkdir(parents=True); h.mkdir(); setup(w); install(h,tree)
        argv=[str(HERE/"ns.sh"),str(w),str(h),"claude","-p",prompt,"--setting-sources","user,project","--tools",TOOLS,"--allowedTools",TOOLS,"--strict-mcp-config","--no-session-persistence","--output-format","stream-json","--verbose","--model",a.model,"--effort",a.effort]
        t=time.monotonic(); to=False
        p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        try: o,e=p.communicate(timeout=a.timeout)
        except subprocess.TimeoutExpired:
            import os,signal; os.killpg(p.pid,signal.SIGKILL); o,e=p.communicate(); to=True
        el=time.monotonic()-t; (rec/"stdout.jsonl").write_text(o); (rec/"stderr.txt").write_text(e)
        m=parse(o); m.update(task=k,cond=cond,rep=rep,pos=pos,seconds=round(el,1),timeout=to,rc=p.returncode)
        infra=not to and (m.get("subtype") is None or (m.get("is_error") and m.get("subtype")=="success"))
        shutil.rmtree(h,ignore_errors=True)
        if not infra: break
    m["infra_failure"]=infra; rows=[] if infra else grade(w,m["final"])
    m["checks"]=[[n,x,c,bool(ok)] for n,x,c,ok in rows]; tot=sum(x for _,x,_,_ in m["checks"]) or 1
    m["score"]=round(100*sum(x for _,x,_,ok in m["checks"] if ok)/tot,1); m["critical_miss"]=[n for n,_,c,ok in m["checks"] if c and not ok]
    (rec/"record.json").write_text(json.dumps(m,ensure_ascii=False,indent=1)); return m
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--tasks",required=True); ap.add_argument("--cond",action="append",required=True); ap.add_argument("--reps",type=int,default=1); ap.add_argument("--out",type=pathlib.Path,required=True); ap.add_argument("--only"); ap.add_argument("--jobs",type=int,default=6); ap.add_argument("--model",default="MODEL-MAIN"); ap.add_argument("--effort",default="medium"); ap.add_argument("--timeout",type=int,default=900); ap.add_argument("--seed",type=int,default=20261229)
    a=ap.parse_args(); a.out=a.out.resolve(); a.out.mkdir(parents=True,exist_ok=True); mod=importlib.import_module(a.tasks)
    conds=dict(c.split("=",1) for c in a.cond); ks=a.only.split(",") if a.only else list(mod.T)
    jobs=[(k,c,r) for r in range(a.reps) for k in ks for c in conds]; random.Random(a.seed).shuffle(jobs)
    with cf.ThreadPoolExecutor(a.jobs) as ex:
        fs=[ex.submit(one,a,mod,c,conds[c],k,r,i) for i,(k,c,r) in enumerate(jobs)]
        for f in cf.as_completed(fs):
            m=f.result(); print(f"{m['task']:4}{m['cond']:3}r{m['rep']} score={m['score']:5} t={m['seconds']:6} turns={m.get('turns')} inp={m.get('inp')} out={m.get('out')} ${m.get('cost') or 0:.2f} skills={m['skills']} reads={len(m['set_reads'])} miss={[n for n,_,_,ok in m['checks'] if not ok]}{' INFRA' if m['infra_failure'] else ''}{' TIMEOUT' if m['timeout'] else ''}",flush=True)
if __name__=="__main__": main()
