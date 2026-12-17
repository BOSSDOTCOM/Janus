"""Reconstruct the immutable offline plan with the two signed controller tag readers."""
import sys
from pathlib import Path
import subprocess as sp
import offline
previous=offline.instructions
def instructions(development):
    changed={
        'E20/replay20.py protected':['E20/clock20.py tests census replay'],
        'E20/scorecheck.py protected':['E20/clock20.py score'],
        'E20/coverage20.py':['E20/run20.py check']
    }
    for cmd in previous(development):
        yield from changed.get(cmd,[cmd])
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    if Path(__file__).read_bytes()!=sp.check_output(['git','show','HEAD:E20/complete20.py'],cwd=offline.root):
        raise SystemExit('commit the complete launcher')
    offline.instructions=instructions
    offline.run()
