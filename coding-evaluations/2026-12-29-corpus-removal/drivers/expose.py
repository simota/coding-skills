"""expose.py OUT SET CONDS: which lines of each set file reached the transcript (skill injection or tool result)"""
import json,pathlib,sys
E=pathlib.Path(__file__).resolve().parent; O=E/sys.argv[1]; S=pathlib.Path(sys.argv[2]) if "/" in sys.argv[2] else E/"sets"/sys.argv[2]; C=sys.argv[3].split(",")
files=[f for f in sorted(S.rglob("*")) if f.is_file() and not f.is_symlink() and not any(p.is_symlink() for p in f.parents if S in p.parents)]
L={f:[l.strip() for l in f.read_text().splitlines() if len(l.strip())>=25] for f in files if f.suffix in(".md",".yaml")}
own={}
for f,ls in L.items():
    for l in set(ls): own.setdefault(l,set()).add(f)
tot={}
for rec in sorted(O.glob("t*")):
    if rec.name.split("-")[1] not in C: continue
    txt=""
    for l in (rec/"stdout.jsonl").read_text().splitlines():
        try:e=json.loads(l)
        except ValueError: continue
        if e.get("type")!="user" or not isinstance(e["message"].get("content"),list): continue
        for p in e["message"]["content"]:
            if p.get("type")=="text": txt+=p["text"]+"\n"
            elif p.get("type")=="tool_result":
                c=p.get("content"); txt+=(c if isinstance(c,str) else "".join(x.get("text","") for x in c or [] if isinstance(x,dict)))+"\n"
    for f,ls in L.items():
        u=[l for l in ls if len(own[l])==1]
        if not u: continue
        h=sum(l in txt for l in u)
        if h: tot.setdefault(f,{})[rec.name]=f"{h}/{len(u)}"
for f in L: print(str(f.relative_to(S)),f.stat().st_size,tot.get(f,"-"))
