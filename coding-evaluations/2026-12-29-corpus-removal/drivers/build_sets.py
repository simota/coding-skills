"""final classification table, and the text sets A and B, from the original text and the first-pass classes"""
import csv,json,pathlib,re,shutil,sys
S=pathlib.Path(__file__).parent.parent; U=json.load(open(S/"units.json")); O=S/"original"; X=S/"exp"
M=pathlib.Path("/home/user/coding-skills")
RULE=[ # (pattern, class, carried by, why) decided by hand after the first pass
 (r"^- Finish with this skill's sweep",2,"session.py stop hook; check.py change; CI; pre-commit","the sweep runs without being asked"),
 (r"^Run the skill's `sweep\.py`",2,"session.py start/stop; check.py change","base and dirty files are recorded by the hook"),
 (r"^- Never: leave commented-out code, a stray debug print, or a",2,"sweep.py LEFTOVERS, NOTES, --no-comments","fails on each"),
 (r"^- Never: leave debug instrumentation",3,"sweep.py LEFTOVERS (debugger calls)","added logging and a loosened timeout stay judgement"),
 (r"^- Never: write a comment, except",2,"sweep.py --no-comments","fails on an ungrounded comment"),
 (r"^- Never: `--no-verify`",2,"guard.py deny","refused before it runs"),
 (r"^\*\*The tree carries no note about a residual\*\*",2,"sweep.py NOTES, HEDGES","fails on each"),
 (r"^\*\*A non-zero exit is not `DONE`",2,"session.py stop hook; check.py exit","a failing sweep blocks the stop"),
 (r"^- Never: leave a comment narrating the fix",2,"sweep.py --no-comments","fails on an ungrounded comment"),
 (r"^- Never: comment a test with what its assertion",2,"sweep.py --no-comments","fails on an ungrounded comment"),
 (r"^- Never: edit `\.agents/toolbox/INDEX\.md` by hand",2,"toolbox.py check","the index is compared with the headers"),
 (r"^\| `(sizing|predict)",0,"",""),
]
rows=[];keep={}
for rel,v in U.items():
    d={x["id"]:x for x in json.load(open(S/"cls"/(rel.replace("/","__")+".json")))["units"]}
    inside=None; human=rel=="README.md"
    for u in v["units"]:
        t=u["text"]; x=dict(d[u["id"]]); by="model"
        if re.match(r"<!-- (deliver|render):",t): inside=t
        structural=bool(re.match(r"(#{1,4} [^\n]*$|<!--|\|[-| :]+\|$|---$)",t)) and "\n" not in t
        if human: x.update(domain=False,target="human-facing index",reason="public description of the repository"); x["class"]="human"; by="hand"
        elif rel.endswith("SKILL.md") and u["id"]==0: x.update(domain=True,target="",reason="selects the skill; carries no rule"); x["class"]=3; by="hand"
        elif structural: x.update(domain=False,target="",reason="structure"); x["class"]=0; by="hand"
        elif inside and not t.startswith("<!--"):
            src="coding-registry/slop.yaml" if "slop" in inside else "coding-registry/delivered/"; x.update(domain=False,target=src+" (render.py --check)",reason="generated copy"); x["class"]=1; by="hand"
        else:
            for p,c,tg,why in RULE:
                if re.search(p,t): x.update(target=tg,reason=why,domain=x["domain"] and c==3); x["class"]=c; by="hand"; break
            else:
                if x["class"]==0 and u["bytes"]>60: x["class"]=3; x["domain"]=False; by="hand"
        if re.match(r"<!-- /(deliver|render):",t): inside=None
        rows.append(dict(file=rel,unit=u["id"],bytes=u["bytes"],**{"class":x["class"]},domain=int(bool(x["domain"]) and x["class"]==3),carried_by=x["target"],reason=x["reason"],decided_by=by,text=re.sub(r"\s+"," ",t)[:160]))
        keep[rel,u["id"]]=x["class"]==3 and x["domain"]
with open(X/"classification.csv","w",newline="") as f: w=csv.DictWriter(f,rows[0]); w.writeheader(); w.writerows(rows)
import collections as c
n=c.Counter((r["class"],r["domain"]) for r in rows); b=c.Counter()
for r in rows: b[r["class"],r["domain"]]+=r["bytes"]
print({k:(n[k],b[k]) for k in sorted(n,key=str)})
TOOLS=("sweep.py","refute.py","engine.py","toolbox.py")
for name in("A","B"):
    D=X/"sets"/name; shutil.rmtree(D,ignore_errors=True); (D/"coding-tools").mkdir(parents=True)
    for t in TOOLS: shutil.copy(M/"coding-tools"/t,D/"coding-tools"/t)
    shutil.copytree(O/"coding-registry",D/"coding-registry"); shutil.copytree(O/"skills",D/"skills",symlinks=True)
    if name=="A": continue
    shutil.rmtree(D/"coding-registry/delivered"); (D/"coding-registry/fixtures.yaml").unlink(); (D/"coding-registry/slop.yaml").unlink()
    for rel,v in U.items():
        if rel.startswith(("README","coding-registry")): continue
        us=v["units"]; out=[]; pend=[]; any_=False
        for u in us:
            t=u["text"]
            if keep[rel,u["id"]]: out+=pend+[t]; pend=[]; any_=any_ or u["id"]>0 or not rel.endswith("SKILL.md")
            elif re.match(r"#{1,4} ",t):
                lv=len(t)-len(t.lstrip("#")); pend=[p for p in pend if p.startswith("#") and len(p)-len(p.lstrip("#"))<lv]+[t]
            elif t.startswith("|") and (re.match(r"\|[-| :]+\|$",t) or u["id"]+1<len(us) and re.match(r"\|[-| :]+\|$",us[u["id"]+1]["text"])): pend=[p for p in pend if not p.startswith("|") or not re.match(r"\|[-| :]+\|$",t) and False or re.match(r"\|[-| :]+\|$",t)]+[t]
        p=D/rel
        if not any_: p.unlink(); continue
        text=""
        for i,t in enumerate(out): text+=("" if not i else "\n" if t.startswith("|") and out[i-1].startswith("|") else "\n\n")+t
        p.write_text(text+"\n")
    for k in sorted((D/"skills").glob("coding-*")):
        if not (k/"SKILL.md").exists(): shutil.rmtree(k); print("no unit left:",k.name)
    md={str(p.relative_to(D)) for p in (D/"skills").rglob("*.md") if not p.is_symlink()}
    for p in (D/"skills").rglob("*.md"):
        s=p.read_text()
        def fix(m):
            q=(p.parent/m.group(2)).resolve()
            return m.group(0) if m.group(2).startswith("http") or q.exists() else m.group(1)
        s2=re.sub(r"\[([^\]]+)\]\(([^)#\s]+)[^)]*\)",fix,s); p.write_text(s2)
for name in("A","B"):
    D=X/"sets"/name; ps=[p for p in D.rglob("*") if p.is_file() and not p.is_symlink() and "coding-tools" not in p.parts and not any(q.is_symlink() for q in p.parents)]
    print(name,"files",len(ps),"bytes",sum(p.stat().st_size for p in ps),"skills",len(list((D/"skills").glob("coding-*/SKILL.md"))),"SKILL.md bytes",sum(p.stat().st_size for p in (D/"skills").glob("coding-*/SKILL.md")))
