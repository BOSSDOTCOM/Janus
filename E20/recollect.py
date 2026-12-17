"""Prepare a clean, separate LOCAL repeat of post-design physical acquisition.
Default is read-only. Never starts acquisition, fitting, matches or an analyst.
"""
from pathlib import Path
import argparse,hashlib,json,os,shutil,subprocess as sp,tarfile,tempfile,re
import offline
root=offline.root
# The second corrected pilot reconstruction source, before any confirmatory fitting.
base='68eded833d326d349bdae4cb83d121b8b2d93640'
def keep(path):
    if not path.startswith('E20/'):return True
    local=path[4:]
    if local in {'Progress.md','ledger.json'}:return False
    return not re.match(r'(paid/|charges/|verification/(?:mailbox|invoices)/)f[0-9][0-9][/.\-]',local)
def read(p):return json.loads(p.read_bytes())
def digest(p):
    with p.open('rb') as h:return hashlib.file_digest(h,'sha256').hexdigest()
def layout():
    raw=sp.check_output(['git','ls-tree','-r','--name-only','-z',base,'--',*offline.sources]).decode('utf-8')
    names={p for p in raw.split('\x00') if p and keep(p)}
    d=root/'E20'
    assert digest(d/'lock-design.json')=='5e6e77939f5299047032e20781cbfc8371412852fefda251079f044c2beeb1bd'
    for k in read(d/'lock-design.json')['entries']:assert 'E20/'+k in names,k
    for n in names:
        assert not re.match(r'^E20/(protected/|physical/|measurement/|results/|fits/|derived/f\d|charges/f\d|paid/f\d|lock-(players|evidence))',n),n
    for i in range(24):assert f'E20/corpora/f{i:02}.json' in names
    assert 'E20/session20.py' in names
    print('READY',base,len(names),'input files including',sum(x.startswith('E20/') for x in names),'E20 entries')
    return names
def expand(target,names):
    # Filter by membership at extraction time. The tar never enters the destination repository.
    with tempfile.TemporaryDirectory(dir=target) as temp:
        f=Path(temp)/'run.tar'
        sp.run(['git','archive','--format=tar','-o',str(f),base,*offline.sources],check=True)
        with tarfile.open(f,'r:') as arc:
            records=[rec for rec in arc if rec.name in names]
            assert {x.name for x in records}==names and all(x.isfile() for x in records)
            arc.extractall(target,members=records,filter='data')
    catalog=read(target/'E20/lock-design.json')
    assert digest(target/'E20/lock-design.json')==digest(root/'E20/lock-design.json')
    for path,h in catalog['entries'].items():
        assert digest(target/'E20'/path)==h,path
    for path,h in read(target/'E20/anchor.json')['pins'].items():
        src=root/path
        dst=target/path
        if Path(path).parts[0]=='out':
            assert digest(src)==h
            dst.parent.mkdir(parents=True,exist_ok=False)
            for doc in [src,src.parent/'README.md',src.parent/('LICENSE' if src.name=='fastchess.exe' else 'Copying.txt')]:
                shutil.copyfile(doc,dst.parent/doc.name)
        assert digest(dst)==h
    for path in ('paid','charges','verification/invoices','verification/mailbox'):
        assert not list((target/'E20'/path).glob('f[0-9][0-9]*'))
    assert not (target/'E20/fits').exists()
    # Separate Git identity. Never touch the parent's index or tracked files.
    (target/'.gitignore').write_text('/out/\n**/__pycache__/\n',encoding='utf8')
    sp.run(['git','init','--quiet','--initial-branch=run'],cwd=target,check=True)
    assert Path(sp.check_output(['git','rev-parse','--show-toplevel'],cwd=target,text=True).strip()).resolve()==target
    print('PREPARED',target,'with design lock, development observations and local tools only')
def main():
    if not __debug__:raise RuntimeError('Python assertions must be enabled')
    os.chdir(root)
    cli=argparse.ArgumentParser(description=__doc__)
    mode=cli.add_mutually_exclusive_group()
    mode.add_argument('--exercise',action='store_true',help='verify expansion in a disposable directory only')
    mode.add_argument('--prepare',help='new, short run name under out/e20')
    args=cli.parse_args()
    names=layout()
    if args.exercise or args.prepare:
        offline.pin()
        folder=(root/'out/e20').resolve()
        assert folder.is_relative_to(root)
        folder.mkdir(parents=True,exist_ok=True)
        assert shutil.disk_usage(folder).free>64*1024**3
    if args.exercise:
        with tempfile.TemporaryDirectory(dir=folder,prefix='rehearse-') as d:
            target=Path(d).resolve()
            assert target.is_relative_to(folder)
            expand(target,names)
            assert not (target/'E20/lock-players.json').exists()
            assert not (target/'E20/lock-evidence.json').exists()
            assert len(list((target/'E20/paid').glob('*/????/done.json')))==130
            print('PASS pilot receipts only, zero new observations')
    if args.prepare:
        assert re.fullmatch('[a-zA-Z0-9_-]{1,16}',args.prepare)
        new=folder/('repeat-'+args.prepare)
        assert not new.exists() and not any(s.isspace() for s in str(new))
        new.mkdir()
        expand(new,names)
if __name__=='__main__':main()
