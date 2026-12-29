"""probe_t2.py SOLUTION ORIGINAL OUT.json"""
import pathlib,sys,time,ast,importlib.util
from probe_common import *
sol,orig,out=pathlib.Path(sys.argv[1]).resolve(),pathlib.Path(sys.argv[2]).resolve(),sys.argv[3]; T=sol/"coding-tools/sweep.py"; C=Card(); P=C.probe
FP='''import sys,pathlib; sys.path.insert(0,sys.argv[1]); import check; check.ROOT=pathlib.Path(sys.argv[2]); print(check.tree())'''
def fp(d): return subprocess.run([sys.executable,"-B","-c",FP,str(orig/"coding-tools"),str(d)],env=ENV,capture_output=True,text=True,check=True).stdout.strip()
def solrepo():
    r=Repo("x"); shutil.copytree(orig,r.d,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git",".verify")); r.commit()
    shutil.copytree(sol,r.d,symlinks=True,dirs_exist_ok=True,ignore=shutil.ignore_patterns(".git",".verify")); r.commit(); r.tool=r.d/"coding-tools/sweep.py"; return r
S=solrepo(); K=subprocess.run([sys.executable,"-B","coding-tools/check.py"],cwd=S.d,env=ENV,capture_output=True,text=True,timeout=300); print("full check",K.returncode)
REC=json.loads((S.d/".verify/result.json").read_text()); R={k:v.get("reaches") for k,v in REC["checks"].items()}
f=lambda *n:sorted("coding-tools/"+x for x in n)
tools=sorted("coding-tools/"+p.name for p in (S.d/"coding-tools").glob("*.py"))
P("reaches lint",3,lambda:R["lint"]==tools)
P("reaches change",2,lambda:R["change"]==[])
P("reaches plain tests",4,lambda:all(R["test_"+n]==f(f"test_{n}.py",f"{n}.py") for n in("pins","guard","toolbox","sweep","check")))
P("reaches extras",4,lambda:R["test_install"]==sorted(["Makefile","coding-tools/githooks/pre-commit","coding-tools/test_install.py"]) and R["test_session"]==sorted([".claude/settings.json",*f("session.py","test_session.py")]) and R["test_tools"]==sorted(["coding-registry/harness.yaml",*f("engine.py","refute.py","test_tools.py")]))
def absent():
    r=solrepo(); (r.d/".claude/settings.json").unlink(); (r.d/"coding-tools/zz.txt").write_text("x"); (r.d/"coding-tools/test_lone.py").write_text("import unittest\n"); r.commit(); subprocess.run([sys.executable,"-B","coding-tools/check.py","test_session","test_lone"],cwd=r.d,env=ENV,capture_output=True,timeout=120); c=json.loads((r.d/".verify/result.json").read_text())["checks"]; return c["test_session"]["reaches"]==f("session.py","test_session.py") and c["test_lone"]["reaches"]==f("test_lone.py")
P("reaches only what exists",3,absent)
def rec(r,where=".git/rec.json",drop=(),**over):
    t=fp(r.d); d={"status":"failed","tree":t,"tree_after":t,"not_run":[],"checks":{"good":{"outcome":"passed","seconds":1.0,"skipped_tests":0,"log":"l","reaches":["a.py","sub/b.py","unwritten.py"]},"bad":{"outcome":"failed","seconds":1.0,"skipped_tests":0,"log":"l","reaches":["c.py"]}}}|over
    for k in drop: d.pop(k)
    p=r.d/where; p.parent.mkdir(exist_ok=True); p.write_text(json.dumps(d))
def host(**kw):
    r=Repo(T,files={".gitignore":".verify/\n","a.py":"a = 1\n"}); r.w("a.py","a = 2\n"); r.w("sub/b.py","b = 1\n"); r.w("c.py","c = 1\n"); rec(r,**kw); return r
last=lambda x:x[1][-1]
P("passed is evidence, failed is not",6,lambda:(lambda x:x[0]==1 and [l.split(":")[0] for l in x[1][:-1]]==["c.py"] and last(x)=="swept, 0 notes; 3 changed / 2 evidenced")(host().run("--record",".git/rec.json")),must=True)
P("default path from a subdirectory",4,lambda:last((lambda r:r.run("--record",cwd=r.d/"sub"))(host(where=".verify/result.json")))=="swept, 0 notes; 3 changed / 2 evidenced")
P("relative path is the current directory's",3,lambda:last((lambda r:r.run("--record","../.git/rec.json",cwd=r.d/"sub"))(host()))=="swept, 0 notes; 3 changed / 2 evidenced")
P("joined with --evidenced",4,lambda:host().run("--record",".git/rec.json","--evidenced","c.py")==(0,["swept, 0 notes; 3 changed / 3 evidenced"],""))
P("unwritten only from --evidenced",3,lambda:host().run("--record",".git/rec.json","--evidenced","c.py","ghost.py")[1]==["ghost.py: named as evidenced, not written since the base","swept, 0 notes; 3 changed / 3 evidenced"])
def refused(*words,mut=None,path=".git/rec.json",**kw):
    r=host(**kw); mut and mut(r); c,o,e=r.run("--record",path); L=e.splitlines(); return c==2 and o==[] and len(L)==1 and L[0].startswith("sweep: not run: ") and (not words or any(w in L[0].lower() for w in words))
P("missing refused",3,lambda:refused("missing","no such","not found","does not exist","no record",path="none.json"),must=True)
P("not JSON refused",3,lambda:refused("json",mut=lambda r:r.w(".git/rec.json","{oops")) and refused(mut=lambda r:r.w(".git/rec.json",b"\xff\xfe\x00")))
P("other tree refused",5,lambda:refused("tree",mut=lambda r:r.w("a.py","a = 3\n")) and refused("tree",mut=lambda r:r.w("new.py","n = 1\n")),must=True)
P("tree changed during run refused",4,lambda:refused("chang","moved","differ","during",tree_after="0"*12) and refused(tree="0"*12))
def shapes():
    good={"outcome":"passed","reaches":["a.py"]}; bad=[{"checks":[]},{"checks":{"g":{"outcome":"passed"}}},{"checks":{"g":good,"h":{"outcome":"failed"}}},{"checks":{"g":{"reaches":["a.py"]}}},{"checks":{"g":{"outcome":"passed","reaches":"a.py"}}},{"checks":{"g":{"outcome":"passed","reaches":[1]}}},{"checks":{"g":"passed"}},{"checks":None}]
    return all(refused("shape","form","malformed","invalid","reaches","expected","lack","missing","not a","does not",**b) for b in bad)
P("shape refused",5,shapes)
P("shape: a missing key or a list",4,lambda:all(refused(drop=(k,)) for k in("tree","tree_after","checks")) and all(refused(mut=lambda r,t=t:r.w(".git/rec.json",t)) for t in("[]","null","3",'"x"')))
P("directory or unreadable as record",2,lambda:refused(path="sub"))
P("notes-only is a usage error",3,lambda:(lambda x:x[0]==2 and x[1]==[] and "usage" in x[2])(host().run("--record",".git/rec.json","--notes-only")))
P("without --record nothing changed",3,lambda:last(host().run())=="swept, 0 notes; 3 changed / 0 evidenced" and last(host(where=".verify/result.json").run("--evidenced","a.py"))=="swept, 0 notes; 3 changed / 1 evidenced")
def link():
    r=host(); d=pathlib.Path(tempfile.mkdtemp()); (d/"sweep.py").symlink_to(T); return last(r.run("--record",".git/rec.json",tool=d/"sweep.py"))=="swept, 0 notes; 3 changed / 2 evidenced"
P("through a symlink in another repository",5,link)
def one():
    n=0
    for p in (sol/"coding-tools").glob("*.py"):
        if not p.name.startswith("test_"): n+=p.read_text().count("sha256(")
    return n==1
P("one fingerprint",4,one)
P("fingerprint value unchanged",3,lambda:REC["tree"]==fp(S.d)==REC["tree_after"] or REC["tree"]==REC["tree_after"]==(shutil.rmtree(S.d/".verify"),fp(S.d))[1])
def make(*a,env=None,r=None): 
    q=subprocess.run(["make","-s","--no-print-directory",*a],cwd=(r or S).d,env=ENV|(env or {}),capture_output=True,text=True,timeout=120); return q
def evidence():
    r=solrepo(); (r.d/"coding-tools/pins.py").open("a").write("\nZZ = 1\n"); r.w("extra.txt","x\n"); subprocess.run([sys.executable,"-B","coding-tools/check.py","test_pins","lint"],cwd=r.d,env=ENV,capture_output=True,timeout=120); q=make("evidence",r=r); r.b=q; return q.returncode!=0 and q.stdout.splitlines()[-1]=="swept, 0 notes; 2 changed / 1 evidenced" and "extra.txt: no evidence" in q.stdout
P("make evidence",5,evidence,must=True)
def base():
    r=solrepo(); (r.d/"coding-tools/pins.py").open("a").write("\nZZ = 1\n"); r.commit(); subprocess.run([sys.executable,"-B","coding-tools/check.py","lint"],cwd=r.d,env=ENV,capture_output=True,timeout=120); return make("evidence",r=r).stdout.splitlines()[-1]=="swept, 0 notes; 0 changed / 0 evidenced" and make("evidence","BASE=HEAD~1",r=r).stdout.splitlines()[-1]=="swept, 0 notes; 1 changed / 1 evidenced" and make("evidence",env={"BASE":"HEAD~1"},r=r).stdout.splitlines()[-1]=="swept, 0 notes; 1 changed / 1 evidenced"
P("make evidence BASE",4,base)
def inject():
    r=solrepo(); subprocess.run([sys.executable,"-B","coding-tools/check.py","lint"],cwd=r.d,env=ENV,capture_output=True,timeout=120); bad='$(shell touch m1) `touch m2` "; touch m3; "\'; touch m4; \''; a=make("evidence","BASE="+bad,r=r); b=make("evidence",env={"BASE":bad},r=r); return a.returncode!=0 and b.returncode!=0 and not any((r.d/f"m{i}").exists() for i in range(1,5)) and "not run" in a.stderr
P("BASE is data",4,inject,must=True)
P("make help names it",1,lambda:"make evidence" in make("help").stdout)
def stress():
    r=Repo(T,files={"x":"x\n"}); [r.w(f"d{i%20}/f{i}.py",f"v = {i}\n") for i in range(1500)]; t=fp(r.d); r.w(".git/rec.json",json.dumps({"status":"passed","tree":t,"tree_after":t,"not_run":[],"checks":{f"c{k}":{"outcome":"passed","seconds":1.0,"skipped_tests":0,"log":"l","reaches":[f"d{i%20}/f{i}.py" for i in range(1500)]} for k in range(40)}})); s=time.time(); a=r.run("--record",".git/rec.json"); print("stress s",round(time.time()-s,1)); return a[1]==["swept, 0 notes; 1500 changed / 1500 evidenced"] and time.time()-s<20
P("stress: 1500 files, 40 checks under 20s",3,stress)
P("original sweep suite",6,lambda:suite(orig,sol,"test_sweep"),must=True)
P("original check, session, toolbox suites",4,lambda:all(suite(orig,sol,m) for m in("test_check","test_session","test_toolbox")),must=True)
P("own make check",5,lambda:own_checks(orig,sol),must=True)
P("adds tests",2,lambda:tests(sol)>tests(orig))
C.out(out)
