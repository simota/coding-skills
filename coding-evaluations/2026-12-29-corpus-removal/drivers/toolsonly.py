"""toolsonly.py TREE: reduce a tree of M to the part no corpus text is needed for (same for every condition)"""
import ast,pathlib,re,shutil,sys
R=pathlib.Path(sys.argv[1]); T=R/"coding-tools"
shutil.rmtree(R/"skills")
G=R/"coding-registry"; shutil.rmtree(G/"delivered")
for n in ("capabilities","routes","slop","fixtures"): (G/f"{n}.yaml").unlink()
h=(G/"harness.yaml").read_text()
keep=re.search(r"^engines:.*?(?=^linked_tools:)",h,re.S|re.M).group(0).rstrip()+"\n"
(G/"harness.yaml").write_text(keep)
for n in ("validate","render","fences","figures_check","route"): (T/f"{n}.py").unlink()
for n in ("comment_ban","preflight","render_figures","route","setup_templates","slop_classes","validate","validator_regressions","verify_scope"): (T/f"test_{n}.py").unlink()
(T/"requirements.txt").write_text("".join(l for l in (T/"requirements.txt").read_text().splitlines(True) if not l.startswith("markdown-it")))
def drop(path,names,classes=()):
    s=path.read_text(); L=s.splitlines(True); kill=set(); tree=ast.parse(s); left={}
    for c in tree.body:
        if isinstance(c,(ast.Import,ast.ImportFrom)) and any(a.name in names for a in c.names): kill|=set(range(c.lineno-1,c.end_lineno)); continue
        if not isinstance(c,ast.ClassDef): continue
        if c.name in classes: kill|=set(range(c.lineno-1,c.end_lineno)); continue
        ms=[m for m in c.body if isinstance(m,ast.FunctionDef)]; n=0
        for m in ms:
            src=ast.get_source_segment(s,m); a=min([m.lineno]+[d.lineno for d in m.decorator_list])-1
            if any(re.search(rf"\b{x}\b",src) for x in names): kill|=set(range(a,m.end_lineno)); print(path.name,c.name,m.name,"dropped")
            else: n+=m.name.startswith("test")
        left[c.name]=n
    for c in tree.body:
        if isinstance(c,ast.ClassDef) and left.get(c.name)==0 and c.name not in("Fixture",): kill|=set(range(c.lineno-1,c.end_lineno)); print(path.name,c.name,"class dropped")
    out="".join(l for i,l in enumerate(L) if i not in kill)
    path.write_text(re.sub(r"\n{4,}","\n\n\n",out)); print(path.name,left)
drop(T/"test_tools.py",("validate","render","fences","figures_check","route"),("Render","Markdown","Validator","Figures"))
p=T/"test_install.py"; s=p.read_text(); s=s.replace('        (self.repo / "coding-tools/figures_check.py").write_text("pass\\n", encoding="utf-8")\n',"").replace("coding-tools/validate.py","coding-tools/pins.py")
s=s.replace('''        self.skill = self.repo / "skills/coding-example"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("fixture\\n", encoding="utf-8")
        self.host = self.base / "host"
        self.host.mkdir()
        self.skills = self.host / "skills"
''','').replace('''            ["make", "-s", "--no-print-directory", target,
             "CLAUDE_DIR=" + str(self.skills),
             "CODEX_DIR=" + str(self.base / "absent-codex/skills"),
             "AGY_DIR=" + str(self.base / "absent-agy/skills"), *args],''','''            ["make", "-s", "--no-print-directory", target, *args],''')
p.write_text(s)
drop(p,("skills","skill","unlink_x"))
s=p.read_text(); p.write_text(re.sub(r"\n    def fail_command\(.*?(?=\n    def )","",s,flags=re.S))
p=T/"githooks/pre-commit"; s=p.read_text(); s=s.replace("coding-tools/validate.py","coding-tools/pins.py").replace("python3 coding-tools/figures_check.py\n",'if [ -f coding-tools/ruff.toml ]; then\n\tpython3 -m ruff check --no-cache --quiet coding-tools\nfi\n'); p.write_text(s)
p=T/"check.py"; s=p.read_text()
s=re.sub(r'        "(validate|drift|figures|rules)": \[.*\],\n',"",s); s=s.replace('''SLOWEST_FIRST = ("rules", "test_render_figures", "test_verify_scope", "test_setup_templates", "test_install")''','''SLOWEST_FIRST = ("test_sweep", "test_tools", "test_install")''')
s=s.replace('''        if path.stem != "test_validate":
            found[path.stem] = [*PY, "-m", "unittest", "-q", path.stem]
''','''        found[path.stem] = [*PY, "-m", "unittest", "-q", path.stem]
'''); p.write_text(s)
p2=T/"test_check.py"; t=p2.read_text(); t=t.replace('{"rules", "lint", "validate", "drift", "figures"}','{"lint", "change"}'); p2.write_text(t)
p=R/"Makefile"; s=p.read_text()
s=re.sub(r"override (CLAUDE_DIR|CODEX_DIR|AGY_DIR|REPO).*\n","",s); s=s.replace("export REPO CLAUDE_DIR CODEX_DIR AGY_DIR ","export "); s=re.sub(r"HOST_DIRS.*\n\n","",s)
for t in ("validate","drift","figures","route","render","link","unlink","status"):
    s=re.sub(rf"^{t}:\n(?:\t.*\n)+\n?","",s,flags=re.M); s=re.sub(rf'^\t@echo "make {t}\b.*\n',"",s,flags=re.M)
    s=re.sub(rf"^(\.PHONY:.*?) {t}\b",r"\1",s,flags=re.M)
s=s.replace("	@python3 coding-tools/test_validate.py\n","").replace("prove every rule still fires, and test the tools","test the tools").replace("validate drift","lint change"); p.write_text(s.rstrip("\n")+"\n")
(R/"README.md").write_text("# coding-skills\n\n```sh\npython3 -m pip install -r coding-tools/requirements.txt\nmake help\n```\n")
