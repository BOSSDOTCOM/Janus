"""Isolate a *new* physical measurement. Apply only the reader and analysis errata.
No acquisition, competition, optimizer or other experiment starts in this program.
Options of recollect.py: --prepare NEW or --exercise. Default lists the pinned inputs.
"""
from pathlib import Path
import sys, subprocess as sp, json, os, datetime, hashlib
import recollect as source
root=source.root
base=source.expand
def add(dest,data):
    with dest.open('xb') as stream:stream.write(data)
def checked(target,names):
    base(target,names)
    d=target/'E20'
    # These go in an isolated local tree only. All four are separate files added
    # subsequent to the rehearsal. None is a participant, label or allocation.
    adapter={'clock20.py':'f94e24c8','run20.py':'f94e24c8','calls20.py':'ec995619','grain20.py':'ec995619'}
    versions={}
    for path,rev in adapter.items():
        body=sp.check_output(['git','show',rev+':E20/'+path],cwd=root)
        assert body==(root/'E20'/path).read_bytes(),path
        add(d/path,body)
        versions[path]=dict(tag=rev,sha256=hashlib.sha256(body).hexdigest())
    # The design-only source omits its old *living* journal. Start a new one so
    # that linked instructions are meaningful even on the first dry run.
    info=dict(prepared=datetime.datetime.now(datetime.timezone.utc).isoformat(),
              base=source.base,adapters=versions,stage='no new questions asked')
    add(d/'ledger.json',json.dumps(info,indent=2).encode())
    add(d/'Progress.md',b'# Local physical repeat\n\nPilot inputs only at preparation. [Journal](ledger.json). Keep new measurements separate.\n')
    env=dict(os.environ,PYTHONNOUSERSITE='1',PYTHONIOENCODING='utf-8',PIP_NO_INDEX='1')
    for k in ['PYTHONPATH','PYTHONOPTIMIZE','PYTHONSTARTUP']:env.pop(k,None)
    for t in ('lab/setup_lab.py','E20/reconstruct.py trial links','E20/clock20.py tests','E20/run20.py'):
        sp.run([sys.executable,'-B',*t.split()],check=True,cwd=target,env=env)
    assert not (d/'physical').exists() and not (d/'protected').exists() and not (d/'fits').exists()
    assert not any((d/'paid').glob('f[0-9][0-9]'))
    print('PASS unpurchased histories, new journal, signed reader and pilot negative controls',versions,flush=True)
if __name__=='__main__':
    source.expand=checked
    source.main()
