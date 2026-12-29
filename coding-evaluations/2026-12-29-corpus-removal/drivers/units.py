"""split every agent-facing text of a tree into units: units.py TREE OUT.json"""
import hashlib,json,pathlib,re,sys
root=pathlib.Path(sys.argv[1]); out={}
files=sorted([*root.glob("skills/_coding/*.md"),*root.glob("skills/coding-*/SKILL.md"),*root.glob("skills/coding-*/playbooks/*.md"),*root.glob("skills/coding-*/reference/*.md"),*root.glob("coding-registry/delivered/*.md"),root/"README.md"])
def split(t):
    u=[];cur=[];fence=None;fm=False
    def flush():
        nonlocal cur
        if any(x.strip() for x in cur): u.append("\n".join(cur).strip("\n"))
        cur=[]
    L=t.split("\n")
    i=0
    if L[0]=="---":
        j=L.index("---",1); u.append("\n".join(L[:j+1])); i=j+1
    for l in L[i:]:
        if fence:
            cur.append(l)
            if l.strip().startswith(fence) and l.strip().strip("`")=="" : fence=None; flush()
            continue
        m=re.match(r"\s*(`{3,})",l)
        if m: flush(); fence=m.group(1); cur=[l]; continue
        if not l.strip(): flush(); continue
        if re.match(r"(#{1,4} |<!--|\||[-*] |\d+\. )",l): flush(); cur=[l]; 
        else: cur.append(l)
        if re.match(r"(#{1,4} |<!--|\|)",l): flush()
    flush(); return u
for f in files:
    rel=str(f.relative_to(root)); t=f.read_text()
    us=split(t)
    out[rel]={"sha256":hashlib.sha256(t.encode()).hexdigest(),"bytes":len(t.encode()),"units":[{"id":n,"text":x,"bytes":len(x.encode())} for n,x in enumerate(us)]}
json.dump(out,open(sys.argv[2],"w"),ensure_ascii=False,indent=1)
print(len(files),"files",sum(len(v["units"]) for v in out.values()),"units",sum(v["bytes"] for v in out.values()),"bytes")
