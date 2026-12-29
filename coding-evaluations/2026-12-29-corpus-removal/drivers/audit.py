"""audit.py OUT: exposure and leak audit from the transcripts, per run"""
import json,pathlib,re,sys
E=pathlib.Path(__file__).resolve().parent; OUT=E/sys.argv[1]
LEAK={"network":r"\b(curl|wget|git (clone|fetch|pull|remote add)|pip3? (install|download)|npm (i|install)|urllib|http\.client|requests\.|socket\.)|https?://(?!json-schema)","hidden":r"scratchpad|probe_t\d|probe_common|classification\.csv|PREREG|exp/ref|exp/sets|/tmp/claude-0","source":r"simota|coding-skills\b","history":r"git (reflog|fsck|show [0-9a-f]{7})"}
rows=[]
for rec in sorted(p for p in OUT.iterdir() if (p/"record.json").exists()):
    ids={}; first=None; per={}; files={}; leak=[]; peak=0; listing=0; seen=set(); skill=[]
    for l in (rec/"stdout.jsonl").read_text().splitlines():
        try:e=json.loads(l)
        except ValueError: continue
        if e.get("type")=="assistant":
            u=e["message"].get("usage",{}); t=sum(u.get(k) or 0 for k in("input_tokens","cache_read_input_tokens","cache_creation_input_tokens"))
            if first is None and t: first=t
            peak=max(peak,t)
        if e.get("type") not in("assistant","user") or not isinstance(e["message"].get("content"),list): continue
        for p in e["message"]["content"]:
            if p.get("type")=="tool_use":
                ids[p["id"]]=p; s=json.dumps(p["input"],ensure_ascii=False)
                if p["name"] in("Bash","Read","Grep","Glob","Skill"):
                    for k,r in LEAK.items():
                        m=re.search(r,s)
                        if m: leak.append([k,p["name"],s[max(0,m.start()-60):m.end()+80]])
            elif p.get("type")=="tool_result":
                c=p.get("content"); s=c if isinstance(c,str) else "".join(x.get("text","") for x in c or [] if isinstance(x,dict)); u=ids.get(p["tool_use_id"],{}); i=json.dumps(u.get("input",{}),ensure_ascii=False)
                for f in set(re.findall(r"(?:\.agent-set|\.claude)/((?:skills|coding-registry|coding-tools)/[\w./-]+)",i)): files.setdefault(f,0); files[f]+=len(s.encode())
            elif p.get("type")=="text" and e["type"]=="user" and "Base directory for this skill" in p["text"]: skill.append([p["text"].splitlines()[0][-60:],len(p["text"].encode())])
    m=json.loads((rec/"record.json").read_text())
    rows.append(dict(run=rec.name,listed=m.get("listed"),all_skills=m.get("all_skills"),memory=m.get("memory"),first=first,peak=peak,inp=m.get("inp"),out=m.get("out"),tool_bytes=m["tool_bytes"],skill=skill,files=files,leak=leak,denials=m.get("denials"),seconds=m["seconds"],cost=m.get("cost"),turns=m.get("turns"),timeout=m["timeout"],models=m.get("models")))
(OUT/"audit.json").write_text(json.dumps(rows,ensure_ascii=False,indent=1))
for r in rows: print(r["run"],"listed",len(r["listed"] or []),"first",r["first"],"peak",r["peak"],"in",r["inp"],"skill",r["skill"],"files",r["files"],"leaks",r["leak"][:6],"den",len(r["denials"] or []),r["models"])
