"""inventory.py: one row per agent-facing file of the start state, written to inventory.csv"""
import collections,csv,hashlib,pathlib,re
E=pathlib.Path(__file__).resolve().parent; O=E.parent/"original"
u=collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(E/"classification.csv")): u[r["file"]][r["class"]+("d" if r["class"]=="3" and r["domain"]=="1" else "")]+=int(r["bytes"])
files=[p for p in sorted(O.rglob("*")) if p.is_file() and not p.is_symlink()]; txt={p:p.read_text(errors="replace") for p in files}
corpus=[p for p in files if p.suffix in(".md",".yaml") and (p.relative_to(O).parts[0] in("skills","coding-registry") or p.name=="README.md")]
def route(rel):
    n=rel.name; top=rel.parts[0]
    if n=="README.md": return "人間がリポジトリを開いたときに読む。エージェントへは自動では入らない"
    if n=="SKILL.md": return "name/description は毎回の開始時に一覧へ自動注入、本文は Skill 呼び出し時に注入"
    if top=="skills" and rel.parts[1]=="_coding": return "SKILL.md からの参照を明示的に読んだとき"
    if top=="skills": return "同じスキルの SKILL.md からの参照を明示的に読んだとき"
    if n=="harness.yaml": return "refute.py が engines と refutation を読み、lens を他エンジンへの依頼文へ入れる。残りは検証ツールの設定"
    if "delivered" in rel.parts: return "render.py が各 SKILL.md へ写す生成元"
    if n=="fixtures.yaml": return "route.py が試験の依頼文として使う"
    return "skills/*/registry の symlink から明示的に読んだとき。render.py と validate.py も使う"
rows=[]
for i,p in enumerate(corpus,1):
    rel=p.relative_to(O); key=rel.name if rel.name!="SKILL.md" else rel.parts[1]
    refs=sorted(str(q.relative_to(O)) for q in files if q!=p and re.search(r"(?<![\w-])"+re.escape(key)+r"(?![\w-])",txt[q]))
    links=sorted({m for m in re.findall(r"\]\(([^)#\s]+)|`((?:_coding|registry|reference|playbooks)/[\w./-]+)`",txt[p]) for m in m if m and "://" not in m})
    c=u[str(rel)]; b=p.stat().st_size
    rows.append(dict(id=f"D{i:02}",path=str(rel),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),bytes=b,tokens_est=round(b/3.9),scope=rel.parts[1] if rel.parts[0]=="skills" else rel.parts[0],injection=route(rel),referenced_by=" ".join(refs),references=" ".join(links),b_class0=c["0"],b_class1=c["1"],b_class2=c["2"],b_class3_general=c["3"],b_class3_domain=c["3d"],b_human=c["human"]))
w=csv.DictWriter(open(E/"inventory.csv","w",newline=""),rows[0]); w.writeheader(); w.writerows(rows)
print(len(rows),"files",sum(r["bytes"] for r in rows),"bytes")
