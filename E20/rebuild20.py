"""Complete E20 reconstruction. Read a committed tree, work under disposable out/e20.
No engine match, teacher purchase, remote service or physical timing acquisition.
"""
from pathlib import Path
import os, subprocess as sp, sys, shutil
import complete20 as amended
from complete20 import offline

# Steps added after the evidence seal. The locked inference still runs first.
more=[
    'evidence20.py', 'after20.py', 'composition20.py', 'auditstats20.py',
    'exposure20.py', 'hingecheck.py', 'utility20.py', 'endtrace20.py',
    'endgrain20.py', 'split20.py', 'splitcheck20.py', 'pricecheck20.py',
    'init20.py plan verify_all', 'journal20.py', 'suffixvalue20.py rebuild',
    'correctability20.py', 'pinpoint20.py rebuild', 'projection20.py',
    'positive20.py', 'peer20.py', 'balance20.py', 'supplement20.py', 'rebuild20.py --companion'
]
def instructions(development=False):
    assert not development
    for step in amended.instructions(development):
        if step=='E20/reconstruct.py':
            yield from ('E20/'+s for s in more)
        yield step
        if step=='E20/reconstruct.py':
            # A guard against routing a valid model to the wrong games. Reissue every
            # completed decision at recorded deterministic depth in a separate process.
            yield 'E20/witness20.py rebuild'

def main():
    if not __debug__:raise SystemExit('enable assertions')
    if sys.argv[1:]==['--companion']:
        if 'JANUS_BROWSER_API' in os.environ and shutil.which('node'):
            sp.run(['node','E20/turns.cjs'],cwd=offline.root,check=True)
        else:print('Optional companion browser interaction skipped on this host',flush=True)
        return
    ordered=list(instructions())
    assert ordered.count('E20/reconstruct.py')==1
    assert ordered.count('E20/witness20.py rebuild')==1
    assert ordered.count('E20/util20.py verify')==2
    assert ordered[-2:]==['E20/util20.py verify','E20/sourcecheck.py independent']
    assert all((offline.root/c.split()[0]).is_file() for c in ordered)
    if sys.argv[1:]==['--plan']:
        print(*ordered,sep='\n')
        return
    if len(sys.argv)!=1:raise SystemExit('usage: python -B E20/rebuild20.py [--plan]')
    for f in ['rebuild20.py','complete20.py','offline.py']:
        body=sp.check_output(['git','show','HEAD:E20/'+f],cwd=offline.root)
        if (offline.root/'E20'/f).read_bytes()!=body:raise SystemExit('commit the launcher first: '+f)
    print('FULL E20',len(ordered),'steps. Use --plan to list.',flush=True)
    offline.instructions=instructions
    offline.run()

if __name__=='__main__':main()
