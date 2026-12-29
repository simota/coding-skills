"""decide.py MAIN_RUNS SMALL_RUNS: apply the preregistered adoption rules to the recorded trials"""
import json,sys,glob,statistics as st,collections as c
def load(d):
    D=c.defaultdict(list)
    for f in glob.glob(d+"/*/record.json"):
        if "/void-" not in f: m=json.load(open(f)); D[m["task"],m["cond"]].append(m)
    return D
md=lambda ms,k:st.median(m.get(k) or 0 for m in ms)
def show(name,D):
    T=sorted({t for t,_ in D},key=lambda t:int(t[1:])); out={}
    print(f"\n## {name}\ntask | "+" | ".join(f"{x}: scores / input k" for x in "ABC"))
    for t in T: print(t,"|"," | ".join(f"{[round(m['score']) for m in sorted(D[t,x],key=lambda m:m['rep'])]} {md(D[t,x],'inp')/1000:.0f}" for x in "ABC"))
    for x in "ABC":
        ms=[m for t in T for m in D[t,x]]
        out[x]=dict(score=st.mean(md(D[t,x],"score") for t in T),inp=st.mean(md(D[t,x],"inp") for t in T),crit=sum(bool(m["critical_miss"]) for m in ms),n=len(ms),
          med={t:md(D[t,x],"score") for t in T},out=st.mean(md(D[t,x],"out") for t in T),turns=st.mean(md(D[t,x],"turns") for t in T),cost=st.mean(md(D[t,x],"cost") for t in T),sec=st.mean(md(D[t,x],"seconds") for t in T),
          setb=st.mean(st.mean(m["skill_bytes"]+m["set_read_bytes"] for m in D[t,x]) for t in T),to=sum(m["timeout"] for m in ms),infra=sum(m["infra_failure"] for m in ms))
        o=out[x]; print(f"{x}: score {o['score']:.1f} critical-miss {o['crit']}/{o['n']} input {o['inp']/1000:.1f}k output {o['out']:.0f} turns {o['turns']:.1f} cost ${o['cost']:.4f} seconds {o['sec']:.0f} set-text {o['setb']:.0f}B timeouts {o['to']} infra {o['infra']}")
    return out
o,h=show("main",load(sys.argv[1])),show("small",load(sys.argv[2]))
A,B,C=o["A"],o["B"],o["C"]; r=(B["inp"]-C["inp"])/(A["inp"]-C["inp"])
print("\n1 main score",B["score"]>=A["score"]-1,"no task down >5",all(B["med"][t]>=A["med"][t]-5 for t in A["med"]),"critical",B["crit"]<=A["crit"])
print("2 small score",h["B"]["score"]>=h["A"]["score"]-2,"critical",h["B"]["crit"]<=h["A"]["crit"])
print(f"3 G1 overhead ratio {r:.2f} target<=0.5 {r<=.5} progress<=0.75 {r<=.75}")
print("G3 small critical halved",h["B"]["crit"]*2<=h["A"]["crit"],"| reduced",h["B"]["crit"]<h["A"]["crit"])
