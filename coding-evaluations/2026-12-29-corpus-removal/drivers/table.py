import json,pathlib,statistics as st,sys
O=pathlib.Path(__file__).resolve().parent/sys.argv[1]; R={}
for f in sorted(O.glob("t*/score.json")):
    t,c,r=f.parent.name.split("-"); s=json.loads(f.read_text()); m=json.loads((f.parent/"record.json").read_text()); R.setdefault((c,t),[]).append((s,m))
for c in sorted({k[0] for k in R}):
    meds=[]
    for t in("t1","t2"):
        x=R[c,t]; sc=[s["score"] for s,_ in x]; meds.append(st.median(sc)); med=lambda k:st.median(m[k] for _,m in x)
        print(c,t,"scores",sc,"median",meds[-1],"range",round(max(sc)-min(sc),2),"auto",[s["auto"] for s,_ in x],"judge",[s["judge"] for s,_ in x],"critical runs",sum(bool(s["must_failed"]) for s,_ in x),"| in",med("inp"),"out",med("out"),"sec",med("seconds"),"$%.2f"%med("cost"))
        for s,_ in x: print("    failed",s["failed"],"must",s["must_failed"])
    print(c,"REPRESENTATIVE",round(st.mean(meds),3))
