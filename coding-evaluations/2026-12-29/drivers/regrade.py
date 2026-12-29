import sys,json,glob,importlib,pathlib,concurrent.futures as cf
sys.path.insert(0,str(pathlib.Path(__file__).parent)); mod=importlib.import_module(sys.argv[1])
def go(f):
    p=pathlib.Path(f); m=json.loads(p.read_text()); 
    if m.get("infra_failure"): return
    m["checks"]=[[n,x,c,bool(ok)] for n,x,c,ok in mod.T[m['task']][2](p.parent/"work",m["final"])]
    old=m["score"]; m["score"]=round(100*sum(x for _,x,_,ok in m["checks"] if ok)/sum(x for _,x,_,_ in m["checks"]),1); m["critical_miss"]=[n for n,_,c,ok in m["checks"] if c and not ok]
    p.write_text(json.dumps(m,ensure_ascii=False,indent=1))
    if old!=m["score"]: print(f.split('/')[-2],old,'->',m["score"],m["critical_miss"])
fs=[f for d in sys.argv[2:] for f in glob.glob(d+"/*/record.json") if "/void-" not in f]
with cf.ThreadPoolExecutor(4) as ex: list(ex.map(go,fs))
