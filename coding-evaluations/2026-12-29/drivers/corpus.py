"""corpus.py OLD_sweep.py NEW_sweep.py: comments the old hedge rule flagged and the new one does not"""
import sys,pathlib,sysconfig,importlib.util
def load(p,n):
    s=importlib.util.spec_from_file_location(n,p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
a,b=load(sys.argv[1],'a'),load(sys.argv[2],'b'); o=n=0; lost=[]
for p in sorted(pathlib.Path(sysconfig.get_paths()['stdlib']).rglob('*.py')):
    if '/test' in str(p): continue
    try:t=p.read_text()
    except Exception: continue
    for _,l in a.prose(str(p),t):
        x,y=a.noted(l),b.noted(l); o+=bool(x); n+=bool(y)
        if x and not y: lost.append(l.strip())
print(o,n,len(lost)); print('\n'.join(l[:125] for l in lost))
