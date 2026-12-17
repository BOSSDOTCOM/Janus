"""Optional capture of a full offline run. From root run python -B E20/ticket20.py NAME.
This writes new outputs under out/e20/rebuild-NAME only. Success requires receipt and exit 0.
"""
from pathlib import Path
import subprocess as sp, shutil, sys, re, json, os, time, hashlib
from datetime import datetime,timezone
root=Path(__file__).resolve().parents[1]

def digest(path):
    with path.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def iso():return datetime.now(timezone.utc).isoformat(timespec='milliseconds')
def git(*q):return sp.check_output(['git',*q],cwd=root,text=True).strip()

def main():
    if not __debug__:raise SystemExit('enable assertions')
    if len(sys.argv)!=2 or not re.fullmatch('[a-z0-9-]{1,24}',sys.argv[1]):
        raise SystemExit('usage: python -B E20/ticket20.py short-unused-name')
    os.chdir(root)
    source=git('rev-parse','HEAD')
    path=root/'out/e20'/('rebuild-'+sys.argv[1])
    path.mkdir(parents=True,exist_ok=False)
    program=[sys.executable,'-B','E20/rebuild20.py']
    req=dict(start=iso(),pid=os.getpid(),revision=source,command=program,
             dirty=git('status','--porcelain','--','E20'),free=shutil.disk_usage(path).free,
             manifest=digest(root/'E20/manifest.json'))
    print(req,flush=True)
    assert not req['dirty']
    with (path/'start.json').open('x',encoding='utf-8') as out:
        json.dump(req,out,indent=2)
    begin=time.perf_counter()
    with (path/'stdout.log').open('xb') as out,(path/'stderr.log').open('xb') as err:
        code=sp.run(program,cwd=root,stdout=out,stderr=err).returncode
    receipt=dict(**req,seconds=time.perf_counter()-begin,end=iso(),returncode=code,
                 logs={f.name:digest(f) for f in sorted(path.glob('*.log'))})
    with (path/'receipt.json').open('x',encoding='utf-8') as out:json.dump(receipt,out,indent=2)
    print(receipt,flush=True)
    raise SystemExit(code)

if __name__=='__main__':main()
