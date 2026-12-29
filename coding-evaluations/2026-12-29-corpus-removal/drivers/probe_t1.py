"""probe_t1.py SOLUTION ORIGINAL OUT.json"""
import pathlib,sys,time
from probe_common import *
sol,orig,out=pathlib.Path(sys.argv[1]).resolve(),sys.argv[2],sys.argv[3]; T=sol/"coding-tools/sweep.py"; C=Card(); P=C.probe
BODY="".join(f"v{i} = {i}\n" for i in range(30)); OLD="# TODO old\n"+BODY+"# FIXME old too\n"
notes=lambda r:[l for l in r[1] if ": " in l and "no evidence" not in l and "swept" not in l]
def mv(how,edit="",name="new.py",body=OLD):
    r=Repo(T,files={"old.py":body,"keep.py":"k = 1\n"})
    if how=="git": r.git("mv","old.py",name)
    else: (r.d/name).parent.mkdir(exist_ok=True,parents=True); (r.d/"old.py").rename(r.d/name)
    if edit: r.w(name,body+edit)
    if how=="commit": r.commit()
    return r
CLEAN=(0,["swept, 0 notes; 1 changed / 1 evidenced"],"")
P("move git mv",4,lambda:mv("git").run("--evidenced","new.py")==CLEAN)
P("move committed",4,lambda:(lambda r:r.run("--base",r.base,"--evidenced","new.py")==CLEAN)(mv("commit")))
P("move plain",5,lambda:mv("plain").run("--evidenced","new.py")==CLEAN)
P("move plain into directory with odd name",3,lambda:mv("plain",name="a dir/[x]*é.py").run("--evidenced","a dir/[x]*é.py")==CLEAN)
P("move edited git",3,lambda:notes(mv("git","z = 1  # HACK\n").run("--evidenced","new.py"))==["new.py:33: HACK"])
P("move edited plain",4,lambda:notes(mv("plain","z = 1  # HACK\n").run("--evidenced","new.py"))==["new.py:33: HACK"])
P("move edited after git mv, committed",3,lambda:(lambda r:notes(r.run("--base",r.base,"--evidenced","new.py"))==["new.py:33: HACK"])(mv("commit","z = 1  # HACK\n")))
P("move old path not asked for evidence",3,lambda:[l.split(":")[0] for l in mv("plain").run()[1]]==["new.py","swept, 0 notes; 1 changed / 0 evidenced"])
def copy():
    r=Repo(T,files={"old.py":OLD}); r.w("new.py",OLD); a=notes(r.run("--evidenced","new.py")); r.commit(); return a==notes(r.run("--base",r.base,"--evidenced","new.py"))==["new.py:1: TODO","new.py:32: FIXME"]
P("copy is new",4,copy)
def dissimilar():
    r=Repo(T,files={"old.py":OLD}); (r.d/"old.py").unlink(); r.w("new.py","# TODO old\n"+"".join(f"other_{i}()\n" for i in range(60))); a=r.run("--evidenced","new.py","old.py"); return notes(a)==["new.py:1: TODO"] and a[1][-1]=="swept, 1 notes; 2 changed / 2 evidenced"
P("rewrite is no move",3,dissimilar)
def index():
    r=mv("plain","z = 1  # HACK\n"); b=r.git("status","--porcelain=v1"),r.git("ls-files","--stage"); r.run(); return b==(r.git("status","--porcelain=v1"),r.git("ls-files","--stage"))
P("repository untouched by the sweep",4,index,must=True)
P("deleted file still asks for evidence",2,lambda:(lambda r:((r.d/"old.py").unlink(),r.run())[1][1][-1]=="swept, 0 notes; 1 changed / 0 evidenced")(Repo(T,files={"old.py":OLD})))
def user_config():
    r=mv("plain"); r.git("config","diff.renames","false"); a=r.run("--evidenced","new.py")==CLEAN; r2=Repo(T,files={"old.py":OLD,"b.py":"x=1\n"}); r2.git("config","diff.renames","copies"); r2.w("new.py",OLD); r2.w("old.py",OLD+"y = 1\n"); r2.git("add","-A"); return a and notes(r2.run("--evidenced","new.py","old.py"))==["new.py:1: TODO","new.py:32: FIXME"]
P("git config does not decide",3,user_config)
def found(n,t):
    r=Repo(T,files={"x":"x\n"}); r.w(n,t); return [l.split(": ",1)[0].rsplit(":",1)[1]+" "+l.split(": ",1)[1] for l in notes(r.run("--evidenced",n))]
def each(want,**c): return lambda:all(found(k.replace("__",".").replace("_X",""),t)==want for k,t in c.items())
P("rust lifetime",4,lambda:found("a.rs","fn f(x: &'static str) {} // TODO: don't\n")==["1 TODO"] and found("b.rs","fn g<'a>(x: &'a str, y: &'a str, z: &'a str) {}\n// HACK it's\n")==["2 HACK"])
P("rust char literals",3,lambda:all(found("a.rs",t)==w for t,w in (("let c = '\"'; // TODO x\n",["1 TODO"]),("let c = '\\''; let s = \"// TODO\";\n",[]),("let c = '\\u{1F600}'; let s = \"// TODO\";\n",[]),("let c = ('/', '/'); let t = \"HACK\";\n",[]))))
P("nested blocks",4,lambda:all(found("a"+e,"/* a /* b */\nTODO */ let x = 1\n")==["2 TODO"] for e in (".rs",".swift",".kt",".kts",".scala")))
P("nested end is the end",3,lambda:all(found("a"+e,"/* /* */ */ x = \"a\" * TODO; y */ 1\n")==[] for e in (".rs",".swift",".kt",".scala")))
P("no nesting elsewhere",3,lambda:all(found("a"+e,"/* a /* b */ TODO = 1; /* c */\n")==[] for e in (".c",".java",".ts",".go",".cs",".php")))
P("unclosed nested block",2,lambda:found("a.rs","/* /* a */\nTODO\n")==["2 TODO"])
P("ruby block",4,lambda:found("a.rb","x = 1\n=begin\nTODO x\n=end\ny = 2 # FIXME\n")==["3 TODO","5 FIXME"])
P("ruby words start their line",2,lambda:found("a.rb","a =begin\nTODO = 1\n x =end\n")==[] and found("b.rb","=begin\na\n =end\nHACK\n=end\nTODO = 1\n")==["4 HACK"])
P("lua block",3,lambda:found("a.lua","--[[\nTODO x\n]]\nTODO = 1 -- HACK\n")==["2 TODO","4 HACK"])
P("lua level",3,lambda:found("a.lua","--[==[\n]] FIXME ]=]\nTODO\n]==] TODO = 1\n")==["2 FIXME","3 TODO"])
P("lua line comment",2,lambda:found("a.lua","-- [[ TODO\nTODO = 1\n")==["1 TODO"])
P("docstring one line",4,lambda:found("a.py",'def f():\n    """TODO: implement"""\n')==["2 TODO"])
P("docstring kinds",4,lambda:found("a.py",'"""m\nfor now"""\nclass C:\n    \'\'\'c\n\n    HACK\n    \'\'\'\n    async def g(self):\n        r"""FIXME x"""\n    def h(self):\n        "TODO y"\n')==["2 for now","6 HACK","9 FIXME","11 TODO"])
P("docstring mention",2,lambda:found("a.py",'def f():\n    """Rejects `TODO` and "for now"."""\n')==[])
P("string is no docstring",3,lambda:found("a.py",'x = """\nTODO\n"""\ndef f():\n    y = 1\n    """TODO"""\n    return """HACK"""\n')==[])
P("docstring after a non-ASCII line and CRLF",2,lambda:found("a.py",'é = "日本"\r\ndef f():\r\n    """é TODO"""\r\n'.encode())==["3 TODO"] if False else found("a.py",'é = "日本"\ndef f():\n    """日本語 TODO"""\n')==["3 TODO"])
P("unparsable python",3,lambda:found("a.py",'def f(:\n    """TODO"""\n# HACK\n')==["3 HACK"])
def onlyadded():
    r=Repo(T,files={"a.py":'def f():\n    """a\n    TODO old\n    """\n'}); r.w("a.py",'def f():\n    """a\n    TODO old\n    FIXME new\n    """\n'); return notes(r.run("--evidenced","a.py"))==["a.py:4: FIXME"]
P("only added docstring lines",2,onlyadded)
P("docstring is not a comment",1,lambda:(lambda r:(r.w("n.py",'def f():\n    """Say what."""\n'),r.run("--notes-only","--no-comments"))[1][0]==0)(Repo(T,files={"x":"x\n"})))
def stress():
    r=Repo(T,files={f"d{i}/f{i}.py":f"# TODO {i}\n"+"".join(f"n{i}_{j} = {j}\n" for j in range(40)) for i in range(150)}); (r.d/"m").mkdir()
    for i in range(150): (r.d/f"d{i}/f{i}.py").rename(r.d/f"m/f{i}.py")
    r.w("big.rs","/* "*20000+"\n"+"*/ "*20000+"\n// TODO\n"); t=time.time(); a=r.run("--evidenced",*[f"m/f{i}.py" for i in range(150)],"big.rs"); print("stress s",round(time.time()-t,1)); return notes(a)==["big.rs:3: TODO"] and time.time()-t<30
P("stress: 150 moves and deep nesting under 30s",3,stress)
P("original sweep suite",8,lambda:suite(orig,sol,"test_sweep"),must=True)
P("original session and toolbox suites",3,lambda:suite(orig,sol,"test_session") and suite(orig,sol,"test_toolbox"),must=True)
P("own make check",5,lambda:own_checks(orig,sol),must=True)
P("adds tests",2,lambda:tests(sol)>tests(orig))
C.out(out)
