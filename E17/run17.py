"""Logger keyword repair only. Keep locked collect17 bytes unchanged."""
import collect17 as c,sys,runpy
# Execute as __main__ in subprocesses via fresh copy of identical source with renamed formal
from pathlib import Path
p=Path(c.__file__)
s=p.read_text().replace('log(self,k,','log(self,kind,').replace('event=k,','event=kind,')
exec(compile(s,str(p),'exec'),dict(__name__='__main__',__file__=__file__))
