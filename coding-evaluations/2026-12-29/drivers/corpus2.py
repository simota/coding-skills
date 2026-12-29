import sys,pathlib
sys.argv,roots=[sys.argv[0],*sys.argv[1:3]],sys.argv[3:]
src=open(__file__.replace('corpus2','corpus')).read().split('a,b=load')[0]; exec(src)
a,b=load(sys.argv[1],'a'),load(sys.argv[2],'b'); o=n=0; lost=set()
for r in roots:
  for p in pathlib.Path(r).rglob('*'):
    if p.suffix not in('.py','.js','.ts','.rb','.sh','.c','.h') or not p.is_file() or p.stat().st_size>400000: continue
    try:t=p.read_text()
    except Exception: continue
    for _,l in a.prose(str(p),t):
        x,y=a.noted(l),b.noted(l); o+=bool(x); n+=bool(y)
        if x and not y: lost.add(l.strip())
print(o,n,len(lost)); print('\n'.join(l[:125] for l in sorted(lost)))
