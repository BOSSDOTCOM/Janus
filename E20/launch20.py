"""Local UCI runner. Uses the Python standard library only. The exe itself needs no Python."""
import argparse
from pathlib import Path
import subprocess
import json
from hashlib import sha256
root=Path(__file__).resolve().parent
def load(file):return json.loads(file.read_bytes())
def require(ok,why):
    if not ok:raise ValueError(why)
def bundle(fit,kind,native):
    contract=load(root/'contract.json')
    cfg=contract[kind]
    if fit=='pilot0':
        folder=root/'pilot'/('pilot0-'+cfg['name']+'-d1-base-'+str(cfg['setting']))
    else:
        require(fit in contract['seeds'],'unknown fit')
        folder=root/'fits'/fit/kind
    exe=root/'players'/(kind+('-native.exe' if native else '-x64.exe'))
    model=folder/'model.jn'
    builds=load(root/'players/builds.json')['targets'][exe.name]
    trained=load(folder/'done.json')
    require(builds['kind']==cfg['name']==trained['name'],'configuration mismatch')
    require(trained['a']==fit and trained['rate']==cfg['setting'] and trained['steps']==cfg['steps'],'wrong fit')
    require(sha256(exe.read_bytes()).hexdigest()==builds['sha'],'wrong executable')
    raw=model.read_bytes()
    digest=sha256(raw[:-64]).hexdigest()
    require(digest==trained['id'] and raw[-64:]==digest.encode(),'payload or trailer mismatch')
    require(sha256(raw).hexdigest()==trained['sha'],'wrong weight file')
    seal=root/'lock-players.json'
    if seal.exists():
        entries=load(seal)['entries']
        for p in [exe,model,folder/'done.json',root/'players/builds.json',root/'contract.json']:
            require(entries[p.relative_to(root).as_posix()]==sha256(p.read_bytes()).hexdigest(),str(p))
    return [str(exe),str(model),digest]
def launch():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fit',default='f00',help='preassigned paired fit, f00 through f23')
    parser.add_argument('--kind',default='Neural',choices=['Neural','Additive','MatchedLinear'])
    parser.add_argument('--native',action='store_true',help='only on the recorded native target')
    parser.add_argument('--command',action='store_true',help='print a Windows launch command and exit')
    a=parser.parse_args()
    argv=bundle(a.fit,a.kind,a.native)
    if a.command:
        print(subprocess.list2cmdline(argv))
        return 0
    return subprocess.run(argv).returncode
if __name__=='__main__':raise SystemExit(launch())
