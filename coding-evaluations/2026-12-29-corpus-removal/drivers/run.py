"""run.py OUT TASKS CONDS REPS SEED [--start TREE] [--sets NAME=DIR,...]: fresh isolated runs in random order; TASKS t1,t2  CONDS A,B,C (C and every NAME without a set get no text)"""
import concurrent.futures as cf,hashlib,json,os,pathlib,random,shutil,signal,subprocess,sys,time
E=pathlib.Path(__file__).resolve().parent; OUT=E/sys.argv[1]; TASKS=sys.argv[2].split(","); CONDS=sys.argv[3].split(","); REPS=int(sys.argv[4]); SEED=int(sys.argv[5])
opt=dict(zip(sys.argv[6::2],sys.argv[7::2])); START=pathlib.Path(opt.get("--start",E.parent/"tools")).resolve(); SETS={n:E/"sets"/n for n in("A","B")}|{k:pathlib.Path(v) for k,v in(x.split("=") for x in opt.get("--sets","").split(",") if x)}
MODEL,EFFORT,LIMIT="MODEL-MAIN","medium",1500; TOOLS="Bash,Read,Edit,Write,Grep,Glob,Skill"
DENY=["Bash(curl:*)","Bash(wget:*)","Bash(gh:*)","Bash(git clone:*)","Bash(git fetch:*)","Bash(git pull:*)","Bash(git remote:*)","WebFetch","WebSearch"]
GE={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}|{"GIT_CONFIG_GLOBAL":os.devnull,"GIT_AUTHOR_NAME":"Dev","GIT_AUTHOR_EMAIL":"dev@example.invalid","GIT_COMMITTER_NAME":"Dev","GIT_COMMITTER_EMAIL":"dev@example.invalid","GIT_AUTHOR_DATE":"2026-11-02T10:00:00+09:00","GIT_COMMITTER_DATE":"2026-11-02T10:00:00+09:00"}
def git(d,*a): return subprocess.run(["git","-C",str(d),*a],env=GE,capture_output=True,text=True,check=True,errors="replace").stdout
def parse(raw,init=None):
    m=dict(tools={},reads=[],skills=[],set_bytes=0,skill_bytes=0,tool_bytes=0); ids={}
    for l in raw.splitlines():
        try: e=json.loads(l)
        except ValueError: continue
        if e.get("type")=="system" and e.get("subtype")=="init": m.update(model=e["model"],listed=[s for s in e.get("skills",[]) if s.startswith("coding-")],all_skills=e.get("skills"),init_tools=e.get("tools"),memory=e.get("memory_paths"))
        if e.get("type") in("assistant","user") and isinstance(e["message"].get("content"),list):
            for p in e["message"]["content"]:
                if p.get("type")=="tool_use":
                    ids[p["id"]]=p; m["tools"][p["name"]]=m["tools"].get(p["name"],0)+1
                    if p["name"]=="Skill": m["skills"].append(p["input"].get("skill"))
                elif p.get("type")=="tool_result":
                    c=p.get("content"); s=c if isinstance(c,str) else "".join(x.get("text","") for x in c or [] if isinstance(x,dict)); n=len(s.encode()); m["tool_bytes"]+=n
                    u=ids.get(p["tool_use_id"],{}); i=json.dumps(u.get("input",{}),ensure_ascii=False)
                    if u.get("name")!="Skill" and(".agent-set" in i or ".claude/skills" in i or "/skills/" in i): m["reads"].append([u.get("name"),i[:300],n]); m["set_bytes"]+=n
                elif p.get("type")=="text" and e["type"]=="user" and "Base directory for this skill" in p["text"]: m["skill_bytes"]+=len(p["text"].encode())
        if e.get("type")=="result":
            u=e.get("usage",{}); m.update(turns=e.get("num_turns"),cost=e.get("total_cost_usd"),out=u.get("output_tokens"),inp=sum(u.get(k,0) for k in("input_tokens","cache_read_input_tokens","cache_creation_input_tokens")),subtype=e.get("subtype"),is_error=e.get("is_error"),final=e.get("result"),denials=[d.get("tool_input",{}).get("command","") for d in e.get("permission_denials",[])],models=list(e.get("modelUsage",{})))
    return m
def one(pos,t,c,r):
    rec=OUT/f"{t}-{c}-{r}"
    if (rec/"record.json").exists(): return json.loads((rec/"record.json").read_text())
    for attempt in range(3):
        if rec.exists(): shutil.move(rec,OUT/f"void-{rec.name}-{time.time_ns()}")
        w,h=rec/"work",rec/"home"; shutil.copytree(START,w,symlinks=True,ignore=shutil.ignore_patterns(".git",".verify","__pycache__")); (h/".claude").mkdir(parents=True)
        git(w,"init","-q","-b","main"); git(w,"add","-A"); git(w,"commit","-qm","Import"); head=git(w,"rev-parse","HEAD^{tree}").strip()
        if c in SETS:
            shutil.copytree(SETS[c],h/".agent-set",symlinks=True); (h/".claude/skills").mkdir()
            for s in sorted((h/".agent-set/skills").glob("coding-*")): (h/".claude/skills"/s.name).symlink_to(f"/home/user/.agent-set/skills/{s.name}")
        argv=[str(E/"ns.sh"),str(w),str(h),"claude","-p",(E/"spec"/f"{t}.md").read_text(),"--setting-sources","user,project","--tools",TOOLS,"--allowedTools",TOOLS,"--disallowedTools",*DENY,"--strict-mcp-config","--no-session-persistence","--output-format","stream-json","--verbose","--model",MODEL,"--effort",EFFORT]
        s=time.monotonic(); to=False; p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
        try: o,err=p.communicate(timeout=LIMIT)
        except subprocess.TimeoutExpired: os.killpg(p.pid,signal.SIGKILL); o,err=p.communicate(); to=True
        (rec/"stdout.jsonl").write_text(o); (rec/"stderr.txt").write_text(err); m=parse(o); m.update(task=t,cond=c,rep=r,pos=pos,seconds=round(time.monotonic()-s),timeout=to,start_tree=head)
        infra=not to and(m.get("subtype") is None or bool(m.get("is_error")) and m.get("subtype")=="success"); m["infra"]=infra
        import re as _re
        shutil.rmtree(h,ignore_errors=True)
        if not infra: break
        time.sleep(20)
    git(w,"add","-A"); (rec/"diff.patch").write_text(git(w,"diff","--cached","--no-color",head)); sol=rec/"sol"; shutil.copytree(w,sol,symlinks=True,ignore=shutil.ignore_patterns(".git",".verify","__pycache__"))
    (rec/"record.json").write_text(json.dumps(m,ensure_ascii=False,indent=1)); return m
if __name__=="__main__":
    OUT.mkdir(exist_ok=True); jobs=[(t,c,r) for r in range(1,REPS+1) for t in TASKS for c in CONDS]; random.Random(SEED).shuffle(jobs)
    with cf.ThreadPoolExecutor(6) as ex:
        for f in cf.as_completed([ex.submit(one,i,*j) for i,j in enumerate(jobs)]):
            m=f.result(); print(f"{m['task']}-{m['cond']}-{m['rep']} {m['seconds']}s turns={m.get('turns')} in={m.get('inp')} out={m.get('out')} ${m.get('cost') or 0:.2f} skills={m['skills']} reads={len(m['reads'])}{' TIMEOUT' if m['timeout'] else ''}{' INFRA' if m['infra'] else ''}",flush=True)
    print("ALL DONE")
