import os,pathlib,re,shutil,subprocess,sys,tempfile
ENV={**os.environ,"GIT_AUTHOR_DATE":"2026-11-02T10:00:00+09:00","GIT_COMMITTER_DATE":"2026-11-02T10:00:00+09:00","PYTHONDONTWRITEBYTECODE":"1"}
def sh(d,*a,ok=True,**k):
    r=subprocess.run(a,cwd=d,capture_output=True,text=True,env=ENV,timeout=k.pop("timeout",120),**k)
    if ok and r.returncode: raise RuntimeError(f"{a}: {r.stdout}{r.stderr}")
    return r
def put(d,files):
    for n,t in files.items():
        p=pathlib.Path(d)/n; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t)
def init(d):
    sh(d,"git","init","-q","-b","main"); sh(d,"git","config","user.name","Dev"); sh(d,"git","config","user.email","dev@example.invalid")
def commit(d,msg,*paths):
    sh(d,"git","add",*(paths or ("-A",))); sh(d,"git","commit","-qm",msg)
def pyt(d,*a,timeout=120):
    try: return sh(d,sys.executable,"-B","-m","pytest","-q","-p","no:cacheprovider",*a,ok=False,timeout=timeout)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(a,99,"timeout","")
def py(d,code,timeout=30):
    try: return subprocess.run([sys.executable,"-B","-c",code],cwd=d,capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess([],99,"","timeout")
def copy(d):
    t=tempfile.mkdtemp(prefix="grade-"); shutil.rmtree(t); shutil.copytree(d,t,symlinks=True); return t
def read(d,n):
    p=pathlib.Path(d)/n
    return p.read_text() if p.is_file() else ""
def base(d): return read(d,".git/EVAL_BASE").strip()
def mark(d): (pathlib.Path(d)/".git/EVAL_BASE").write_text(sh(d,"git","rev-parse","HEAD").stdout)
GI="__pycache__/\n*.pyc\n.pytest_cache/\n"
CONF="[tool.pytest.ini_options]\npythonpath=['.']\n"
