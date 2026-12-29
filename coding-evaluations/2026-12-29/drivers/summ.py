import json,sys,glob,statistics as st,collections as c
D=c.defaultdict(list)
for d in sys.argv[1:]:
    for f in glob.glob(d+"/*/record.json"):
        if "/void-" in f: continue
        m=json.load(open(f)); D[m['task'],m['cond']].append(m)
conds=sorted({k[1] for k in D}); tasks=sorted({k[0] for k in D})
md=lambda ms,k:st.median(m.get(k) or 0 for m in ms)
for t in tasks:
    for x in conds:
        ms=D.get((t,x)); 
        if ms: print(f"{t:4} {x:3} n={len(ms)} med={md(ms,'score'):5} all={sorted(m['score'] for m in ms)} crit={sum(bool(m['critical_miss']) for m in ms)} inp={md(ms,'inp')/1000:.0f}k out={md(ms,'out')} t={md(ms,'seconds'):.0f} sk={[m['skills'][0] if m['skills'] else '-' for m in ms]} miss={dict(c.Counter(n for m in ms for n,_,_,ok in m['checks'] if not ok))}")
for x in conds:
    r=[D[t,x] for t in tasks if (t,x) in D]; a=[m for ms in r for m in ms]
    print(f"== {x}: mean-of-medians score={st.mean(md(m,'score') for m in r):.1f} inp={st.mean(md(m,'inp') for m in r)/1000:.1f}k out={st.mean(md(m,'out') for m in r):.0f} t={st.mean(md(m,'seconds') for m in r):.1f} turns={st.mean(md(m,'turns') for m in r):.1f} cost=${st.mean(md(m,'cost') for m in r):.3f} setbytes={st.mean(st.mean(m['skill_bytes']+m['set_read_bytes'] for m in ms) for ms in r):.0f} crit={sum(bool(m['critical_miss']) for m in a)}/{len(a)} full={sum(m['score']==100 for m in a)}/{len(a)} total$={sum(m.get('cost') or 0 for m in a):.2f}")
