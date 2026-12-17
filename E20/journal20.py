"""Audit supplemental checkpoint fields. Never edit an old event or a scientific lock."""
from util20 import *
import stage
old='verification/journal-before.json'
def correct():
    # One-time bookkeeping. Older Powershell dropped empty positional arguments.
    source=sp.check_output(['git','show','d4fdd6d6:E20/ledger.json'],cwd=root)
    assert (R/'ledger.json').read_bytes()==source
    put(old,source)
    d=obj(old)
    original=obj('lock-evidence.json')['entries']
    extras=[k for k in d['completed'] if k not in stage.stages]
    assert len(extras)==110
    for k in extras:
        digest=sha(R/k)
        assert digest==hashlib.sha256(sp.check_output(['git','show','d4fdd6d6:E20/'+k],cwd=root)).hexdigest()
        assert k not in original or digest==original[k]
        assert d['frozen'].setdefault(k,digest)==digest
    d['completed']=[k for k in d['completed'] if k in stage.stages]
    stage.write(R/'ledger.json',json.dumps(d,indent=2)+'\n')
def check():
    hist=obj(old);now=obj('ledger.json')
    assert hist['history']==now['history'][:len(hist['history'])]
    assert now['current']==now['history'][-1]
    assert len(set(now['completed']))==len(now['completed']) and set(now['completed'])<=set(stage.stages)
    assert now['outstanding']==[s for s in stage.stages if s not in now['completed']]
    extra=set(hist['completed'])-set(stage.stages)
    assert extra<=now['frozen'].keys()
    for k,v in now['frozen'].items():
        if k=='baseline':assert v=='4ae1fdc2d06465a6884545c438e030d62296c5ec'
        else:assert sha(R/('Mandate.md' if k=='mandate' else k))==v,k
    assert all(now['frozen'][k]==v for k,v in hist['frozen'].items())
    print('PASS journal prefix',len(hist['history']),'intact, checked',len(extra),'additional receipt paths,',len(now['frozen']),'total pins')
if __name__=='__main__':
    pin(0)
    if sys.argv[1:]==['move_fields']:correct()
    check()
