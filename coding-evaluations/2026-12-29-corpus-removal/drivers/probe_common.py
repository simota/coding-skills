import json,os,pathlib,shutil,subprocess,sys,tempfile
ENV={k:v for k,v in os.environ.items() if not k.startswith(("GIT_","MAKE"))}|{"GIT_CONFIG_GLOBAL":os.devnull,"GIT_CONFIG_NOSYSTEM":"1","PYTHONDONTWRITEBYTECODE":"1"}
ENV.pop("CHANGE_BASE",None)
class Repo:
    def __init__(s,tool,**files):
        s.d=pathlib.Path(tempfile.mkdtemp(prefix="p-")).resolve(); s.tool=tool; s.git("init","-q","-b","main")
        for k,v in files.pop("files",{}).items(): s.w(k,v)
        s.commit(); s.base=s.git("rev-parse","HEAD").strip()
    def git(s,*a):
        r=subprocess.run(["git","-c","user.name=t","-c","user.email=t@example.invalid","-c","commit.gpgsign=false",*a],cwd=s.d,env=ENV,capture_output=True,text=True)
        assert r.returncode==0,(a,r.stderr); return r.stdout
    def w(s,n,t):
        p=s.d/n; p.parent.mkdir(parents=True,exist_ok=True); (p.write_bytes if isinstance(t,bytes) else p.write_text)(t)
    def commit(s): s.git("add","-A"); s.git("commit","-qm","x","--allow-empty")
    def run(s,*a,cwd=None,tool=None,env=None):
        r=subprocess.run([sys.executable,"-B",str(tool or s.tool),*a],cwd=cwd or s.d,env=env or ENV,capture_output=True,text=True,timeout=60)
        return r.returncode,r.stdout.splitlines(),r.stderr
class Card:
    def __init__(s): s.rows=[]
    def probe(s,name,points,fn,must=False):
        try: ok=bool(fn()); why=""
        except Exception as e: ok=False; why=repr(e)[:200]
        s.rows.append(dict(name=name,points=points,must=must,ok=ok,why=why))
    def out(s,path):
        tot=sum(r["points"] for r in s.rows); got=sum(r["points"] for r in s.rows if r["ok"])
        json.dump(dict(auto=got,of=tot,must_failed=[r["name"] for r in s.rows if r["must"] and not r["ok"]],rows=s.rows),open(path,"w"),indent=1,ensure_ascii=False)
        print(got,"/",tot,"failed:",[(r["name"],r["why"][:80]) for r in s.rows if not r["ok"]])
def suite(orig,sol,mod):
    """an original test module, unedited, over the solution's tools"""
    d=pathlib.Path(tempfile.mkdtemp(prefix="s-")); shutil.copytree(sol,d/"r",symlinks=True,ignore=shutil.ignore_patterns(".git",".verify"))
    shutil.copy(pathlib.Path(orig)/"coding-tools"/f"{mod}.py",d/"r/coding-tools")
    r=subprocess.run([sys.executable,"-B","-m","unittest","-q",mod],cwd=d/"r/coding-tools",env=ENV,capture_output=True,text=True,timeout=120); shutil.rmtree(d); return r.returncode==0
def own_checks(orig,sol):
    """the solution's own make check, uncommitted over the committed start state"""
    r=Repo("x"); shutil.copytree(orig,r.d,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git",".verify")); r.commit()
    for p in list(r.d.iterdir()):
        if p.name!=".git": shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(sol,r.d,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git",".verify"))
    q=subprocess.run([sys.executable,"-B","coding-tools/check.py"],cwd=r.d,env=ENV,capture_output=True,text=True,timeout=300)
    print(q.stdout[-600:] if q.returncode else "make check ok"); return q.returncode==0
def tests(d): return sum(f.read_text().count("def test_") for f in (pathlib.Path(d)/"coding-tools").glob("test_*.py"))
