"""Check an E20 Git handoff locally with the Python standard library.
Run from the original repo. No writes, collector or remote access.
Use --preflight on the computational checkpoint before the fresh export.
"""
from pathlib import Path
import datetime as dt
import hashlib,json,re,sys,subprocess as sp
from collections import Counter

base=Path(__file__).resolve().parent
root=base.parent
approved='4ae1fdc2d06465a6884545c438e030d62296c5ec'
def git(*cmd,raw=False):
    v=sp.check_output(['git',*cmd],cwd=root)
    return v if raw else v.decode('utf8').strip()
def sha(f):
    with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
def time(text):return dt.datetime.fromisoformat(text)
def obs(path):return json.loads((base/path).read_bytes())
def files(rev):
    z=git('ls-tree','-rz','--name-only',rev,'--','E20',raw=True).decode('utf8').split('\0')
    return {k[4:] for k in z if k}
def full_receipt(book):
    checks=[]
    for f in sorted((base/'verification/rebuild').glob('*/receipt.json')):
        q=json.loads(f.read_bytes())
        for k,h in q['logs'].items():assert sha(f.parent/k)==h,f
        source=q['revision']
        assert not q['dirty'] and git('rev-parse',source)==source
        git('merge-base','--is-ancestor',source,'HEAD')
        raw=git('show',source+':E20/manifest.json',raw=True)
        assert hashlib.sha256(raw).hexdigest()==q['manifest']
        tail=(f.parent/'stdout.log').read_text(encoding='utf8',errors='replace').splitlines()
        print('offline',source,'seconds',round(q['seconds'],2),'status',q['returncode'])
        if q['returncode']:continue
        assert re.fullmatch(r'PASS complete clean reconstruction '+source+r' .+ elapsed [0-9.]+ s',tail[-1]),tail[-1]
        n=int(tail[0].split()[2])
        assert sum(v.startswith('STEP ') for v in tail)==n
        assert any(v.startswith('complete 19200 ') and v.endswith('differences 0') for v in tail)
        assert sum(v.startswith('PASS ') and v.endswith('E20 files, locks included') for v in tail)==2
        prior=json.loads(raw)
        assert set(prior)<=set(book)
        altered={k for k in book if book[k]!=prior.get(k)}
        allowed={'Founder.md','Review.md','Decision.md','Results.md','Reproduce.md','README.md'}
        assert all(k in allowed or k.startswith('verification/rebuild/') for k in altered),sorted(altered)
        print('changed manifest entries since export',sorted(altered))
        checks.append(source)
    assert checks,'run the full reconstruction and archive its receipt'
    return checks

def review(live):
    head=git('rev-parse','HEAD')
    print('revision',head,git('status','--short','--branch'),flush=True)
    assert not git('status','--porcelain','--','E20')
    git('merge-base','--is-ancestor',approved,head)
    assert git('diff','--name-only',approved,head,'--','.',':!E20')==''
    assert git('log','--format=%H',approved+'..'+head,'--','.',':!E20')==''
    tracked=files(head)
    book=obs('manifest.json')
    assert set(book)==tracked-{'manifest.json','ledger.json','Progress.md'}
    assert set(book)=={f.relative_to(base).as_posix() for f in base.rglob('*')
            if f.is_file() and '__pycache__' not in f.parts and f.relative_to(base).as_posix() not in ('manifest.json','Progress.md','ledger.json')}
    stats=Counter()
    for k in sorted(tracked):
        f=base/k
        if k in book:assert sha(f)==book[k],k
        stats[k.split('/')[0] if '/' in k else 'loose']+=f.stat().st_size
        assert not k.endswith(('.part','.writing','.running'))
    print('E20 files',len(tracked),'manifest',len(book),'bytes',sum(stats.values()),'largest',stats.most_common(6))
    assert (base/'Mandate.sha256').read_text().strip()==book['Mandate.md']
    for k,h in obs('anchor.json')['pins'].items():
        p=root/k
        if p.parts[len(root.parts)]=='out' and not p.is_file():
            print('live instrument absent',k)
            if live:raise FileNotFoundError(k)
        else:
            assert sha(p)==h,k
            print('original pin',k,h)
    journal=obs('ledger.json')
    assert journal['frozen']['baseline']==approved and journal['current']==journal['history'][-1]
    if not live or sys.argv[1:]==['--local']:assert not journal['outstanding']
    locks=['lock-'+k+'.json' for k in ('pilot','design','players','evidence')]
    stamps=[]
    for k in locks:
        obj=obs(k)
        git('merge-base','--is-ancestor',obj['head'],head)
        assert all(book[name]==h for name,h in obj['entries'].items()),k
        assert book[k]==journal['frozen'][k]
        stamps.append(time(obj['time']))
        print(k,len(obj['entries']),obj['time'],book[k])
    assert stamps==sorted(stamps) and len(set(stamps))==4
    prices=obs('verification/physical-full.json')
    assert stamps[1]<time(prices['models']['start'])<time(prices['models']['end'])<stamps[2]
    assert stamps[2]<time(prices['collection']['start'])<time(prices['collection']['end'])<stamps[3]
    receipts=obs('verification/witness.json')
    assert receipts['games']==19200 and not receipts['differences'] and receipts['totals']['moves']==2100497
    assert len(list((base/'verification/witness').glob('*.json')))==960
    for k,v in obs('results/games.json').items():
        print(k,'WDL',v['wdl'],'score',v['protected']['mean'],'lower',v['protected']['lower'])
        assert sum(v['wdl'])==9600 and v['protected']['n']==24
    if sys.argv[1:]!=['--preflight']:full_receipt(book)
    print('PASS local handoff',head,'preflight' if sys.argv[1:] == ['--preflight'] else 'complete')
if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--preflight'],['--local']):
        raise SystemExit('usage: python -B E20/close20.py [--preflight|--local]')
    review(bool(sys.argv[1:]))
