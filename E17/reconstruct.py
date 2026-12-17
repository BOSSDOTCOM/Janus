"""Use the audited survey clock reconciliation in place of the initial strict timer assertion."""
from pathlib import Path
p=Path(__file__).with_name('offline.py')
s=p.read_text()
assert s.count("'inference.py'")==1
s=s.replace("'inference.py'","'auditclock.py'")
s=s.replace("'render17.py'","'stress17.py','explorer.py'")
exec(compile(s,str(p),'exec'),dict(__name__='__main__',__file__=str(p)))
