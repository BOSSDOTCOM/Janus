"""Resolve the two pilot namespaces without modifying locked checks."""
from core15 import *
p=here/'audit.py'
assert sha(p)==read('lock-design.json')['files']['E15/audit.py']
s=p.read_text()
key="meta=read('results/'+name+'.json')"
assert s.count(key)==1
sys.path.insert(0,str(here))
exec(compile(s.replace(key,"meta=read('results/'+('pilotGames' if name=='pilot' else name)+'.json')"),str(p),'exec'))
